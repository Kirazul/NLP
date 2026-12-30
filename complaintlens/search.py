"""Step 6: find the complaints that say the same thing.

The vectors have length 1, so one matrix product gives every cosine similarity. With 30 000
complaints it takes a few milliseconds and it is exact: a vector database (FAISS, Qdrant) only
becomes useful with millions of texts.
"""

import numpy as np


def most_similar(query: np.ndarray, vectors: np.ndarray, k: int = 10) -> list[tuple[int, float]]:
    """The k rows of `vectors` closest to `query`: [(row, cosine), ...], best first."""
    scores = vectors @ query
    k = min(k, len(scores))
    top = np.argpartition(-scores, k - 1)[:k]
    return [(int(i), float(scores[i])) for i in top[np.argsort(-scores[top])]]
