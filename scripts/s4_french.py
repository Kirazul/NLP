"""Step 4. Does it still work in French? (the training data is only English)

    uv run python scripts/s4_french.py

There are no real French complaints in the CFPB data, so we translate 500 test complaints with a
local translation model (and 500 validation complaints, to take decisions). This is TRANSLATED French, cleaner than what real customers write: the
result shows that the system transfers across languages, not how good it is on real French mail.
"""

import re

import joblib
import numpy as np
import pandas as pd
import torch
from common import interval, load, save, scores
from sklearn.metrics import f1_score
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

from complaintlens.clean import detect_language
from complaintlens.config import (
    FRENCH_TEST,
    FRENCH_VAL,
    MODELS,
    SEED,
    TRANSLATOR,
    TRANSLATOR_VERSION,
)
from complaintlens.embed import embed


def beginning(text: str, words: int = 80) -> list[str]:
    """The first whole sentences, up to about 80 words."""
    out, n = [], 0
    for sentence in re.split(r"(?<=[.!?]) ", text):
        n += len(sentence.split())
        if out and n > words:
            break
        out.append(" ".join(sentence.split()[:words]))
    return out


@torch.inference_mode()
def translate(sentences: list[str]) -> list[str]:
    tok = AutoTokenizer.from_pretrained(TRANSLATOR, revision=TRANSLATOR_VERSION)
    model = AutoModelForSeq2SeqLM.from_pretrained(TRANSLATOR, revision=TRANSLATOR_VERSION).eval()
    order = sorted(range(len(sentences)), key=lambda i: len(sentences[i]))
    out = [""] * len(sentences)
    for s in range(0, len(order), 32):
        rows = order[s : s + 32]
        batch = tok([sentences[i] for i in rows], return_tensors="pt", padding=True,
                    truncation=True, max_length=200)
        done = model.generate(**batch, num_beams=1, max_length=200)
        for i, t in zip(rows, tok.batch_decode(done, skip_special_tokens=True), strict=True):
            out[i] = t
    return out


def french_set(df: pd.DataFrame, split: str) -> pd.DataFrame:
    path = FRENCH_TEST if split == "test" else FRENCH_VAL
    if not path.exists():
        sample = df[df["split"] == split].sample(500, random_state=SEED)
        parts = sample["clean"].map(beginning).tolist()
        french = iter(translate([s for p in parts for s in p]))
        pd.DataFrame({
            "id": sample["id"], "category": sample["category"], "issue": sample["issue"],
            "english": [" ".join(p) for p in parts],
            "french": [" ".join(next(french) for _ in p) for p in parts],
        }).to_csv(path, index=False)
    return pd.read_csv(path, dtype=str)


def macro(true, guess) -> float:
    return f1_score(true, guess, average="macro", zero_division=0)


def main() -> None:
    df, _ = load(with_vectors=False)
    models, result = joblib.load(MODELS / "category.joblib"), {}
    classes = models["meaning"].classes_
    for split in ("val", "test"):
        fr = french_set(df, split)
        true, result[split] = fr["category"].to_numpy(), {}
        for language in ("english", "french"):
            words = models["words"].predict_proba(fr[language])
            meaning = models["meaning"].predict_proba(embed(fr[language].tolist()))
            guess = {name: classes[p.argmax(1)] for name, p in
                     {"B1": words, "E5": meaning, "B1+E5": (words + meaning) / 2}.items()}
            for name, g in guess.items():
                result[split][f"{name}, {language}"] = {
                    **scores(true, g),
                    "macro_f1_95": interval(lambda i, t=true, g=g: macro(t[i], g[i]), len(fr), 300)}
            result[split][f"gain of B1+E5 over E5, {language}, 95"] = interval(
                lambda i, t=true, g=guess: macro(t[i], g["B1+E5"][i]) - macro(t[i], g["E5"][i]), len(fr), 300)
    detected = {lang: round(float(np.mean([detect_language(t)[0] == code for t in fr[lang]])), 4)
                for lang, code in (("english", "en"), ("french", "fr"))}
    save("french", {"complaints": len(fr), "translator": TRANSLATOR, "validation": result["val"],
                    "same_texts_in_both_languages": result["test"], "language_detected_correctly": detected})


if __name__ == "__main__":
    main()
