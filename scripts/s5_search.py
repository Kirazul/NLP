"""Step 5. Is searching by meaning better than searching by words?

    uv run python scripts/s5_search.py

Test A, same language: for a test complaint, are the 10 nearest training complaints about the same
    problem (same CFPB category AND issue)? The labels are the consumers' own choices.
Test A2, short questions: the same test with only the first 8, 15 or 30 words of the complaint, with
    and without our length correction. This is what a user types in the search box. Then the same in
    French, with the 500 translated test complaints: the answers are still English complaints.
Test B, across languages: from a French translation, find the English original among all the test
    complaints. There is exactly one right answer, so we measure Recall@k and MRR.
"""

import numpy as np
import pandas as pd
from common import interval, load, save
from sklearn.feature_extraction.text import CountVectorizer

from complaintlens.config import FRENCH_TEST, RAW_EMBEDDINGS, SEED
from complaintlens.embed import raw_embed, remove_length


class BM25:
    """The classic keyword ranking: rare shared words count more, long texts count less."""

    def __init__(self, texts, k1: float = 1.5, b: float = 0.75):
        self.words = CountVectorizer(token_pattern=r"(?u)\b\w\w+\b", dtype=np.float32)
        tf = self.words.fit_transform(texts).tocsr()
        length = np.asarray(tf.sum(1)).ravel()
        df = np.asarray((tf > 0).sum(0)).ravel()
        idf = np.log(1 + (len(length) - df + 0.5) / (df + 0.5))
        norm = np.repeat(k1 * (1 - b + b * length / length.mean()), np.diff(tf.indptr))
        tf.data = tf.data * (k1 + 1) / (tf.data + norm) * idf[tf.indices]
        self.matrix = tf.T.tocsr().astype(np.float32)

    def scores(self, queries) -> np.ndarray:
        return ((self.words.transform(queries) > 0).astype(np.float32) @ self.matrix).toarray()


def main() -> None:
    df, vectors = load()
    raw_vectors = np.load(RAW_EMBEDDINGS)
    rng = np.random.default_rng(SEED)
    train, test = (np.flatnonzero(df["split"] == s) for s in ("train", "test"))
    label = (df["category"] + " / " + df["issue"]).to_numpy()

    # ---- A: neighbours about the same problem ----
    queries = rng.choice(test, 1000, replace=False)
    category = df["category"].to_numpy()
    n_words = df["clean"].str.split().str.len().to_numpy()
    bm25 = BM25(df["clean"].iloc[train])
    ranked = {
        "random": rng.random((1000, len(train)), dtype=np.float32),
        "BM25 (words)": bm25.scores(df["clean"].iloc[queries]),
        "E5 vectors (meaning)": vectors[queries] @ vectors[train].T,
    }
    same, hits = {}, {}
    for name, s in ranked.items():
        top = np.argpartition(-s, 10, axis=1)[:, :10]
        hits[name] = (label[train][top] == label[queries][:, None]).mean(1)
        same[name] = {"precision_at_10": round(float(hits[name].mean()), 4),
                      "95": interval(lambda i, h=hits[name]: h[i].mean(), 1000)}
    diff = hits["E5 vectors (meaning)"] - hits["BM25 (words)"]
    del ranked

    # ---- A2: the same with short questions, in English then in French ----
    queries = queries[n_words[queries] >= 30]
    fr = pd.read_csv(FRENCH_TEST, dtype=str)
    long_fr = fr[fr["french"].str.split().str.len() >= 30]
    short = {"queries": len(queries), "french queries": len(long_fr)}
    share = pd.Series(category[train]).value_counts(normalize=True)
    for prefix, asked, wanted in (("", df["clean"].iloc[queries], category[queries]),
                                  ("french, ", long_fr["french"], long_fr["category"].to_numpy())):
        short[f"{prefix}random"] = {"same_product_at_10": round(float(share[wanted].mean()), 4)}
        for n in (8, 15, 30):
            texts = [" ".join(t.split()[:n]) for t in asked]
            raw = raw_embed(texts)
            fixed = remove_length(raw, np.full(len(raw), n))
            for name, s in {"BM25 (words)": bm25.scores(texts),
                            "E5, raw": raw @ raw_vectors[train].T,
                            "E5, length removed": fixed @ vectors[train].T}.items():
                top = np.argpartition(-s, 10, axis=1)[:, :10]
                short[f"{prefix}{n} words, {name}"] = {
                    "same_product_at_10": round(float((category[train][top] == wanted[:, None]).mean()), 4),
                    "median_length_found": int(np.median(n_words[train][top]))}

    # ---- B: French question, English answer ----
    where = {cid: k for k, cid in enumerate(df["id"].iloc[test])}
    target = np.array([where[c] for c in fr["id"]])
    bm25, across = BM25(df["clean"].iloc[test]), {}
    for language in ("english", "french"):
        raw = raw_embed(fr[language].tolist())
        fixed = remove_length(raw, fr[language].str.split().str.len().to_numpy())
        for name, s in {
            "BM25 (words)": bm25.scores(fr[language]),
            "E5, raw": raw @ raw_vectors[test].T,
            "E5 vectors (meaning)": fixed @ vectors[test].T,
        }.items():
            own = s[np.arange(len(fr)), target]
            rank = 1 + (s > own[:, None]).sum(1)
            rank = np.where(own > 0, rank, len(test))  # BM25 gives 0 when no word is shared
            across[f"{name}, {language} query"] = {
                "recall_at_1": round(float((rank <= 1).mean()), 4),
                "recall_at_10": round(float((rank <= 10).mean()), 4),
                "mrr": round(float((1 / rank).mean()), 4)}
    save("search", {
        "A_same_problem": {"queries": 1000, "searched": len(train), **same,
                           "E5 - BM25, 95": interval(lambda i: diff[i].mean(), 1000)},
        "A2_short_questions": short,
        "B_find_the_original": {"queries": len(fr), "searched": len(test), **across}})


if __name__ == "__main__":
    main()
