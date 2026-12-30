"""Small helpers shared by the experiment scripts."""

import json

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score

from complaintlens.clean import clean
from complaintlens.config import COMPLAINTS, EMBEDDINGS, RESULTS, SEED


def load(with_vectors: bool = True) -> tuple[pd.DataFrame, np.ndarray | None]:
    df = pd.read_csv(COMPLAINTS, dtype=str, keep_default_na=False)
    df["clean"] = df["text"].map(clean)
    vectors = np.load(EMBEDDINGS) if with_vectors else None
    assert vectors is None or len(vectors) == len(df), "run scripts/s2_embed.py again"
    return df, vectors


def save(name: str, result: dict) -> None:
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / f"{name}.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(result, indent=2, ensure_ascii=False)[:6000])


def scores(true, predicted) -> dict[str, float]:
    return {"accuracy": round(accuracy_score(true, predicted), 4),
            "macro_f1": round(f1_score(true, predicted, average="macro", zero_division=0), 4)}


def interval(statistic, n: int, repeats: int = 1000) -> list[float]:
    """95 % bootstrap interval: redo the measure on `repeats` random re-draws of the test set."""
    rng = np.random.default_rng(SEED)
    values = [statistic(rng.integers(0, n, n)) for _ in range(repeats)]
    return [round(float(v), 4) for v in np.percentile(values, [2.5, 97.5])]
