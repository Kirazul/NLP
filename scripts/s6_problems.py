"""Step 6. Do the groups found without labels match real problems?

    uv run python scripts/s6_problems.py

The 85 CFPB issues are used only to CHECK the groups, never to build them.
NMI: 0 = the groups say nothing about the issue, 1 = identical. Stability: do two runs with
different random starts give the same groups (adjusted Rand index, 1 = yes)?
Same problem: 500 validation complaints were cut to about 80 words and translated. Does the short
English text, then its French translation, join the problem of the full original complaint?
"""

import numpy as np
import pandas as pd
from common import load, save
from sklearn.cluster import KMeans
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import adjusted_rand_score, normalized_mutual_info_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import Normalizer

from complaintlens.config import FRENCH_VAL, SEED
from complaintlens.embed import embed
from complaintlens.problems import N_PROBLEMS, group, typical_words


def main() -> None:
    df, vectors = load()
    issue = (df["category"] + " / " + df["issue"]).to_numpy()
    to_words = make_pipeline(
        TfidfVectorizer(min_df=5, max_df=0.5, sublinear_tf=True, stop_words="english", dtype=np.float32),
        TruncatedSVD(100, random_state=SEED), Normalizer())
    words = to_words.fit_transform(df["clean"]).astype(np.float32)

    table = []
    for k in (20, 40, 80):
        for name, x in {"TF-IDF + SVD": words, "E5 vectors": vectors}.items():
            runs = [KMeans(k, n_init=1, random_state=s).fit_predict(x) for s in range(3)]
            table.append({
                "k": k, "input": name,
                "nmi": round(float(np.mean([normalized_mutual_info_score(issue, r) for r in runs])), 3),
                "nmi_std": round(float(np.std([normalized_mutual_info_score(issue, r) for r in runs])), 3),
                "stability": round(float(np.mean([adjusted_rand_score(runs[a], runs[b])
                                                  for a, b in ((0, 1), (0, 2), (1, 2))])), 3)})
            print(table[-1], flush=True)
    chance = normalized_mutual_info_score(issue, np.random.default_rng(SEED).integers(0, 40, len(df)))

    problem, centres = group(vectors)
    problem_by_words, centres_by_words = group(words)
    fr = pd.read_csv(FRENCH_VAL, dtype=str)
    row = pd.Series(range(len(df)), index=df["id"])[fr["id"]].to_numpy()
    joined = {}
    for language in ("english", "french"):
        by_vectors = (embed(fr[language].tolist()) @ centres.T).argmax(1)
        by_words = (to_words.transform(fr[language]) @ centres_by_words.T).argmax(1)
        joined[language] = {
            "E5 vectors": round(float((by_vectors == problem[row]).mean()), 3),
            "TF-IDF + SVD": round(float((by_words == problem_by_words[row]).mean()), 3)}
    names = typical_words(df["clean"].tolist(), problem)
    top = [df["issue"][problem == p].value_counts(normalize=True).head(1) for p in range(N_PROBLEMS)]
    save("problems", {
        "comparison": table, "nmi_of_random_groups": round(float(chance), 3), "chosen_k": N_PROBLEMS,
        "short_text_joins_the_problem_of_the_original": joined,
        "groups": [{"words": names[p], "size": int((problem == p).sum()),
                    "main_issue": top[p].index[0], "main_issue_share": round(float(top[p].iloc[0]), 2)}
                   for p in np.argsort(-np.bincount(problem))]})


if __name__ == "__main__":
    main()
