"""Every path, name and fixed setting of the project, in one place."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA, MODELS, RESULTS = ROOT / "data", ROOT / "models", ROOT / "results"

RAW_ZIP = DATA / "raw" / "CCDB_Export_15_January_2026_through_February_2026.zip"
COMPLAINTS = DATA / "complaints.csv"  # the clean dataset, one row per complaint
FRENCH_TEST = DATA / "french_test.csv"  # test complaints translated into French
FRENCH_VAL = DATA / "french_val.csv"
EMBEDDINGS = DATA / "embeddings.npy"  # one vector per row of COMPLAINTS, same order
RAW_EMBEDDINGS = DATA / "embeddings_raw.npy"  # before the length correction, only to compare
LENGTH_AVERAGES = DATA / "length_averages.npz"
DATABASE = DATA / "app.db"
WEB = ROOT / "web" / "dist"

SEED = 42

# The complaints are split by date: we learn from the past and are tested on the future,
# exactly like a real system. The end dates are included.
TRAIN_END, VAL_END = "2026-02-07", "2026-02-14"

# The 11 official CFPB products, with a short name for the screen.
CATEGORIES = {
    "Debt collection": "Debt collection",
    "Checking or savings account": "Bank account",
    "Credit card": "Credit card",
    "Money transfer, virtual currency, or money service": "Money transfer",
    "Mortgage": "Mortgage",
    "Vehicle loan or lease": "Vehicle loan",
    "Credit reporting or other personal consumer reports": "Credit report",
    "Payday loan, title loan, personal loan, or advance loan": "Personal loan",
    "Student loan": "Student loan",
    "Prepaid card": "Prepaid card",
    "Debt or credit management": "Debt management",
}

# Pretrained models (Hugging Face), all small enough for a laptop without a GPU.
ENCODER = "intfloat/multilingual-e5-small"  # MIT licence, 118 M parameters, 100 languages
NER = "Davlan/distilbert-base-multilingual-cased-ner-hrl"  # AFL-3.0, names/places in 10 languages
TRANSLATOR = "Helsinki-NLP/opus-mt-en-fr"
TRANSLATOR_VERSION = "4332b70354cf866d5fde0000a7f895d5869ddf6e"  # same weights, in the safe format  # Apache-2.0, only used to build the French test set
MAX_TOKENS = 256  # longer complaints are cut here
