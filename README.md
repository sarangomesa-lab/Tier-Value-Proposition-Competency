# Advisor Competency Self-Assessment

A Streamlit app where advisors rate themselves **0–4** on every skill in the
Tier Value Proposition framework (Tiers 0–3). Scores roll up so you can see
where each advisor is strong and where they need development.

| Score | Meaning |
|---|---|
| 0 | First Time Knowledge |
| 1 | Have Limited Knowledge |
| 2 | Have Some Experience |
| 3 | Use Regularly |
| 4 | Can Teach Subject |

## How scoring works

```
Skill (0–4)
  └─ Sub-competency total = sum of its 5 skills      (max 20)
       └─ Category total  = sum of its sub-competencies
            └─ Tier total = sum of its categories
```

| Tier | Name | Sub-competencies | Skills | Max points |
|---|---|---|---|---|
| 0 | Planning a Successful Launch | 12 | 60 | 240 |
| 1 | Creating Sustainability | 10 | 50 | 200 |
| 2 | Manage and Plan Growth | 13 | 65 | 260 |
| 3 | Preparing to Scale | 10 | 50 | 200 |

Unrated skills count as 0 in totals; the app shows how many are rated so a
partial assessment isn't mistaken for a low one.

## Editing the competencies

All tiers, categories, sub-competencies and skills live in
[`data/competencies.yaml`](data/competencies.yaml). Edit wording, add or
remove skills there — no code changes needed. The same file holds:

- `definition` and `why_it_matters` for each sub-competency (shown under **ℹ️ What does this mean?**)
- a `definition` for each skill (shown when you hover or tap the **?** next to it)
- a `description` for each tier
- the `glossary` (the **📖 Glossary** tab; terms are also matched automatically and shown next to skills that use them)
- the rating scale labels

> Changing the order of items changes their saved keys, so CSVs exported
> before a reorder may not reload perfectly.

## Saving results

Streamlit Community Cloud doesn't keep data between visits. Advisors can:

- **Download CSV** — re-upload it in the sidebar to continue later.
- **Download Excel** — a report with tier, category, sub-competency and skill tabs.

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy on Streamlit Community Cloud

1. Push this repo to GitHub.
2. Go to <https://share.streamlit.io>, click **Create app**, pick this repo,
   branch `main`, main file `app.py`.
3. Deploy.

## Files

```
app.py                    Streamlit UI
scoring.py                Loads the framework and calculates roll-ups
data/competencies.yaml    The competency framework (edit me)
requirements.txt          Python dependencies
.streamlit/config.toml    Theme
```
