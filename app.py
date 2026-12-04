"""Advisor Competency Self-Assessment — Tier Value Propositions."""
from __future__ import annotations

import html
import io
from datetime import date

import pandas as pd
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

st.set_page_config(page_title="Advisor Competency Assessment", page_icon="🧭", layout="wide")


@st.cache_data
def get_framework(mtime: float):
    """Cached, but re-read automatically whenever competencies.yaml changes (mtime is the key)."""
    fw = load_framework()
    return fw, flatten(fw)


FRAMEWORK, SKILLS = get_framework(DATA_FILE.stat().st_mtime)
SCALE = FRAMEWORK["scale"]
SCORE_OPTIONS = [s["score"] for s in SCALE]
SCALE_LABELS = {s["score"]: s["label"] for s in SCALE}
SHORT_LABELS = {0: "New to me", 1: "Limited", 2: "Some experience", 3: "Use regularly", 4: "Can teach"}
GLOSSARY = FRAMEWORK.get("glossary", [])

# One color per tier, used everywhere (cards, bars, chart).
TIER_COLORS = ["#3566B0", "#1E9C8C", "#D98E1E", "#7A55B3"]
NAVY = "#14233F"


def tier_color(n: int) -> str:
    return TIER_COLORS[n % len(TIER_COLORS)]


def esc(text) -> str:
    return html.escape(str(text))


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


def bar(pct: float, color: str, height: int = 8) -> str:
    pct = max(0.0, min(100.0, pct))
    return (f'<div class="bar" style="height:{height}px">'
            f'<div style="width:{pct:.1f}%;background:{color}"></div></div>')


# ---------------------------------------------------------------- styles
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
.stApp, .stApp *:not([data-testid="stIconMaterial"]):not([class*="material-symbols"]) {{
  font-family: 'Inter', system-ui, -apple-system, sans-serif;
}}
.block-container {{ padding-top: 2rem; max-width: 1150px; }}
h1, h2, h3, h4 {{ color: {NAVY}; letter-spacing: -0.01em; }}

.hero {{
  background: linear-gradient(120deg, {NAVY} 0%, #1E3F6E 55%, #1E7C86 100%);
  color: #fff; border-radius: 18px; padding: 28px 32px; margin-bottom: 18px;
  box-shadow: 0 10px 30px rgba(20,35,63,.18);
}}
.hero h1 {{ color: #fff; font-size: 2rem; font-weight: 800; margin: 0 0 6px 0; padding: 0; }}
.hero p {{ color: rgba(255,255,255,.82); margin: 0 0 18px 0; font-size: 1rem; }}
.hero .stats {{ display: flex; gap: 28px; flex-wrap: wrap; align-items: flex-end; }}
.hero .stat b {{ display: block; font-size: 1.6rem; font-weight: 800; }}
.hero .stat span {{ font-size: .78rem; text-transform: uppercase; letter-spacing: .06em; opacity: .75; }}
.hero .bar {{ background: rgba(255,255,255,.18); margin-top: 16px; }}

.bar {{ width: 100%; background: #E7EBF2; border-radius: 99px; overflow: hidden; }}
.bar > div {{ height: 100%; border-radius: 99px; transition: width .4s ease; }}

.card {{
  background: #fff; border: 1px solid #E5E9F0; border-radius: 16px; padding: 18px 20px;
  box-shadow: 0 2px 10px rgba(20,35,63,.05); height: 100%;
}}
.tier-card {{ border-top: 5px solid var(--c); }}
.tier-card .label {{ font-size: .72rem; font-weight: 700; letter-spacing: .08em; color: var(--c); text-transform: uppercase; }}
.tier-card .name {{ font-weight: 700; color: {NAVY}; font-size: 1.02rem; margin: 2px 0 10px 0;
  line-height: 1.35; min-height: 2.7em; }}
.tier-card .pct {{ font-size: 2rem; font-weight: 800; color: {NAVY}; line-height: 1; }}
.tier-card .sub {{ color: #66738A; font-size: .82rem; margin: 6px 0 10px 0; }}
.tier-card .level {{ display:inline-block; margin-top: 10px; font-size: .76rem; font-weight: 600;
  padding: 3px 10px; border-radius: 99px; background: color-mix(in srgb, var(--c) 12%, white); color: var(--c); }}

.tier-head {{ display: flex; gap: 24px; align-items: center; border-left: 6px solid var(--c); }}
.tier-head .left {{ flex: 1; }}
.tier-head .badge {{ display:inline-block; background: var(--c); color:#fff; font-size:.72rem; font-weight:700;
  letter-spacing:.08em; padding: 3px 10px; border-radius: 99px; }}
.tier-head h2 {{ margin: 8px 0 6px 0; padding: 0; font-size: 1.55rem; }}
.tier-head p {{ color: #55627A; margin: 0; font-size: .93rem; }}
.tier-head .right {{ min-width: 210px; text-align: right; }}
.tier-head .big {{ font-size: 2.3rem; font-weight: 800; color: {NAVY}; line-height: 1; }}
.tier-head .small {{ color: #66738A; font-size: .82rem; margin: 4px 0 8px 0; }}

.cat-head {{ display:flex; align-items:center; gap: 16px; margin: 26px 0 10px 0; }}
.cat-head .t {{ font-weight: 700; color: {NAVY}; font-size: 1.12rem; white-space: nowrap; }}
.cat-head .b {{ flex: 1; }}
.cat-head .n {{ color: #66738A; font-size: .85rem; white-space: nowrap; font-variant-numeric: tabular-nums; }}

.callout {{ display:flex; gap: 16px; align-items:flex-start; border-radius: 14px; padding: 18px 22px;
  margin: 16px 0 6px 0; }}
.callout.how {{ background: #E3F3F4; border: 2px solid #9FD3D6; border-left: 8px solid #1E7C86;
  box-shadow: 0 4px 14px rgba(30,124,134,.12); }}
.callout .ic, .callout-inner .ic {{ font-size: 1.7rem; line-height: 1; flex: none; margin-top: 2px; }}
.callout .ttl {{ font-weight: 800; font-size: 1.12rem; color: #0F5560; margin-bottom: 6px; }}
.callout ol {{ margin: 0; padding-left: 1.2rem; color: #1F3B45; font-size: 1rem; }}
.callout li {{ margin: 4px 0; }}
.callout .pill {{ display:inline-block; background:#fff; border:1px solid #9FD3D6; border-radius: 8px;
  padding: 0 8px; font-weight: 600; font-size: .92rem; }}

[class*="st-key-savebox_"] {{ background: #FFF5E1; border: 2px solid #F2C46D; border-left: 8px solid #D98E1E;
  border-radius: 14px; padding: 18px 22px 20px 22px; box-shadow: 0 4px 16px rgba(217,142,30,.16); }}
.callout-inner {{ display:flex; gap: 16px; align-items:flex-start; margin-bottom: 12px; }}
.callout-inner .ttl {{ font-weight: 800; font-size: 1.15rem; color: #8A4B06; margin-bottom: 4px; }}
.callout-inner .txt {{ color: #5C3B12; font-size: 1rem; line-height: 1.55; }}
[class*="st-key-savebox_"] [data-testid="stDownloadButton"] button {{ min-height: 48px; font-size: 1rem;
  font-weight: 700; border-radius: 12px; }}
[class*="st-key-savebox_"] [data-testid="stDownloadButton"] button[kind="secondary"] {{
  background: #fff; border: 2px solid #D98E1E; color: #8A4B06; }}
[class*="st-key-savebox_"] [data-testid="stDownloadButton"] button[kind="primary"] {{
  background: #D98E1E; border-color: #D98E1E; color: #fff; }}

[data-testid="stExpander"] details {{ border-radius: 14px; border: 1px solid #E5E9F0; background: #fff;
  box-shadow: 0 1px 6px rgba(20,35,63,.04); }}
[data-testid="stExpander"] summary {{ font-weight: 600; }}
.stTabs [data-baseweb="tab-list"] {{ gap: 6px; }}
.stTabs [data-baseweb="tab"] {{ font-weight: 600; padding: 8px 14px; }}
[data-testid="stSidebar"] {{ background: #F4F6FA; }}

.scale-row {{ display:flex; align-items:center; gap:10px; margin: 7px 0; font-size:.9rem; color:#33415C; }}
.scale-row .num {{ width: 26px; height: 26px; border-radius: 8px; display:flex; align-items:center;
  justify-content:center; font-weight:700; color:#fff; flex: none; }}

.area {{ display:flex; justify-content:space-between; align-items:center; gap: 12px; padding: 10px 0;
  border-bottom: 1px solid #EEF1F6; }}
.area:last-child {{ border-bottom: none; }}
.area .nm {{ font-weight: 600; color: {NAVY}; font-size: .92rem; }}
.area .tr {{ font-size: .75rem; color: #7A869C; }}
.area .sc {{ font-weight: 700; font-size: .9rem; padding: 3px 10px; border-radius: 99px; white-space: nowrap; }}
.cat-row {{ display:grid; grid-template-columns: minmax(0, 1.25fr) 1fr 42px; gap: 12px;
  align-items:center; padding: 7px 0; }}
.cat-row .cn {{ font-size: .86rem; color: #33415C; }}
.cat-row .cp {{ font-size: .82rem; color: #66738A; text-align: right; font-variant-numeric: tabular-nums; }}
.section-title {{ font-weight: 700; color: {NAVY}; font-size: 1.1rem; margin-bottom: 6px; }}
[data-testid="stButtonGroup"] button {{ border-radius: 10px !important; }}
[data-testid="stButtonGroup"] button[aria-checked="true"] {{
  background: #1E7C86 !important; border-color: #1E7C86 !important; color: #fff !important;
  box-shadow: 0 2px 8px rgba(30,124,134,.30);
}}
[data-testid="stButtonGroup"] button[aria-checked="true"] * {{ color: #fff !important; }}
</style>
""", unsafe_allow_html=True)

SCALE_COLORS = ["#C2CAD6", "#8FA6C8", "#5B83BD", "#2E62A8", "#14233F"]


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


def on_resume_upload():
    """Runs before the page is drawn, so it may set the name, date and ratings."""
    file = st.session_state.get("resume_csv")
    if file is None:
        return
    try:
        n = load_scores_from_csv(file)
        st.session_state["_upload_msg"] = ("ok", f"Loaded {n} ratings.")
    except Exception as e:  # noqa: BLE001
        st.session_state["_upload_msg"] = ("err", f"Couldn't load that file: {e}")


def reset_scores():
    for k in SKILLS["key"]:
        st.session_state[k] = None


# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.markdown("### 👤 Advisor")
    st.text_input("Name", key="advisor_name", placeholder="Your name")
    st.date_input("Assessment date", key="assessment_date")

    st.divider()
    st.markdown("### 📏 Rating scale")
    st.markdown("".join(
        f'<div class="scale-row"><div class="num" style="background:{SCALE_COLORS[s["score"]]}">'
        f'{s["score"]}</div>{esc(s["label"])}</div>' for s in SCALE), unsafe_allow_html=True)

    st.divider()
    st.markdown("### 📂 Resume a saved assessment")
    st.file_uploader("Upload a CSV you exported earlier", type="csv",
                     key="resume_csv", on_change=on_resume_upload)
    msg = st.session_state.pop("_upload_msg", None)
    if msg:
        (st.success if msg[0] == "ok" else st.error)(msg[1])

    st.divider()
    if st.button("Clear all ratings", type="secondary", width="stretch"):
        reset_scores()
        st.rerun()


# ---------------------------------------------------------------- header
scored = score_table(SKILLS, current_scores())
rated_n, total_n = int(scored["rated"].sum()), len(scored)
overall_pts, overall_max = int(scored["points"].sum()), total_n * 4
avg_rated = scored.loc[scored["rated"], "points"].mean() if rated_n else 0
who = st.session_state.get("advisor_name") or ""

st.markdown(f"""
<div class="hero">
  <h1>Advisor Competency Self-Assessment</h1>
  <p>{"Welcome, " + esc(who) + ". " if who else ""}Rate yourself 0–4 on each skill. Your scores add up by
     topic, category and tier so you can see where you're strong and where to grow.</p>
  <div class="stats">
    <div class="stat"><b>{rated_n} / {total_n}</b><span>Skills rated</span></div>
    <div class="stat"><b>{overall_pts / overall_max:.0%}</b><span>Overall score</span></div>
    <div class="stat"><b>{esc(level_label(avg_rated, SCALE)) if rated_n else "—"}</b><span>Typical level so far</span></div>
  </div>
  {bar(rated_n / total_n * 100, "#5FD3C4", 8)}
</div>
""", unsafe_allow_html=True)

tier_names = [f"Tier {t['tier']}" for t in FRAMEWORK["tiers"]]
tabs = st.tabs(["📈 Summary"] + tier_names + ["📖 Glossary"])


# ---------------------------------------------------------------- saving
def export_frame() -> tuple[pd.DataFrame, str]:
    name = st.session_state.get("advisor_name") or "advisor"
    adate = st.session_state.get("assessment_date") or date.today()
    export = scored[["key", "tier", "category", "sub_competency", "skill", "score"]].copy()
    export.insert(0, "assessment_date", adate)
    export.insert(0, "advisor_name", name)
    return export, f"competency_{name.replace(' ', '_')}_{adate}"


def excel_bytes(export: pd.DataFrame) -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        rollup(scored, ["tier"]).to_excel(xw, sheet_name="Tier Summary", index=False)
        rollup(scored, ["tier", "category"]).to_excel(xw, sheet_name="Categories", index=False)
        rollup(scored, ["tier", "category", "sub_competency"]).to_excel(
            xw, sheet_name="Sub-competencies", index=False)
        export.drop(columns="key").to_excel(xw, sheet_name="Skill Ratings", index=False)
    return buf.getvalue()


def save_box(key: str, full: bool):
    """Amber warning panel with the download buttons."""
    export, fname = export_frame()
    with st.container(key=f"savebox_{key}"):
        progress = (f"<br>You have rated <b>{rated_n} of {total_n}</b> skills so far."
                    if rated_n else "")
        st.markdown(
            '<div class="callout-inner"><div class="ic">⚠️</div><div>'
            '<div class="ttl">Your answers are NOT saved automatically</div>'
            '<div class="txt">If you close or refresh this page, your ratings will be lost. '
            '<b>Download the CSV before you leave.</b> Next time, upload it under '
            '<b>📂 Resume a saved assessment</b> in the left sidebar to pick up where you left off.'
            f'{progress}</div></div></div>', unsafe_allow_html=True)
        if full:
            d1, d2 = st.columns(2)
            d1.download_button("💾 Download CSV (to resume later)", export.to_csv(index=False),
                               f"{fname}.csv", "text/csv", width="stretch", type="primary",
                               key=f"csv_{key}")
            d2.download_button("📊 Download Excel report", excel_bytes(export), f"{fname}.xlsx",
                               "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                               width="stretch", key=f"xlsx_{key}")
        else:
            st.download_button("💾 Download CSV to save my progress", export.to_csv(index=False),
                               f"{fname}.csv", "text/csv", type="primary", key=f"csv_{key}")


# ---------------------------------------------------------------- tier tabs
def render_tier(tier: dict):
    color = tier_color(tier["tier"])
    tdf = scored[scored["tier_num"] == tier["tier"]]
    t_pts, t_max = int(tdf["points"].sum()), len(tdf) * 4
    t_rated = int(tdf["rated"].sum())

    st.markdown(f"""
    <div class="card tier-head" style="--c:{color}">
      <div class="left">
        <span class="badge">TIER {tier['tier']}</span>
        <h2>{esc(tier['name'])}</h2>
        <p>{esc(tier.get('description', ''))}</p>
      </div>
      <div class="right">
        <div class="big">{t_pts / t_max:.0%}</div>
        <div class="small">{t_pts} of {t_max} points · {t_rated}/{len(tdf)} rated</div>
        {bar(t_pts / t_max * 100, color, 10)}
      </div>
    </div>
    <div class="callout how">
      <div class="ic">💡</div>
      <div>
        <div class="ttl">How to fill this in</div>
        <ol>
          <li><b>Click a topic</b> below to open it.</li>
          <li>Not sure what the topic means? Click <span class="pill">ℹ️ What does this mean?</span></li>
          <li>Hover over or tap the <span class="pill">?</span> next to any skill to see what it means, with an example.</li>
          <li>Pick a rating from <b>0 · New to me</b> to <b>4 · Can teach</b>.</li>
        </ol>
      </div>
    </div>
    """, unsafe_allow_html=True)

    for ci, cat in enumerate(tier["categories"]):
        cdf = tdf[tdf["category"] == cat["name"]]
        c_pts, c_max = int(cdf["points"].sum()), len(cdf) * 4
        st.markdown(f"""
        <div class="cat-head">
          <div class="t">{esc(cat['name'])}</div>
          <div class="b">{bar(c_pts / c_max * 100, color, 6)}</div>
          <div class="n">{c_pts} / {c_max}</div>
        </div>""", unsafe_allow_html=True)

        for si, sub in enumerate(cat["sub_competencies"]):
            sdf = cdf[cdf["sub_competency"] == sub["name"]]
            s_pts, s_max = int(sdf["points"].sum()), len(sdf) * 4
            n_rated = int(sdf["rated"].sum())
            status = (":green[✓ Complete]" if n_rated == len(sdf)
                      else f":gray[{n_rated}/{len(sdf)} rated]")
            with st.expander(f"{sub['name']}  ·  **{s_pts}/{s_max}**  ·  {status}",
                             key=f"exp|{tier['id']}|{ci}|{si}"):
                if sub.get("definition"):
                    with st.popover("ℹ️ What does this mean?"):
                        st.markdown(f"#### {sub['name']}")
                        st.markdown(md(f"**What it is:** {sub['definition']}"))
                        if sub.get("why_it_matters"):
                            st.markdown(md(f"**Why it matters:** {sub['why_it_matters']}"))
                        terms = terms_in(
                            " ".join([sub["name"], sub["definition"]]
                                     + [skill_name(k) for k in sub["skills"]]), GLOSSARY)
                        if terms:
                            st.markdown(md("**Terms you'll see here:**\n\n" + "\n".join(
                                f"- **{t['term']}** — {t['meaning']}" for t in terms)))
                for ki, skill in enumerate(sub["skills"]):
                    key = f"{tier['id']}|{ci}|{si}|{ki}"
                    st.segmented_control(
                        skill_name(skill),
                        SCORE_OPTIONS,
                        key=key,
                        format_func=lambda x: f"{x} · {SHORT_LABELS.get(x, SCALE_LABELS[x])}",
                        help=explain(skill_name(skill), skill_definition(skill), skill_example(skill)),
                    )


for tab, tier in zip(tabs[1:-1], FRAMEWORK["tiers"]):
    with tab:
        render_tier(tier)
        st.write("")
        save_box(tier["id"], full=False)


# ---------------------------------------------------------------- glossary tab
with tabs[-1]:
    st.markdown("### 📖 Glossary")
    st.caption("Plain-language meanings of the terms and abbreviations used in this assessment.")
    q = st.text_input("Search", placeholder="e.g. DSCR, cash, customer", key="glossary_q",
                      label_visibility="collapsed")
    hits = [g for g in GLOSSARY
            if not q or q.lower() in g["term"].lower() or q.lower() in g["meaning"].lower()]
    if not hits:
        st.info("No matching terms.")
    cols = st.columns(2)
    for i, g in enumerate(hits):
        cols[i % 2].markdown(
            f'<div class="card" style="padding:12px 16px;margin-bottom:10px;height:auto">'
            f'<b style="color:{NAVY}">{esc(g["term"])}</b><br>'
            f'<span style="color:#4A5770;font-size:.9rem">{esc(g["meaning"])}</span></div>',
            unsafe_allow_html=True)


# ---------------------------------------------------------------- summary tab
def area_list(df: pd.DataFrame, good: bool) -> str:
    rows = []
    for r in df.itertuples():
        bg, fg = ("#E3F5EE", "#137A55") if good else ("#FDEFE3", "#B25B12")
        rows.append(
            f'<div class="area"><div><div class="nm">{esc(r.sub_competency)}</div>'
            f'<div class="tr">{esc(r.tier)}</div></div>'
            f'<div class="sc" style="background:{bg};color:{fg}">avg {r.avg_score:.1f}</div></div>')
    return "".join(rows)


with tabs[0]:
    tiers_roll = rollup(scored, ["tier_num", "tier"])
    cols = st.columns(len(tiers_roll))
    for col, row in zip(cols, tiers_roll.itertuples()):
        color = tier_color(row.tier_num)
        name = row.tier.split(": ", 1)[-1]
        level = level_label(row.points / row.rated, SCALE) if row.rated else "Not started"
        col.markdown(f"""
        <div class="card tier-card" style="--c:{color}">
          <div class="label">Tier {row.tier_num}</div>
          <div class="name">{esc(name)}</div>
          <div class="pct">{row.percent:.0f}%</div>
          <div class="sub">{row.points} / {row.max_points} pts · {int(row.rated)}/{row.skills} rated</div>
          {bar(row.percent, color, 8)}
          <span class="level">{esc(level)}</span>
        </div>""", unsafe_allow_html=True)

    st.write("")
    if rated_n == 0:
        st.info("👋 Start rating skills in the Tier tabs — your summary will build here.")
    else:
        st.markdown('<div class="section-title" style="margin-top:8px">Category scores</div>',
                    unsafe_allow_html=True)
        cat_roll = rollup(scored, ["tier_num", "tier", "category"])
        ccols = st.columns(2)
        for i, (tnum, grp) in enumerate(cat_roll.groupby("tier_num", sort=True)):
            color = tier_color(tnum)
            rows = "".join(
                f'<div class="cat-row"><div class="cn">{esc(r.category)}</div>'
                f'<div class="cb">{bar(r.percent, color, 8)}</div>'
                f'<div class="cp">{r.percent:.0f}%</div></div>' for r in grp.itertuples())
            ccols[i % 2].markdown(
                f'<div class="card" style="height:auto;margin-bottom:14px;border-top:4px solid {color}">'
                f'<div class="label" style="color:{color};font-size:.72rem;font-weight:700;'
                f'letter-spacing:.08em">TIER {tnum}</div>'
                f'<div style="font-weight:700;color:{NAVY};margin:2px 0 8px 0">'
                f'{esc(grp["tier"].iloc[0].split(": ", 1)[-1])}</div>{rows}</div>',
                unsafe_allow_html=True)

        sub_roll = rollup(scored, ["tier_num", "tier", "category", "sub_competency"])
        rated_subs = sub_roll[sub_roll["rated"] > 0]
        left, right = st.columns(2)
        with left:
            st.markdown(f'<div class="card"><div class="section-title">💪 Strongest areas</div>'
                        f'{area_list(rated_subs.nlargest(5, "avg_score"), True)}</div>',
                        unsafe_allow_html=True)
        with right:
            st.markdown(f'<div class="card"><div class="section-title">🎯 Growth areas</div>'
                        f'{area_list(rated_subs.nsmallest(5, "avg_score"), False)}</div>',
                        unsafe_allow_html=True)

        st.write("")
        with st.expander("All topic scores"):
            st.dataframe(
                sub_roll[["tier", "category", "sub_competency", "points", "max_points",
                          "percent", "avg_score", "rated", "skills"]].rename(columns={
                    "sub_competency": "topic", "max_points": "max", "avg_score": "avg",
                    "percent": "%"}),
                hide_index=True, width="stretch",
                column_config={"%": st.column_config.ProgressColumn(
                    "%", min_value=0, max_value=100, format="%.0f%%")},
            )

    # ---- export
    st.write("")
    save_box("summary", full=True)
