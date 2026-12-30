"""The whole analysis of one complaint, step by step. This is the heart of the project."""

import time

import numpy as np

from complaintlens.category import categories, deciding_sentence, predict_category
from complaintlens.clean import SUPPORTED, clean, detect_language, hide_personal_data
from complaintlens.embed import embed
from complaintlens.extract import find_facts, find_names, hide_people
from complaintlens.priority import score_priority
from complaintlens.search import most_similar

MIN_WORDS = 4


class CannotAnalyze(ValueError):
    """The text is outside what the system can handle: we say so instead of guessing."""


def analyze(text: str, vectors: np.ndarray, centres: np.ndarray) -> dict:
    """`vectors`: the complaints already known; `centres`: the centre of every known problem."""
    times: list[dict] = []
    start = time.perf_counter()

    def done(step: str) -> None:
        nonlocal start
        now = time.perf_counter()
        times.append({"step": step, "ms": round((now - start) * 1000)})
        start = now

    # 1. Clean the text, find its language, hide personal data
    text = clean(text)
    if len(text.split()) < MIN_WORDS:
        raise CannotAnalyze("Write at least a few words so there is something to analyse.")
    language, sure = detect_language(text)
    if language not in SUPPORTED:
        raise CannotAnalyze(f"Only English and French are supported (this looks like '{language}').")
    done("language")
    safe, hidden = hide_personal_data(text)
    names = find_names([safe])[0]
    facts = find_facts(safe, names)
    hidden += ["NAME"] * sum(n["kind"] == "person" for n in names)
    safe = hide_people(safe, names)
    done("facts")

    # 2. Turn the meaning into numbers
    vector = embed([safe])[0]
    done("meaning")

    # 3. Category, with its probability and the sentence that decided it
    probabilities = predict_category([safe], language, vector[None])[0]
    order = probabilities.argsort()[::-1][:3]
    labels, best = categories(), int(order[0])
    category = {
        "name": labels[best],
        "probability": round(float(probabilities[best]), 3),
        "others": [{"name": labels[i], "probability": round(float(probabilities[i]), 3)} for i in order[1:]],
        "because": deciding_sentence(safe, language, best, float(probabilities[best])),
    }
    done("category")

    # 4. Urgency, with its reasons
    priority = score_priority(safe, facts["amounts"])
    done("urgency")

    # 5. Similar complaints and the problem it belongs to
    similar = most_similar(vector, vectors, 5)
    problem = int((centres @ vector).argmax())
    done("similar")

    return {
        "text": safe, "language": {"code": language, "name": SUPPORTED[language], "sure": round(sure, 3)},
        "hidden": hidden, "facts": facts, "category": category, "priority": priority,
        "similar": similar, "problem": problem, "vector": vector, "times": times,
    }
