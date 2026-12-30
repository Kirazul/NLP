"""Step 3. Which model gives the best category? Baselines first, then ours.

    uv run python scripts/s3_category.py

Every choice (settings, final model) is made before the test, by replaying three weeks: we learn on
everything before 25 January and predict the week that follows, then we move one week forward, twice.
One week alone is too small: two settings can swap places by chance. The TEST weeks come at the end.
Writes results/category.json, results/category_errors.csv and models/category.joblib.
"""

import joblib
import numpy as np
from common import interval, load, save, scores
from sklearn.base import clone
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score
from sklearn.pipeline import make_pipeline

from complaintlens.config import MODELS, RESULTS, SEED, TRAIN_END, VAL_END


# C is the freedom given to the model (scikit-learn 1.10 now asks for its inverse, alpha).
def tfidf(c: float, stop_words: str | None = None, balanced: bool = False):
    return make_pipeline(
        TfidfVectorizer(ngram_range=(1, 2), min_df=3, max_features=100_000, sublinear_tf=True,
                        stop_words=stop_words, dtype=np.float32),
        LogisticRegression(alpha=1 / c, max_iter=1000, class_weight="balanced" if balanced else None),
    )


def on_vectors(c: float, balanced: bool = False):
    return LogisticRegression(alpha=1 / c, max_iter=3000, class_weight="balanced" if balanced else None)


CANDIDATES = {
    "B0 always the most frequent category": ("text", DummyClassifier(strategy="most_frequent")),
    "B1 TF-IDF, C=1": ("text", tfidf(1)),
    "B1 TF-IDF, C=10": ("text", tfidf(10)),
    "B1 TF-IDF, C=10, stop words removed": ("text", tfidf(10, stop_words="english")),
    "B1 TF-IDF, C=10, balanced": ("text", tfidf(10, balanced=True)),
    "E5 vectors, C=1": ("vectors", on_vectors(1)),
    "E5 vectors, C=10": ("vectors", on_vectors(10)),
    "E5 vectors, C=100": ("vectors", on_vectors(100)),
    "E5 vectors, C=10, balanced": ("vectors", on_vectors(10, balanced=True)),
}
WEEKS = [("2026-01-25", "2026-01-31"), ("2026-02-01", TRAIN_END), ("2026-02-08", VAL_END)]


def fit_predict(name: str, x: np.ndarray, y: np.ndarray, before: np.ndarray, after: np.ndarray):
    model = clone(CANDIDATES[name][1]).fit(x[before], y[before])
    return model, model.predict_proba(x[after]).astype(np.float32)


def main() -> None:
    df, vectors = load()
    y, date = df["category"].to_numpy(), df["date"].to_numpy()
    classes = np.unique(y)
    inputs = {"text": df["clean"].to_numpy(), "vectors": vectors}

    # ---- choices: three weeks replayed ----
    folds = [(date < first, (date >= first) & (date <= last)) for first, last in WEEKS]
    jobs = [(name, fold) for name in CANDIDATES for fold in folds]
    done = joblib.Parallel(n_jobs=4)(
        joblib.delayed(fit_predict)(name, inputs[CANDIDATES[name][0]], y, *fold) for name, fold in jobs)
    replay = {name: np.vstack([p for (n, _), (_, p) in zip(jobs, done, strict=True) if n == name])
              for name in CANDIDATES}
    yv = np.concatenate([y[after] for _, after in folds])
    validation = {name: scores(yv, classes[p.argmax(1)]) for name, p in replay.items()}
    best = {
        kind: max((n for n in CANDIDATES if n.startswith(kind)), key=lambda n: validation[n]["macro_f1"])
        for kind in ("B0", "B1", "E5")
    }
    # The two families make different mistakes: does averaging their probabilities help?
    one = classes[replay[best["B1"]].argmax(1)]
    two = classes[(replay[best["B1"]] + replay[best["E5"]]).argmax(1)]
    validation["B1 + E5, average of the probabilities"] = scores(yv, two)
    f1 = lambda p, i: f1_score(yv[i], p[i], average="macro", zero_division=0)
    # If this interval contains 0, the average is not really better: we keep the simplest, B1.
    average_gain = interval(lambda i: f1(two, i) - f1(one, i), len(yv), 300)

    # ---- the final models, on the whole training part ----
    part = {s: (df["split"] == s).to_numpy() for s in ("train", "test")}
    fitted, prob = {}, {}
    for kind, name in best.items():
        fitted[kind], prob[kind] = fit_predict(name, inputs[CANDIDATES[name][0]], y, part["train"], part["test"])
    both = (prob["B1"] + prob["E5"]) / 2

    # ---- the test set, once ----
    true = y[part["test"]]
    predicted = {
        "B0": classes[prob["B0"].argmax(1)], "B1": classes[prob["B1"].argmax(1)],
        "E5": classes[prob["E5"].argmax(1)], "B1+E5": classes[both.argmax(1)],
    }
    macro = lambda p: lambda i: f1_score(true[i], p[i], average="macro", zero_division=0)
    test = {k: {**scores(true, p), "macro_f1_95": interval(macro(p), len(true), 300)}
            for k, p in predicted.items()}
    gain = lambda a, b: interval(lambda i: macro(predicted[a])(i) - macro(predicted[b])(i), len(true), 300)

    final = predicted["B1"]
    top = prob["B1"].max(1)
    confidence = [
        {"from": lo, "to": hi, "n": int(m.sum()), "accuracy": round(float((final == true)[m].mean()), 3)}
        for lo, hi in [(0, .5), (.5, .7), (.7, .9), (.9, 1.01)] if (m := (top >= lo) & (top < hi)).any()
    ]
    matrix = confusion_matrix(true, final, labels=classes)

    errors = df[part["test"]].assign(predicted=final, probability=top.round(3))
    errors = errors[errors["category"] != errors["predicted"]]
    errors[["id", "category", "predicted", "probability", "issue", "text"]].to_csv(
        RESULTS / "category_errors.csv", index=False)
    pairs = errors.groupby(["category", "predicted"]).size().sort_values(ascending=False).head(12)

    MODELS.mkdir(exist_ok=True)
    joblib.dump({"words": fitted["B1"], "meaning": fitted["E5"]},
                MODELS / "category.joblib", compress=3)
    save("category", {
        "seed": SEED, "validation_texts": len(yv), "validation": validation, "chosen_on_validation": best,
        "validation_gain_95 of B1+E5 over B1": average_gain, "test": test,
        "test_gain_95": {"E5 - B1": gain("E5", "B1"), "B1+E5 - B1": gain("B1+E5", "B1")},
        "per_category_f1": {k: dict(zip(classes, f1_score(true, p, average=None, labels=classes,
                            zero_division=0).round(3).tolist(), strict=True))
                            for k, p in predicted.items()},
        "accuracy_by_probability": confidence,
        "confusion": {"labels": classes.tolist(), "rows": matrix.tolist()},
        "errors": len(errors),
        "most_common_errors": [{"true": a, "predicted": b, "n": int(n)} for (a, b), n in pairs.items()],
    })


if __name__ == "__main__":
    main()
