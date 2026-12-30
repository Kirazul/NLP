"""Step 7. Do the alerts work? We hide artificial incidents in the real data and count.

    uv run python scripts/s7_alerts.py

False alerts: shuffle all the dates. Nothing is really growing any more, so every alert is false.
Detection: add x % more complaints to one random problem in one random week. Is it flagged?
Causes: give 60 % of the added complaints the same company. Is this company named first?
"""

import numpy as np
import pandas as pd
from common import load, save

from complaintlens.config import SEED
from complaintlens.problems import N_PROBLEMS, group, typical_words
from complaintlens.trends import (
    WEEKS,
    WINDOW,
    find_alerts,
    probable_causes,
    week_of,
    weekly_counts,
)


def last_week_rule(counts: np.ndarray) -> set[tuple[int, int]]:
    """Baseline: what a simple dashboard does, 'at least 10 and +50 % compared with last week'."""
    return {(w, p) for w in range(WINDOW, WEEKS) for p in range(counts.shape[1])
            if counts[w, p] >= 10 and counts[w, p] >= 1.5 * counts[w - 1, p]}


def our_rule(counts: np.ndarray) -> set[tuple[int, int]]:
    return {(a["week"], a["group"]) for a in find_alerts(counts, counts.sum(1))}


def main() -> None:
    df, vectors = load()
    df["problem"], _ = group(vectors)
    names = typical_words(df["clean"].tolist(), df["problem"].to_numpy())
    df["week"] = week_of(df["date"])
    rows = df[df["week"] >= 0].reset_index(drop=True)
    week, problem = rows["week"].to_numpy(), rows["problem"].to_numpy()
    company, company_names = pd.factorize(rows["company"])
    counts, rng = weekly_counts(week, problem, N_PROBLEMS), np.random.default_rng(SEED)
    rules = {"+50 % vs last week": last_week_rule, "ours (z-score on shares)": our_rule}

    n_shuffles = 200
    false, false_company = dict.fromkeys(rules, 0), 0
    for _ in range(n_shuffles):
        shuffled = rng.permutation(week)
        fake = weekly_counts(shuffled, problem, N_PROBLEMS)
        false_company += len(our_rule(weekly_counts(shuffled, company, len(company_names))))
        for name, rule in rules.items():
            false[name] += len(rule(fake))
    false_per_week = {n: round(c / n_shuffles / (WEEKS - WINDOW), 3) for n, c in false.items()}

    detection = {n: {} for n in rules}
    trials = 400
    for extra in (0.25, 0.5, 1.0, 2.0):
        found = dict.fromkeys(rules, 0)
        for _ in range(trials):
            w, p = rng.integers(WINDOW, WEEKS), rng.integers(N_PROBLEMS)
            changed = counts.copy()
            usual = counts[w - WINDOW : w, p].sum() / counts[w - WINDOW : w].sum() * counts[w].sum()
            changed[w, p] = rng.poisson(usual * (1 + extra))
            for name, rule in rules.items():
                found[name] += (w, p) in rule(changed)
        for name in rules:
            detection[name][f"+{extra:.0%}"] = round(found[name] / trials, 3)

    records = rows[["company", "state"]].to_dict("records")
    companies = rows["company"].value_counts().index[:100]
    ours = most_frequent = 0
    n_causes = 200
    for _ in range(n_causes):
        w, p = rng.integers(WINDOW, WEEKS), rng.integers(N_PROBLEMS)
        inside = [records[i] for i in np.flatnonzero((week == w) & (problem == p))]
        normal = [records[i] for i in np.flatnonzero((week < w) & (week >= w - WINDOW) & (problem == p))]
        guilty = rng.choice(companies)
        for j in range(len(inside)):
            other = records[rng.integers(len(records))]
            inside.append({**other, "company": guilty} if rng.random() < 0.6 else other)
        causes = probable_causes(inside, normal, ["company", "state"])
        ours += bool(causes) and causes[0]["value"] == guilty
        values = [r["company"] for r in inside]
        most_frequent += max(set(values), key=values.count) == guilty

    def real(table, title):
        return [{**a, "group": title(a["group"])} for a in find_alerts(table, table.sum(1))]

    save("alerts", {
        "weeks": WEEKS, "complaints": len(week), "false_alerts_per_week": false_per_week,
        "detection_rate": detection, "trials_per_size": trials,
        "cause_found_first": {"most frequent company": most_frequent / n_causes,
                              "ours (over-represented)": ours / n_causes, "trials": n_causes},
        "false_company_alerts_per_week": round(false_company / n_shuffles / (WEEKS - WINDOW), 3),
        "real_problem_alerts": real(counts, lambda g: ", ".join(names[g][:3])),
        "real_company_alerts": real(weekly_counts(week, company, len(company_names)),
                                    lambda g: company_names[g])})


if __name__ == "__main__":
    main()
