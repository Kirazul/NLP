"""Group the complaints into recurring problems, without any label (k-means), and name them."""

import json
from pathlib import Path

import numpy as np
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, CountVectorizer

from complaintlens.config import SEED

N_PROBLEMS = 40
# Words found in any complaint: they say nothing about the problem, so they make bad titles.
EMPTY_WORDS = ENGLISH_STOP_WORDS | set(
    """called said told asked help tried complaint complaints cfpb regarding issue issues know
    just want like company customer service received sent did does don didn time times day
    days month months year years consumer financial including provided states requested
    response request contacted contact make""".split()  # noqa: SIM905
)
NAMES = Path(__file__).with_name("problem_names.json")


def group(
    vectors: np.ndarray, k: int = N_PROBLEMS, seed: int = SEED
) -> tuple[np.ndarray, np.ndarray]:
    """(problem number of every complaint, centre of every problem)."""
    km = KMeans(k, n_init=3, random_state=seed).fit(vectors)
    centres = km.cluster_centers_ / np.linalg.norm(km.cluster_centers_, axis=1, keepdims=True)
    return (vectors @ centres.T).argmax(1), centres.astype(np.float32)


def title(words: list[str]) -> str:
    """A name for the screen. The computer finds the groups and their words; we read the most typical
    complaints of each group and wrote its name. A group nobody has named yet shows its words.
    """
    key = ", ".join(words[:3])
    return json.loads(NAMES.read_text(encoding="utf-8")).get(key, key.capitalize())


def typical_words(texts: list[str], problem: np.ndarray, n: int = 4) -> list[list[str]]:
    """The words that are frequent in one problem and rare in the others (class-based TF-IDF).

    Stop words are removed HERE only: these words are a title for humans, not a model input.
    """
    cv = CountVectorizer(
        stop_words=list(EMPTY_WORDS),
        min_df=20,
        max_df=0.3,
        token_pattern=r"(?u)\b[a-zA-Z]{3,}\b",
        binary=True,
    )
    x = cv.fit_transform(texts)
    k = problem.max() + 1
    counts = np.vstack([np.asarray(x[problem == p].sum(0)).ravel() for p in range(k)])
    share = counts / np.bincount(problem, minlength=k)[:, None]
    weight = (
        share * np.log(np.maximum(share / share.mean(0), 1)) ** 2
    )  # frequent here x rare elsewhere
    vocabulary = cv.get_feature_names_out()
    names = []
    for row in weight:
        chosen: list[str] = []
        for j in row.argsort()[::-1]:
            word = vocabulary[j]
            if all(word[:5] != c[:5] for c in chosen):  # not both "payment" and "payments"
                chosen.append(word)
            if len(chosen) == n:
                break
        names.append(chosen)
    return names
