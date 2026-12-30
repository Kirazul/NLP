"""Step 4: which product is the complaint about, how sure are we, and which sentence decided it?"""

import re
from functools import lru_cache

import joblib
import numpy as np

from complaintlens.config import MODELS
from complaintlens.embed import embed


@lru_cache(maxsize=1)
def _models() -> dict:
    return joblib.load(MODELS / "category.joblib")  # made by scripts/s3_category.py


def predict_category(texts: list[str], language: str, vectors: np.ndarray | None = None) -> np.ndarray:
    """Probability of every category, one row per text.

    English: the model that reads words (TF-IDF), the best one in our tests.
    French: the model that reads meaning (E5), because the first has never seen a French word.
    """
    if language == "en":
        return _models()["words"].predict_proba(texts)
    return _models()["meaning"].predict_proba(embed(texts) if vectors is None else vectors)


def categories() -> list[str]:
    return _models()["meaning"].classes_.tolist()


def deciding_sentence(text: str, language: str, category: int, probability: float) -> str | None:
    """Remove each sentence in turn: the one whose absence hurts the answer most decided it."""
    sentences = [s for s in re.split(r"(?<=[.!?]) +", text) if s.strip()][:12]
    if len(sentences) < 2:
        return None
    without = [" ".join(sentences[:i] + sentences[i + 1 :]) for i in range(len(sentences))]
    drops = probability - predict_category(without, language)[:, category]
    best = int(drops.argmax())
    return sentences[best] if drops[best] > 0.02 else None
