"""Step 3: pull the key facts out of a complaint: amounts, dates, organisations, places, people."""

import re
from functools import lru_cache

from transformers import pipeline

from complaintlens.config import NER

_AMOUNT = re.compile(
    r"[$€£] ?\d[\d,]*(?:\.\d{1,2})?"  # $1,250.00
    r"|\d{1,3}(?:[  .]\d{3})+(?:,\d{2})? ?(?:€|euros?|dinars?|dollars?)"  # 1 250,00 €
    r"|\d+(?:[.,]\d{1,2})? ?(?:€|(?:euros?|dinars?|dollars?|TND|EUR|USD|DT)\b)",  # 89,90 €
    re.IGNORECASE,
)
_MONTH = (
    r"(?:jan(?:uary|vier)?|feb(?:ruary)?|f[ée]v(?:rier)?|mar(?:ch|s)?|apr(?:il)?|avr(?:il)?|may|mai"
    r"|june?|juin|july?|juil(?:let)?|aug(?:ust)?|ao[uû]t|sep(?:t(?:embre|ember)?)?|oct(?:ob(?:er|re))?"
    r"|nov(?:embre|ember)?|d[ée]c(?:embre|ember)?)"
)
_DATE = re.compile(
    rf"\b(?:\d{{1,2}}[/.-]\d{{1,2}}[/.-]\d{{2,4}}|\d{{4}}-\d{{2}}-\d{{2}}"
    rf"|{_MONTH}\.? \d{{1,2}}(?:st|nd|rd|th)?(?:,? \d{{4}})?|\d{{1,2}}(?:er)? {_MONTH}(?: \d{{4}})?)\b",
    re.IGNORECASE,
)
_MASK = re.compile(r"\W*(?:EMAIL|PHONE|CARD|IBAN|SSN|NAME)\W*")  # what we wrote ourselves is not a name
_KIND = {"PER": "person", "ORG": "organisation", "LOC": "place"}


def _unique(items: list[str]) -> list[str]:
    return list(dict.fromkeys(i.strip() for i in items))


@lru_cache(maxsize=1)
def _ner():
    return pipeline("token-classification", model=NER, aggregation_strategy="first", device="cpu")


def find_names(texts: list[str], min_score: float = 0.8) -> list[list[dict]]:
    """People, organisations and places, found by a small pretrained multilingual model."""
    results = _ner()(texts, batch_size=16)
    return [
        [
            {"kind": _KIND[e["entity_group"]], "text": t[e["start"] : e["end"]].strip(),
             "start": e["start"], "end": e["end"]}
            for e in entities
            if e["entity_group"] in _KIND and e["score"] >= min_score and e["end"] - e["start"] > 1
            and not _MASK.fullmatch(t[e["start"] : e["end"]])
        ]
        for t, entities in zip(texts, results, strict=True)
    ]


def hide_people(text: str, names: list[dict]) -> str:
    """A person's name is personal data too: replace it by [NAME]."""
    for e in sorted(names, key=lambda e: -e["start"]):
        if e["kind"] == "person":
            text = text[: e["start"]] + "[NAME]" + text[e["end"] :]
    return text


def find_facts(text: str, names: list[dict]) -> dict[str, list[str]]:
    return {
        "amounts": _unique(_AMOUNT.findall(text)),
        "dates": _unique(_DATE.findall(text)),
        "organisations": _unique([e["text"] for e in names if e["kind"] == "organisation"]),
        "places": _unique([e["text"] for e in names if e["kind"] == "place"]),
    }
