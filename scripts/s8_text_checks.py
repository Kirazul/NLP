"""Step 8. Check the small bricks: privacy, language, names, urgency, sentiment.

    uv run python scripts/s8_text_checks.py
"""

import random

import numpy as np
import pandas as pd
from common import load, save
from transformers import pipeline

from complaintlens.clean import detect_language, hide_personal_data
from complaintlens.config import DATA, FRENCH_TEST, SEED
from complaintlens.extract import _AMOUNT, find_names
from complaintlens.priority import score_priority

SENTIMENT = "distilbert/distilbert-base-uncased-finetuned-sst-2-english"  # the model of our lab


def fake_personal_data(r: random.Random) -> dict[str, str]:
    d = lambda n: "".join(r.choice("0123456789") for _ in range(n))
    card = "4" + d(14)
    odd = sum(int(c) for c in card[1::2]) + sum(sum(divmod(int(c) * 2, 10)) for c in card[::2])
    card += str(-odd % 10)
    if r.random() < 0.5:
        card = " ".join(card[i : i + 4] for i in range(0, 16, 4))
    name = r.choice(["amy.jones", "karim_b", "lea.martin", "tom99", "s.trabelsi"])
    return {
        "EMAIL": f"{name}@{r.choice(['gmail.com', 'mail.co.uk', 'poste.tn'])}",
        "PHONE": r.choice([f"({r.randint(200, 999)}) {d(3)}-{d(4)}", f"{r.randint(200, 999)}-{d(3)}-{d(4)}",
                           f"06 {d(2)} {d(2)} {d(2)} {d(2)}", f"+216 {d(2)} {d(3)} {d(3)}"]),
        "CARD": card, "SSN": f"{d(3)}-{d(2)}-{d(4)}",
        "IBAN": f"FR{d(2)} {d(4)} {d(4)} {d(4)} {d(4)} {d(4)} {d(3)}",
    }


def privacy(texts: list[str]) -> dict:
    """Insert one fake e-mail, phone, card... per complaint and count how many are still visible."""
    r, hidden, n = random.Random(SEED), {}, len(texts)
    for t in texts:
        for kind, value in fake_personal_data(r).items():
            safe, _ = hide_personal_data(f"{t[:300]} {value} {t[300:600]}")
            hidden[kind] = hidden.get(kind, 0) + (value not in safe)
    wrong = [k for t in texts for k in hide_personal_data(t)[1]]
    return {"texts": n, "hidden": {k: round(v / n, 4) for k, v in hidden.items()},
            "masks_in_texts_without_personal_data": len(wrong)}


def language(df: pd.DataFrame) -> dict:
    fr, out = pd.read_csv(FRENCH_TEST, dtype=str), {}
    for words in (3, 5, 10, 20):
        first = lambda t, w=words: " ".join(t.split()[:w])
        ok = [detect_language(first(t))[0] == code
              for col, code in (("english", "en"), ("french", "fr")) for t in fr[col]]
        out[f"{words} words"] = round(float(np.mean(ok)), 4)
    return out


def names(df: pd.DataFrame) -> dict:
    """Is the company the consumer names in the text found as an organisation?"""
    known = {"Chase": "JPMORGAN", "Capital One": "CAPITAL ONE", "Wells Fargo": "WELLS FARGO",
             "Bank of America": "BANK OF AMERICA", "Citibank": "CITIBANK", "PayPal": "Paypal",
             "Synchrony": "SYNCHRONY", "Navient": "Navient", "Chime": "Chime", "Experian": "Experian"}
    rows = [(t[:600], n) for t, c in zip(df["clean"], df["company"], strict=True)
            for n, key in known.items() if key in c and n in t[:600]][:300]
    found = [any(n.lower() in e["text"].lower() and e["kind"] == "organisation" for e in entities)
             for (_, n), entities in zip(rows, find_names([t for t, _ in rows]), strict=True)]
    return {"texts": len(rows), "company_found": round(float(np.mean(found)), 4)}


def urgency(df: pd.DataFrame) -> dict:
    """No human urgency labels exist. We check three signals against the issue the consumer chose."""
    results = [score_priority(t, _AMOUNT.findall(t)) for t in df["clean"]]
    signals = [{x["name"] for x in r["reasons"]} for r in results]
    checks = {
        "Fraud or theft": "Fraud or scam|Unauthorized transactions|identity theft|Problem with fraud",
        "Risk of losing home or car": "Repossession|Struggling to pay mortgage",
        "Legal action": "negative or legal action",
    }
    out = {}
    for name, issue in checks.items():
        truth = df["issue"].str.contains(issue).to_numpy()
        flag = np.array([name in s for s in signals])
        out[name] = {"complaints_with_this_issue": int(truth.sum()),
                     "flagged_among_them": round(float(flag[truth].mean()), 3),
                     "flagged_among_the_others": round(float(flag[~truth].mean()), 3)}
    levels = pd.Series([r["level"] for r in results]).value_counts(normalize=True).round(3)
    return {"signals_vs_issue": out, "levels": levels.to_dict()}


def annotation_sheet(df: pd.DataFrame) -> None:
    """100 complaints for the two of us to label by hand, without seeing the system's answer."""
    path = DATA / "to_annotate.csv"
    if not path.exists():
        sheet = df.sample(100, random_state=SEED)[["id", "clean"]]
        sheet.assign(urgency_aziz="", urgency_rimel="").to_csv(path, index=False, encoding="utf-8-sig")


def sentiment(texts: list[str]) -> dict:
    model = pipeline("text-classification", model=SENTIMENT, device="cpu")
    labels = [r["label"] for r in model(texts, truncation=True, max_length=256, batch_size=16)]
    return {"model": SENTIMENT, "texts": len(texts),
            "negative": round(labels.count("NEGATIVE") / len(texts), 4)}


def main() -> None:
    df, _ = load(with_vectors=False)
    test = df[df["split"] == "test"]
    sample = test.sample(1000, random_state=SEED)
    annotation_sheet(test)
    save("text_checks", {
        "privacy": privacy(sample["clean"].tolist()), "language": language(df),
        "names": names(test), "urgency": urgency(test),
        "sentiment": sentiment(sample["clean"].head(400).tolist())})


if __name__ == "__main__":
    main()
