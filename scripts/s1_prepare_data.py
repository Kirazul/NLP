"""Step 1. Raw CFPB export -> data/complaints.csv (clean, no duplicates, split by date).

    uv run python scripts/s1_prepare_data.py

Writes results/data.json with the count left after every filter.
"""

import json
import re
import zipfile

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

from complaintlens.config import (
    CATEGORIES,
    COMPLAINTS,
    RAW_ZIP,
    RESULTS,
    SEED,
    TRAIN_END,
    VAL_END,
)

COLUMNS = {
    "Complaint ID": "id", "Date received": "date", "Product": "category", "Issue": "issue",
    "Company": "company", "State": "state", "Consumer complaint narrative": "text",
    "Company response to consumer": "response",
}
NEAR_DUPLICATE = 0.9  # cosine similarity from which two complaints are "the same text"


def load_narratives() -> tuple[pd.DataFrame, int]:
    """Read the export in pieces (it has a million rows) and keep complaints that have a text."""
    kept, total = [], 0
    with zipfile.ZipFile(RAW_ZIP) as z, z.open(z.namelist()[0]) as f:
        for part in pd.read_csv(f, usecols=list(COLUMNS), dtype=str, chunksize=100_000):
            total += len(part)
            kept.append(part[part["Consumer complaint narrative"].notna()])
    return pd.concat(kept).rename(columns=COLUMNS)[list(COLUMNS.values())], total


def letters_only(text: str) -> str:
    """'On XX/XX/2026, Hello!' -> 'on hello': two copies that differ by a date become equal."""
    return " ".join(w for w in re.findall(r"[a-z]+", text.lower()) if set(w) != {"x"})


def near_duplicates_of_train(df: pd.DataFrame) -> pd.Series:
    """True for val/test complaints that are almost a copy of a training complaint."""
    train = df["split"] == "train"
    vec = TfidfVectorizer(min_df=2, sublinear_tf=True, dtype=np.float32).fit(df["text"][train])
    train_matrix, others = vec.transform(df["text"][train]).T.tocsr(), df.index[~train]
    flag = pd.Series(False, index=df.index)
    for start in range(0, len(others), 500):
        idx = others[start : start + 500]
        best = (vec.transform(df["text"][idx]) @ train_matrix).max(axis=1).toarray().ravel()
        flag[idx] = best >= NEAR_DUPLICATE
    return flag


def main() -> None:
    df, total = load_narratives()
    counts = {"rows in the CFPB export": total, "with a written text": len(df)}

    df["category"] = df["category"].map(CATEGORIES)
    df["text"] = df["text"].str.replace(r"\s+", " ", regex=True).str.strip()
    df = df[df["text"].str.split().str.len() >= 8]
    counts["at least 8 words"] = len(df)

    df = df.sort_values(["date", "id"], ignore_index=True)
    df = df[~df["text"].map(letters_only).duplicated()].reset_index(drop=True)
    counts["copies removed"] = len(df)

    df["split"] = np.where(
        df["date"] <= TRAIN_END, "train", np.where(df["date"] <= VAL_END, "val", "test")
    )
    df = df[~near_duplicates_of_train(df)].reset_index(drop=True)
    counts["near-copies of training texts removed from val/test"] = len(df)

    df.to_csv(COMPLAINTS, index=False)
    words = df["text"].str.split().str.len()
    summary = {
        "seed": SEED,
        "steps": counts,
        "dates": [df["date"].min(), df["date"].max()],
        "split": df["split"].value_counts().to_dict(),
        "words": {"median": float(words.median()), "p95": float(words.quantile(0.95)),
                  "max": int(words.max())},
        "companies": int(df["company"].nunique()),
        "issues": int(df["issue"].nunique()),
        "categories": pd.crosstab(df["category"], df["split"]).to_dict("index"),
    }
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "data.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
