"""Step 9. Everything the app shows -> data/app.db and data/problem_centres.npy.

    uv run python scripts/s9_build_app.py
"""

import numpy as np
import pandas as pd
from common import load

from complaintlens import store
from complaintlens.clean import detect_language, hide_personal_data
from complaintlens.config import DATA, DATABASE
from complaintlens.extract import _AMOUNT
from complaintlens.priority import score_priority
from complaintlens.problems import N_PROBLEMS, group, title, typical_words
from complaintlens.trends import (
    FIRST_DAY,
    WINDOW,
    find_alerts,
    probable_causes,
    week_of,
    weekly_counts,
)


def alerts_for(kind: str, rows: pd.DataFrame, column: str, look_at: list[str], name) -> list[dict]:
    """The alerts of every problem (or company), with what these complaints have in common.

    A growing problem is compared with the same problem in the four weeks before. A growing company
    often had almost no complaints before, so it is compared with all the complaints of those weeks.
    """
    group_number, keys = pd.factorize(rows[column])
    counts = weekly_counts(rows["week"].to_numpy(), group_number, len(keys))
    out = []
    for a in find_alerts(counts, counts.sum(1)):
        number = a.pop("group")
        key = keys[number]
        inside = rows[(rows[column] == key) & (rows["week"] == a["week"])]
        before = rows[(rows["week"] < a["week"]) & (rows["week"] >= a["week"] - WINDOW)]
        if kind == "problem":
            before = before[before[column] == key]
        causes = probable_causes(inside.to_dict("records"), before.to_dict("records"), look_at)
        start = pd.Timestamp(FIRST_DAY) + pd.Timedelta(weeks=a["week"])
        out.append({**a, "kind": kind, "key": str(key), "name": name(key),
                    "week_start": str(start.date()), "causes": causes[:5],
                    "problem": int(inside["problem"].mode()[0]), "weeks": counts[:, number].tolist()})
    return out


def main() -> None:
    df, vectors = load()
    problem, centres = group(vectors)
    np.save(DATA / "problem_centres.npy", centres)
    names = typical_words(df["clean"].tolist(), problem)
    df["problem"] = problem
    titles = [title(words) for words in names]
    df["title"] = [titles[p] for p in problem]
    df["week"] = week_of(df["date"])

    rows = []
    for i, c in enumerate(df.itertuples()):
        text, _ = hide_personal_data(c.clean)
        p = score_priority(text, _AMOUNT.findall(text))
        rows.append({"row": i, "id": c.id, "date": c.date, "category": c.category, "issue": c.issue,
                     "company": c.company, "state": c.state, "text": text,
                     "language": detect_language(text)[0], "level": p["level"], "score": p["score"],
                     "reasons": p["reasons"], "problem": int(c.problem), "vector": None})

    in_weeks = df[df["week"] >= 0].reset_index(drop=True)
    counts = weekly_counts(in_weeks["week"].to_numpy(), in_weeks["problem"].to_numpy(), N_PROBLEMS)
    alerts = [
        *alerts_for("problem", in_weeks, "problem", ["company", "state", "issue"], lambda p: titles[p]),
        *alerts_for("company", in_weeks, "company", ["issue", "title", "state"], str),
    ]

    DATABASE.unlink(missing_ok=True)
    with store.connect() as db:
        db.executescript(store.SCHEMA)
        store.insert(db, "complaints", rows)
        store.insert(db, "problems", [
            {"id": p, "name": titles[p], "words": names[p],
             "size": int((problem == p).sum()),
             "category": df["category"][problem == p].mode()[0],
             "main_issue": df["issue"][problem == p].mode()[0], "weeks": counts[:, p].tolist()}
            for p in range(N_PROBLEMS)])
        store.insert(db, "alerts", alerts)
    print(f"{len(rows)} complaints, {N_PROBLEMS} problems, {len(alerts)} alerts -> {DATABASE.name}")


if __name__ == "__main__":
    main()
