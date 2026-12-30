"""The whole application, from the HTTP request to the database (uses the real models and data)."""

import shutil

import pytest
from fastapi.testclient import TestClient

from complaintlens import api, store
from complaintlens.config import DATABASE

pytestmark = pytest.mark.skipif(not DATABASE.exists(), reason="build the data first (see README)")

THEFT = (
    "Someone stole my card and took $2,400 from my account on March 3. I called Chase Bank three "
    "times and nobody helps me. Write to me at amy.jones@gmail.com. My name is Amy Jones."
)


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    copy = tmp_path_factory.mktemp("db") / "app.db"  # tests never write in the real database
    shutil.copy(DATABASE, copy)
    real, store.DATABASE = store.DATABASE, copy
    with TestClient(api.app) as c:
        yield c
    store.DATABASE = real


def test_overview_counts_agree(client):
    o = client.get("/api/overview").json()
    assert sum(o["levels"].values()) == o["complaints"] == sum(p["size"] for p in o["problems"])
    assert {a["kind"] for a in o["alerts"]} == {"problem", "company"}


def test_analysis_is_complete_and_hides_personal_data(client):
    r = client.post("/api/analyze", json={"text": THEFT}).json()
    assert "amy.jones" not in r["text"] and "Amy Jones" not in r["text"]
    assert {"EMAIL", "NAME"} <= set(r["hidden"])
    assert r["priority"]["level"] == "High" and r["priority"]["reasons"]
    assert r["facts"]["amounts"] == ["$2,400"]
    assert len(r["similar"]) == 5 and len(r["fingerprint"]) == 384


def test_french_complaint(client):
    r = client.post("/api/analyze", json={"text":
        "Ma voiture a été saisie alors que j'avais payé toutes les mensualités de mon crédit auto."}).json()
    assert r["language"]["code"] == "fr"
    assert r["category"]["name"] == "Vehicle loan"


def test_very_short_french_questions_beat_chance(client):
    """Chance alone gives about 10 right products out of 100. Measured when we wrote this: 36.
    Six French words are hard (see results/search.json): we check a clear signal, not perfection.
    """
    questions = {
        "ils ont saisi ma voiture": "Vehicle loan",
        "ma carte de crédit a été débitée deux fois": "Credit card",
        "je n'arrive plus à payer mon prêt immobilier": "Mortgage",
        "on me réclame une dette qui n'est pas la mienne": "Debt collection",
        "la banque a fermé mon compte sans explication": "Bank account",
        "mon prêt étudiant n'a pas été annulé": "Student loan",
        "il y a une erreur dans mon rapport de crédit": "Credit report",
        "l'argent envoyé à mon ami n'est jamais arrivé": "Money transfer",
        "ma carte prépayée ne fonctionne pas": "Prepaid card",
        "le taux de mon prêt personnel est beaucoup trop élevé": "Personal loan",
    }
    right = sum(
        c["category"] == product
        for q, product in questions.items()
        for c in client.get("/api/search", params={"q": q}).json()[:10]
    )
    assert right >= 25


@pytest.mark.parametrize("text", ["", "   ", "hello", "Mi banco cobró dos veces la misma compra y no responde nadie"])
def test_impossible_texts_are_refused_with_a_reason(client, text):
    answer = client.post("/api/analyze", json={"text": text})
    assert answer.status_code == 422 and len(answer.json()["detail"]) > 20


def test_added_complaint_is_stored_masked_and_can_be_found(client):
    new = client.post("/api/complaints", json={"text": THEFT})
    assert new.status_code == 201
    saved = client.get(f"/api/complaints/{new.json()['id']}").json()
    assert "amy.jones" not in saved["text"] and "[NAME]" in saved["text"]
    assert not {"NAME", "EMAIL"} & set(saved["facts"]["organisations"] + saved["facts"]["places"])
    found = client.get("/api/search", params={"q": saved["text"]}).json()
    assert found[0]["id"] == new.json()["id"]


def test_filters_and_pages(client):
    page = client.get("/api/complaints", params={"category": "Mortgage", "level": "High", "size": 10}).json()
    assert len(page["items"]) == 10 and page["total"] > 10
    assert all(c["category"] == "Mortgage" and c["level"] == "High" for c in page["items"])


@pytest.mark.parametrize("q", ['"', "' OR 1=1 --", "NEAR(", "* * *", "a" * 1500])
def test_strange_searches_do_not_break(client, q):
    for mode in ("words", "meaning"):
        assert client.get("/api/search", params={"q": q + " ", "mode": mode}).status_code == 200


def test_unknown_pages(client):
    assert client.get("/api/problems/999").status_code == 404
    assert client.get("/api/complaints/none").status_code == 404
