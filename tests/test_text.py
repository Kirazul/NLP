"""The small bricks that need no model: cleaning, personal data, facts, urgency, language."""

import pytest

from complaintlens.clean import clean, detect_language, hide_personal_data
from complaintlens.extract import find_facts, hide_people
from complaintlens.priority import score_priority


def test_clean_removes_the_cfpb_masks_but_keeps_negations():
    assert clean("On XX/XX/2026,  XXXX did NOT   refund me.") == "On …, … did NOT refund me."
    assert clean("On XX/XX/year>, XXXX XXXX XXXXwithdrew {$15.00}") == "On …, … withdrew $15.00"
    assert clean("the bank 's fee ( 5 % ) at TJ MAXX, card XXXX-XXXX") == "the bank's fee (5%) at TJ MAXX, card …"
    assert clean("b'Hello\\nthere") == "'Hello there"


@pytest.mark.parametrize(("text", "code"), [
    ("My card was charged twice and nobody answers", "en"),
    ("Ma carte a été débitée deux fois et personne ne répond", "fr"),
    ("خدمة سيئة جدا ولم يرد أحد على الهاتف", "ar"),
])
def test_language(text, code):
    assert detect_language(text)[0] == code


@pytest.mark.parametrize(("value", "kind"), [
    ("lea.martin@mail.co.uk", "EMAIL"), ("06 12 34 56 78", "PHONE"), ("(415) 555-0134", "PHONE"),
    ("+216 22 333 444", "PHONE"), ("4111 1111 1111 1111", "CARD"), ("4111111111111111", "CARD"),
    ("123-45-6789", "SSN"), ("FR76 3000 6000 0112 3456 7890 189", "IBAN"),
])
def test_personal_data_is_hidden(value, kind):
    safe, found = hide_personal_data(f"Please use {value} to reach me.")
    assert safe == f"Please use [{kind}] to reach me."
    assert found == [kind]


@pytest.mark.parametrize("text", [
    "I lost $1,250.00 on 12/05/2026", "between 2026-01-05 and 2026-02-05", "reference 1234567",
    "15 U.S.C. 1692e", "a balance of 12 500,00 €",
])
def test_ordinary_numbers_stay_visible(text):
    assert hide_personal_data(text) == (text, [])


def test_people_are_hidden_but_companies_stay():
    text = "Karim called Chase"
    names = [{"kind": "person", "text": "Karim", "start": 0, "end": 5},
             {"kind": "organisation", "text": "Chase", "start": 13, "end": 18}]
    assert hide_people(text, names) == "[NAME] called Chase"
    assert find_facts(text, names)["organisations"] == ["Chase"]


def test_facts_in_both_languages():
    en = find_facts("They took $1,450.00 on January 12, 2026 and $20 on 01/15/2026.", [])
    fr = find_facts("On m'a débité 1 250,00 € le 3 février 2026.", [])
    assert (en["amounts"], en["dates"]) == (["$1,450.00", "$20"], ["January 12, 2026", "01/15/2026"])
    assert (fr["amounts"], fr["dates"]) == (["1 250,00 €"], ["3 février 2026"])


@pytest.mark.parametrize("amount", ["89,90 €", "12 €", "89.90 EUR", "2 500 dollars", "£40", "12 euros"])
def test_small_and_foreign_amounts(amount):
    assert find_facts(f"J'ai payé {amount} pour rien.", [])["amounts"] == [amount]


def test_urgency_shows_the_exact_words():
    r = score_priority("There was fraudulent activity and I called several times.", [])
    assert [x["words"] for x in r["reasons"]] == ["fraudulent", "several times"]
    assert all(x["words"] in x["evidence"] for x in r["reasons"])


def test_urgency_explains_itself():
    r = score_priority("They never authorized it? No: I never authorized it. I can't pay my rent.", ["$1,450.00"])
    assert r["level"] == "High"
    assert r["score"] == sum(x["points"] for x in r["reasons"]) == 75
    assert {x["name"] for x in r["reasons"]} == {"Fraud or theft", "Financial hardship", "Large amount"}


def test_same_complaint_same_urgency_in_french():
    en = score_priority("My card was stolen. I called several times without any answer.", [])
    fr = score_priority("Ma carte a été volée. J'ai appelé plusieurs fois sans réponse.", [])
    assert (en["level"], en["score"]) == (fr["level"], fr["score"]) == ("High", 55)


def test_a_calm_message_is_not_urgent():
    assert score_priority("The new application is a bit slow.", [])["level"] == "Low"


@pytest.mark.parametrize(("amount", "big"), [("$999.99", False), ("$1,000", True), ("1 250,00 €", True), ("12,50 €", False)])
def test_large_amounts(amount, big):
    assert bool(score_priority("Hello", [amount])["reasons"]) == big
