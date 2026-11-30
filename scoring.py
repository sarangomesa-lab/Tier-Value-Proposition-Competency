"""Load the competency framework and roll up scores.

Scoring mirrors the spreadsheet:
    skill score (0-4)
      -> sub-competency total = sum of its skills
      -> category total       = sum of its sub-competencies
      -> tier total           = sum of its categories
Unrated skills count as 0 in the totals but are tracked separately so
you can see how complete an assessment is.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml

DATA_FILE = Path(__file__).parent / "data" / "competencies.yaml"
MAX_SKILL_SCORE = 4


def load_framework(path: Path = DATA_FILE) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def skill_key(tier_id: str, cat_i: int, sub_i: int, skill_i: int) -> str:
    """Stable key used for widget state and CSV import/export."""
    return f"{tier_id}|{cat_i}|{sub_i}|{skill_i}"


def flatten(framework: dict) -> pd.DataFrame:
    """One row per skill, with its place in the hierarchy."""
    rows = []
    for tier in framework["tiers"]:
        for ci, cat in enumerate(tier["categories"]):
            for si, sub in enumerate(cat["sub_competencies"]):
                for ki, skill in enumerate(sub["skills"]):
                    rows.append(
                        {
                            "key": skill_key(tier["id"], ci, si, ki),
                            "tier_num": tier["tier"],
                            "tier": f"Tier {tier['tier']}: {tier['name']}",
                            "category": cat["name"],
                            "sub_competency": sub["name"],
                            "skill": skill,
                        }
                    )
    return pd.DataFrame(rows)


def score_table(skills: pd.DataFrame, scores: dict[str, int | None]) -> pd.DataFrame:
    df = skills.copy()
    df["score"] = df["key"].map(scores)
    df["rated"] = df["score"].notna()
    df["points"] = df["score"].fillna(0).astype(int)
    df["max_points"] = MAX_SKILL_SCORE
    return df


def rollup(df: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    """Totals, max possible, % and average skill score for any grouping level."""
    g = (
        df.groupby(by, sort=False)
        .agg(
            points=("points", "sum"),
            max_points=("max_points", "sum"),
            skills=("skill", "count"),
            rated=("rated", "sum"),
        )
        .reset_index()
    )
    g["percent"] = (g["points"] / g["max_points"] * 100).round(1)
    g["avg_score"] = (g["points"] / g["skills"]).round(2)
    return g


def level_label(avg: float, scale: list[dict]) -> str:
    """Translate an average 0-4 score into the nearest scale label."""
    nearest = min(scale, key=lambda s: abs(s["score"] - avg))
    return nearest["label"]
