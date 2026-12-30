"""Step 5: how urgent is this complaint, and *why*?

A transparent list of signals, not a model: there are no human urgency labels to learn from, and
an analyst must be able to see and dispute every point. Each signal found adds its points once.
"""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Signal:
    name: str  # shown on the screen
    points: int
    pattern: re.Pattern[str]


def _signal(name: str, points: int, english: str, french: str) -> Signal:
    return Signal(name, points, re.compile(rf"\b(?:{english}|{french})", re.IGNORECASE))


SIGNALS = [
    _signal(
        "Fraud or theft", 40,
        r"fraud(?!\w* department)|scam|stolen|stole\b|unauthori[sz]ed|identity theft|hacked"
        r"|(?:did not|didn't|never) (?:make|authori[sz]e|open|approve)",
        r"fraud|arnaqu|escroqu|vol[ée]e?s?\b|usurpation|pirat|non autoris"
        r"|(?:pas|jamais) (?:autoris|effectu|ouvert)",
    ),
    _signal(
        "Risk of losing home or car", 40,
        r"foreclos|evict(?:ed|ion)|repossess|homeless|lose my (?:home|house|car)",
        r"saisi(?:e|r)\b|expuls|sans[- ]abri|perdre ma (?:maison|voiture)",
    ),
    _signal(
        "Legal action", 25,
        r"lawsuit|sued?\b|suing|attorney|lawyer|court|garnish|legal action|judgment",
        r"procès|avocat|tribunal|poursuites?\b|action en justice|huissier|plainte",
    ),
    _signal(
        "Financial hardship", 25,
        r"(?:can ?not|can't|unable to) (?:afford|pay)|hardship|overdraft|overdrawn|my rent"
        r"|bankrupt|lost my job|medical bills?",
        r"difficultés? financi|découvert|mon loyer|ne peux (?:pas|plus) payer|perdu mon emploi"
        r"|surendett|faillite",
    ),
    _signal(
        "Asked several times", 15,
        r"(?:several|multiple|many|numerous|\d+) times|repeatedly|again and again|still (?:no|not|have)"
        r"|no (?:response|reply|answer)|(?:third|fourth|fifth) time",
        r"(?:plusieurs|maintes|\d+) (?:fois|reprises)|à répétition|toujours (?:pas|aucun)"
        r"|(?:sans|aucune) réponse|(?:troisième|quatrième|cinquième) fois",
    ),
    _signal(
        "Time pressure", 10,
        r"urgent|immediate|as soon as possible|asap\b|deadline|emergency",
        r"urgen|immédiat|dès que possible|au plus vite|date limite",
    ),
]
_BIG_AMOUNT = 1000


def _largest_amount(amounts: list[str]) -> float:
    def value(raw: str) -> float:
        n = re.sub(r"[^\d.,]", "", raw)
        n = re.sub(r"[.,](?=\d{3}(?:\D|$))", "", n)  # thousands separator
        return float(n.replace(",", ".").strip(".") or 0)

    return max((value(a) for a in amounts), default=0.0)


def score_priority(text: str, amounts: list[str]) -> dict:
    """{'level': 'High', 'score': 65, 'reasons': [{'name', 'points', 'words', 'evidence'}]}"""
    reasons = []
    for s in SIGNALS:
        if m := s.pattern.search(text):
            start, end = max(0, m.start() - 30), min(len(text), m.end() + 30)
            whole = re.compile(r"\w*").match(text, m.end()).end()  # "fraud" was found: show "fraudulent"
            reasons.append({"name": s.name, "points": s.points, "words": text[m.start() : whole],
                            "evidence": text[start : max(end, whole)].strip()})
    if (biggest := _largest_amount(amounts)) >= _BIG_AMOUNT:
        reasons.append({"name": "Large amount", "points": 10, "words": "", "evidence": f"{biggest:,.0f}"})
    score = min(100, sum(r["points"] for r in reasons))
    level = "High" if score >= 50 else "Medium" if score >= 25 else "Low"
    return {"level": level, "score": score, "reasons": reasons}
