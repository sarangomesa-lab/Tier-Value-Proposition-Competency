"""Advisor Competency Self-Assessment — Tier Value Propositions."""
from __future__ import annotations

import io
from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st

from scoring import (
    DATA_FILE,
    flatten,
    level_label,
    load_framework,
    rollup,
    score_table,
    skill_definition,
    skill_example,
    skill_name,
    terms_in,
)

st.set_page_config(page_title="Advisor Competency Assessment", page_icon="📊", layout="wide")


@st.cache_data
def get_framework(_mtime: float):
    """Cached, but re-read automatically whenever competencies.yaml changes."""
    fw = load_framework()
    return fw, flatten(fw)


FRAMEWORK, SKILLS = get_framework(DATA_FILE.stat().st_mtime)
SCALE = FRAMEWORK["scale"]
SCORE_OPTIONS = [s["score"] for s in SCALE]
SCALE_LABELS = {s["score"]: s["label"] for s in SCALE}
GLOSSARY = FRAMEWORK.get("glossary", [])


def md(text: str) -> str:
    """Escape $ so Streamlit doesn't render dollar amounts as math."""
    return text.replace("$", "\\$")


def explain(name: str, definition: str, example: str = "") -> str:
    """Text for the ? info icon: plain definition, an example, and any glossary terms used."""
    parts = [definition] if definition else []
    if example:
        parts.append(f"**Example:** {example}")
    terms = terms_in(f"{name} {definition}", GLOSSARY)
    if terms:
        parts.append("\n\n".join(f"**{t['term']}** — {t['meaning']}" for t in terms))
    return md("\n\n---\n\n".join(parts)) or None


# ---------------------------------------------------------------- state helpers
for _k in SKILLS["key"]:  # every skill starts unrated
    st.session_state.setdefault(_k, None)
st.session_state.setdefault("assessment_date", date.today())


def current_scores() -> dict[str, int | None]:
    return {k: st.session_state.get(k) for k in SKILLS["key"]}


def load_scores_from_csv(file) -> int:
    df = pd.read_csv(file)
    if not {"key", "score"}.issubset(df.columns):
        raise ValueError("This file doesn't look like an export from this app.")
    valid = set(SKILLS["key"])
    loaded = 0
    for key, score in zip(df["key"], df["score"]):
        if key in valid and pd.notna(score):
            st.session_state[key] = int(score)
            loaded += 1
    for meta in ("advisor_name", "assessment_date"):
        if meta in df.columns and df[meta].notna().any():
            val = df[meta].dropna().iloc[0]
            st.session_state[meta] = (
                pd.to_datetime(val).date() if meta == "assessment_date" else str(val)
            )
    return loaded


def reset_scores():
    for k in SKILLS["key"]:
        st.session_state[k] = None


# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("Advisor")
    st.text_input("Name", key="advisor_name")
    st.date_input("Assessment date", key="assessment_date")

    st.divider()
    st.subheader("Rating scale")
    for s in SCALE:
        st.markdown(f"**{s['score']}** — {s['label']}")

    st.divider()
    st.subheader("Resume a saved assessment")
    uploaded = st.file_uploader("Upload a CSV you exported earlier", type="csv")
    if uploaded is not None and st.session_state.get("_last_upload") != uploaded.file_id:
        try:
            n = load_scores_from_csv(uploaded)
            st.session_state["_last_upload"] = uploaded.file_id
            st.success(f"Loaded {n} ratings.")
            st.rerun()
        except Exception as e:  # noqa: BLE001
            st.error(str(e))

    st.divider()
    if st.button("Clear all ratings", type="secondary"):
        reset_scores()
        st.rerun()


# ---------------------------------------------------------------- header
st.title("Advisor Competency Self-Assessment")
st.caption(
    "Rate yourself 0–4 on each skill. Scores add up to each sub-competency, "
    "category and tier so you can see where you're strong and where to grow."
)

scored = score_table(SKILLS, current_scores())
rated_n, total_n = int(scored["rated"].sum()), len(scored)
st.progress(rated_n / total_n, text=f"{rated_n} of {total_n} skills rated")

tier_names = [f"Tier {t['tier']}" for t in FRAMEWORK["tiers"]]
tabs = st.tabs(["📈 Summary"] + tier_names + ["📖 Glossary"])


# ---------------------------------------------------------------- tier tabs
def render_tier(tier: dict):
    tdf = scored[scored["tier_num"] == tier["tier"]]
    t_pts, t_max = int(tdf["points"].sum()), len(tdf) * 4
    st.subheader(f"Tier {tier['tier']}: {tier['name']}")
    if tier.get("description"):
        st.caption(tier["description"])
    st.caption("💡 Click **ℹ️ What does this mean?** in each section, or the **?** next to any "
               "skill, to see a plain-language explanation.")
    c1, c2, c3 = st.columns(3)
    c1.metric("Tier total", f"{t_pts} / {t_max}")
    c2.metric("Percent", f"{t_pts / t_max:.0%}")
    c3.metric("Skills rated", f"{int(tdf['rated'].sum())} / {len(tdf)}")

    for ci, cat in enumerate(tier["categories"]):
        cdf = tdf[tdf["category"] == cat["name"]]
        st.markdown(f"#### {cat['name']}  ·  {int(cdf['points'].sum())} / {len(cdf) * 4}")
        for si, sub in enumerate(cat["sub_competencies"]):
            sdf = cdf[cdf["sub_competency"] == sub["name"]]
            s_pts, s_max = int(sdf["points"].sum()), len(sdf) * 4
            done = "✅" if sdf["rated"].all() else f"{int(sdf['rated'].sum())}/{len(sdf)} rated"
            with st.expander(f"{sub['name']}  —  **{s_pts} / {s_max}**  ·  {done}"):
                if sub.get("definition"):
                    with st.popover("ℹ️ What does this mean?"):
                        st.markdown(f"**{sub['name']}**")
                        st.markdown(md(f"**What it is:** {sub['definition']}"))
                        if sub.get("why_it_matters"):
                            st.markdown(md(f"**Why it matters:** {sub['why_it_matters']}"))
                        terms = terms_in(
                            " ".join([sub["name"], sub["definition"]]
                                     + [skill_name(k) for k in sub["skills"]]), GLOSSARY)
                        if terms:
                            st.markdown("**Terms you'll see here:**\n\n" + "\n".join(
                                f"- **{t['term']}** — {t['meaning']}" for t in terms))
                for ki, skill in enumerate(sub["skills"]):
                    key = f"{tier['id']}|{ci}|{si}|{ki}"
                    st.radio(
                        skill_name(skill),
                        SCORE_OPTIONS,
                        key=key,
                        horizontal=True,
                        help=explain(skill_name(skill), skill_definition(skill), skill_example(skill)),
                    )


for tab, tier in zip(tabs[1:-1], FRAMEWORK["tiers"]):
    with tab:
        render_tier(tier)


# ---------------------------------------------------------------- glossary tab
with tabs[-1]:
    st.subheader("Glossary")
    st.caption("Plain-language meanings of the terms and abbreviations used in this assessment.")
    q = st.text_input("Search", placeholder="e.g. DSCR, cash, customer", key="glossary_q")
    hits = [g for g in GLOSSARY
            if not q or q.lower() in g["term"].lower() or q.lower() in g["meaning"].lower()]
    if not hits:
        st.info("No matching terms.")
    for g in hits:
        st.markdown(md(f"**{g['term']}** — {g['meaning']}"))


# ---------------------------------------------------------------- summary tab
with tabs[0]:
    tiers_roll = rollup(scored, ["tier_num", "tier"])
    cols = st.columns(len(tiers_roll))
    for col, row in zip(cols, tiers_roll.itertuples()):
        col.metric(row.tier, f"{row.points} / {row.max_points}", f"{row.percent:.0f}%",
                   delta_color="off")
        col.caption(f"Avg {row.avg_score:.1f} · {level_label(row.avg_score, SCALE)}")

    overall = int(scored["points"].sum())
    st.markdown(f"**Overall:** {overall} / {len(scored) * 4} "
                f"({overall / (len(scored) * 4):.0%})")

    if rated_n == 0:
        st.info("Start rating skills in the Tier tabs — your summary will build here.")
    else:
        st.subheader("Category scores")
        cat_roll = rollup(scored, ["tier_num", "tier", "category"])
        cat_roll["label"] = "T" + cat_roll["tier_num"].astype(str) + " · " + cat_roll["category"]
        fig = px.bar(
            cat_roll.iloc[::-1],
            x="percent", y="label", orientation="h", color="tier",
            range_x=[0, 100],
            labels={"percent": "% of possible points", "label": "", "tier": ""},
            hover_data={"points": True, "max_points": True, "avg_score": True, "label": False},
        )
        fig.update_layout(height=40 + 28 * len(cat_roll), margin=dict(l=0, r=0, t=10, b=0),
                          legend=dict(orientation="h", y=-0.08))
        st.plotly_chart(fig, width="stretch")

        sub_roll = rollup(scored, ["tier_num", "tier", "category", "sub_competency"])
        rated_subs = sub_roll[sub_roll["rated"] > 0]
        left, right = st.columns(2)
        with left:
            st.subheader("💪 Strongest areas")
            st.dataframe(
                rated_subs.nlargest(5, "avg_score")[["tier", "sub_competency", "points", "avg_score"]],
                hide_index=True, width="stretch",
            )
        with right:
            st.subheader("🎯 Growth areas")
            st.dataframe(
                rated_subs.nsmallest(5, "avg_score")[["tier", "sub_competency", "points", "avg_score"]],
                hide_index=True, width="stretch",
            )

        with st.expander("All sub-competency scores"):
            st.dataframe(
                sub_roll[["tier", "category", "sub_competency", "points", "max_points",
                          "percent", "avg_score", "rated", "skills"]],
                hide_index=True, width="stretch",
            )

    # ---- export
    st.divider()
    st.subheader("Save your results")
    st.caption("The app doesn't store data between visits — download your results, "
               "and upload the CSV in the sidebar to pick up where you left off.")
    name = st.session_state.get("advisor_name") or "advisor"
    adate = st.session_state.get("assessment_date") or date.today()
    export = scored[["key", "tier", "category", "sub_competency", "skill", "score"]].copy()
    export.insert(0, "assessment_date", adate)
    export.insert(0, "advisor_name", name)
    fname = f"competency_{name.replace(' ', '_')}_{adate}"

    d1, d2 = st.columns(2)
    d1.download_button("⬇️ Download CSV (re-uploadable)", export.to_csv(index=False),
                       f"{fname}.csv", "text/csv", width="stretch")

    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        rollup(scored, ["tier"]).to_excel(xw, sheet_name="Tier Summary", index=False)
        rollup(scored, ["tier", "category"]).to_excel(xw, sheet_name="Categories", index=False)
        rollup(scored, ["tier", "category", "sub_competency"]).to_excel(
            xw, sheet_name="Sub-competencies", index=False)
        export.drop(columns="key").to_excel(xw, sheet_name="Skill Ratings", index=False)
    d2.download_button("⬇️ Download Excel report", buf.getvalue(), f"{fname}.xlsx",
                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                       width="stretch")
