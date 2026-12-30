"""Step 1 of the pipeline: clean the text, find its language, hide personal data."""

import re
import unicodedata

from py3langid.langid import MODEL_FILE, LanguageIdentifier

# --- cleaning -----------------------------------------------------------------------------
# What the CFPB writes over personal details: XXXX, XX/XX/2026, XX/XX/year>
_CFPB_MASK = re.compile(r"(?:X{3,}|\bXX(?![A-Za-z]))(?:[/-][X\d]{2,4})*(?:/(?:year|scrub)>\d{0,4})?")
_SMALL_REPAIRS = [
    (re.compile(r"^b(?=['\"])|\\n"), " "),  # traces of a bad export: b'text\\ntext'
    (re.compile(r"\{(\$[\d.,]*)\}"), r"\1"),  # {$15.00} -> $15.00
    (re.compile(r"\s+"), " "),
    (re.compile(r"…(?: ?…)+"), "…"),
    (re.compile(r"(?<=\() | (?=[,.)%]|'s\b)"), ""),  # "( the bank 's fee , 5 % )"
]


def clean(text: str) -> str:
    """Normalise the characters, show the details hidden by the CFPB as "…", tidy the spaces.

    We keep case, punctuation, stop words and negations on purpose: 'not', 'never' and 'no'
    carry the meaning of a complaint, and the encoder was trained on natural sentences.
    """
    text = _CFPB_MASK.sub(" … ", unicodedata.normalize("NFKC", text))
    for pattern, new in _SMALL_REPAIRS:
        text = pattern.sub(new, text)
    return text.strip(" ,")


# --- language -----------------------------------------------------------------------------
SUPPORTED = {"en": "English", "fr": "French"}
_ANY_LANGUAGE = LanguageIdentifier.from_model_file(MODEL_FILE, norm_probs=True)
_EN_OR_FR = LanguageIdentifier.from_model_file(MODEL_FILE, norm_probs=True)
_EN_OR_FR.set_languages(list(SUPPORTED))


def detect_language(text: str) -> tuple[str, float]:
    """('fr', 0.99): the most likely language code and how sure the detector is.

    No detector is reliable on a few words, so very short texts are only told English or French.
    """
    code, probability = _ANY_LANGUAGE.classify(text)
    if code not in SUPPORTED and len(text.split()) < 6:
        code, probability = _EN_OR_FR.classify(text)
    return code, float(probability)


# --- personal data ------------------------------------------------------------------------
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_IBAN = re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){3,7}(?: ?[A-Z0-9]{1,3})?\b")
_NUMBER = re.compile(r"(?<![\w$€])\+?\(?\d[\d ().-]{6,22}\d(?!\w)")


def _luhn(digits: str) -> bool:
    """The checksum every bank card number satisfies: it separates cards from other numbers."""
    total = 0
    for i, d in enumerate(map(int, reversed(digits))):
        total += d if i % 2 == 0 else (d * 2 - 9 if d > 4 else d * 2)
    return total % 10 == 0


def _kind_of_number(raw: str) -> str | None:
    digits = re.sub(r"\D", "", raw)
    if 13 <= len(digits) <= 19 and _luhn(digits):
        return "CARD"
    if re.fullmatch(r"\d{3}-\d{2}-\d{4}", raw):
        return "SSN"
    is_date = re.fullmatch(r"\d{1,4}[./-]\d{1,2}[./-]\d{1,4}", raw.strip())
    if 8 <= len(digits) <= 13 and not is_date and (raw[0] in "+(0" or re.search(r"[ .-]", raw)):
        return "PHONE"
    return None


def hide_personal_data(text: str) -> tuple[str, list[str]]:
    """Replace e-mails, cards, IBANs, SSNs and phone numbers by [EMAIL], [CARD]...

    Returns the safe text and the list of kinds that were hidden (never the values).
    """
    found: list[str] = []

    def put(kind: str) -> str:
        found.append(kind)
        return f"[{kind}]"

    def number(m: re.Match[str]) -> str:
        kind = _kind_of_number(m.group())
        return put(kind) if kind else m.group()

    text = _EMAIL.sub(lambda m: put("EMAIL"), text)
    text = _IBAN.sub(lambda m: put("IBAN"), text)
    return _NUMBER.sub(number, text), found
