"""Search, alerts and probable causes, on small examples whose answer we know."""

import numpy as np

from complaintlens.search import most_similar
from complaintlens.trends import find_alerts, probable_causes


def test_the_closest_vector_comes_first():
    vectors = np.array([[1, 0], [0, 1], [0.6, 0.8]], dtype=np.float32)
    assert [i for i, _ in most_similar(np.array([0, 1], dtype=np.float32), vectors, 2)] == [1, 2]
    assert len(most_similar(vectors[0], vectors, 10)) == 3  # asking for more than there is


def counts(last_week_first_problem: int, busy: int = 1):
    c = np.full((5, 3), 50)
    c[4] = [last_week_first_problem * busy, 50 * busy, 50 * busy]
    return c, c.sum(1)


def test_a_real_jump_raises_one_alert():
    alerts = find_alerts(*counts(150))
    assert [(a["week"], a["group"], a["count"]) for a in alerts] == [(4, 0, 150)]


def test_a_busy_week_raises_no_alert():
    """Three times more complaints about everything: no problem takes a bigger share."""
    assert find_alerts(*counts(50, busy=3)) == []


def test_a_brand_new_problem_is_seen():
    c, _ = counts(30)
    c[:4, 0] = 0
    assert find_alerts(c, c.sum(1))[0]["group"] == 0


def test_the_cause_is_what_is_unusual_not_what_is_frequent():
    big, small = {"company": "Big bank", "state": "CA"}, {"company": "Small bank", "state": "CA"}
    normal = [big] * 180 + [small] * 20  # Big bank is always frequent
    alert = [big] * 50 + [small] * 50  # Small bank is suddenly frequent
    causes = probable_causes(alert, normal, ["company", "state"])
    assert [c["value"] for c in causes] == ["Small bank"]
    assert causes[0]["share"] == 0.5 and causes[0]["usual_share"] == 0.1
