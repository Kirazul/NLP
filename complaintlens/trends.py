"""Which problems or companies are suddenly growing, and what do these complaints have in common?"""

import math
from collections import Counter

import numpy as np
import pandas as pd
from scipy.stats import fisher_exact

FIRST_DAY, WEEKS = "2026-01-04", 8  # eight full weeks, Sunday to Saturday
WINDOW = 4  # weeks used to know what is "normal"
MIN_COUNT, MIN_Z, MIN_GROWTH = 10, 3.0, 1.5


def week_of(dates: pd.Series) -> np.ndarray:
    """0 for the week of 4 January, 1 for the next one... and -1 for the three days before."""
    return ((pd.to_datetime(dates) - pd.Timestamp(FIRST_DAY)).dt.days // 7).to_numpy()


def weekly_counts(week: np.ndarray, group: np.ndarray, n_groups: int) -> np.ndarray:
    """A table with one line per week and one column per group (a problem or a company)."""
    return np.bincount(week * n_groups + group, minlength=WEEKS * n_groups).reshape(WEEKS, n_groups)


def find_alerts(counts: np.ndarray, totals: np.ndarray) -> list[dict]:
    """counts[w, g] = complaints of group g (a problem or a company) in week w;
    totals[w] = all the complaints of week w.

    We compare *shares*, not raw counts, so a busy week alone raises no alert:
        expected = (share of the group in the last 4 weeks) x (complaints this week)
        z = (count - expected) / sqrt(expected + 1)
    For rare events the usual random variation is about sqrt(expected): z counts how many times
    that variation we are above normal. The +1 avoids huge scores for brand-new groups.
    """
    alerts = []
    for w in range(WINDOW, len(counts)):
        past = slice(w - WINDOW, w)
        for g in range(counts.shape[1]):
            count = int(counts[w, g])
            expected = counts[past, g].sum() / totals[past].sum() * totals[w]
            z = (count - expected) / math.sqrt(expected + 1)
            if count >= MIN_COUNT and z >= MIN_Z and count >= MIN_GROWTH * expected:
                alerts.append({"week": w, "group": g, "count": count,
                               "expected": round(float(expected), 1), "z": round(float(z), 1)})
    return sorted(alerts, key=lambda a: -a["z"])


def probable_causes(alert: list[dict], normal: list[dict], fields: list[str]) -> list[dict]:
    """The field values (a company, a state...) that are unusually frequent inside an alert.

    lift = share inside the alert / share in normal times. Fisher's exact test asks whether the
    difference could be luck, and Benjamini-Hochberg corrects for testing many values at once.
    The result is a *hint* about where to look, never a proof of the cause.
    """
    tests = []
    for field in fields:
        inside = Counter(r[field] for r in alert if r[field])
        outside = Counter(r[field] for r in normal if r[field])
        for value, a in inside.items():
            if a >= 3:
                b = outside[value]
                table = [[a, len(alert) - a], [b, len(normal) - b]]
                tests.append((fisher_exact(table, alternative="greater").pvalue, field, value, a, b))
    tests.sort(key=lambda t: t[0])
    causes, cutoff = [], 0
    for rank, t in enumerate(tests, 1):  # Benjamini-Hochberg: 5 % false discoveries at most
        if t[0] <= 0.05 * rank / len(tests):
            cutoff = rank
    for p, field, value, a, b in tests[:cutoff]:
        share, usual = a / len(alert), (b + 0.5) / (len(normal) + 1)
        causes.append({"field": field, "value": value, "count": a, "share": round(share, 3),
                       "usual_share": round(b / len(normal), 3), "lift": round(share / usual, 1),
                       "p": float(p)})
    return causes
