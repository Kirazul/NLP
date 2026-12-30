# ComplaintLens

Reads customer complaints in English or French and turns each one into structured information: facts, category, urgency with its reasons, similar complaints. Over thousands of complaints it finds the recurring problems and warns when one suddenly grows. Everything runs on your own computer: no API key, no text sent anywhere.

NLP semester project, Mohamed Aziz Mansour and Rimel Zouari.

![Overview page: alerts and totals](docs/figures/app-overview.png)

Read the [technical report](docs/report.pdf) or the [slides](docs/slides.pdf).

## Start the application

On a fresh copy, do "Install on another computer" first.

Double-click `start.cmd`, or:

```powershell
uv run uvicorn complaintlens.api:app
```

Then open <http://127.0.0.1:8000>. The first start takes about 20 seconds. Stop it with Ctrl+C.

## Install on another computer

You need Windows, macOS or Linux, 8 GB of memory, 4 GB of disk and [uv](https://docs.astral.sh/uv/) (it installs the right Python by itself).

1. Download `1-application.zip` from the [release](https://github.com/Kirazul/NLP/releases/latest) and extract it in this folder, so that `data/app.db` and `models/category.joblib` exist.
2. Install the libraries:

```powershell
uv sync
```

Two pretrained models (about 1 GB) are downloaded from Hugging Face the first time they are used, then work offline.

The interface is already built in `web/dist`. To change it you need Node.js 24 and pnpm: `cd web`, `pnpm install`, `pnpm build` (or `pnpm dev`, with the Python server running).

## Data

The large files are in the release, not in the repository. `1-application.zip` is enough to run the application; to run the experiments again, also extract `2-original-data.zip` and `3-experiments.zip` here. The CFPB export is `data/raw/CCDB_Export_15_January_2026_through_February_2026.zip`; the commands below rebuild everything from it. It comes from <https://www.consumerfinance.gov/data-research/consumer-complaints/>. Since August 2026 the CFPB no longer publishes the texts, so keep this file. Details in [docs/data_card.md](docs/data_card.md).

## Reproduce every number

Run in this order. Each script explains itself in its first lines and writes its numbers in `results/`.

| Command | What it does | Time* |
|---|---|---|
| `uv run python scripts/s1_prepare_data.py` | clean table, copies removed, split by date | 30 s |
| `uv run python scripts/s2_embed.py` | one vector per complaint | 15 min |
| `uv run python scripts/s3_category.py` | category: baselines, choice, test, errors | 5 min |
| `uv run python scripts/s4_french.py` | the same in French | 5 min |
| `uv run python scripts/s5_search.py` | search by words and by meaning | 1 min |
| `uv run python scripts/s6_problems.py` | groups of similar complaints | 1 min |
| `uv run python scripts/s7_alerts.py` | alerts and probable causes | 30 s |
| `uv run python scripts/s8_text_checks.py` | personal data, language, names, urgency, sentiment | 1 min |
| `uv run python scripts/s9_build_app.py` | the database of the application (stop the application first) | 1 min |

*Measured on 16 processor cores, without a graphics card. The seed is fixed (42). Between two runs, validation scores can move by about 0.001 (rounding in parallel computation); test scores and choices were identical.

## Tests

```powershell
uv run pytest
```

## Documents

The report and the slides are built from `docs/*.md`; their numbers are read from `results/`.

```powershell
uv run --group docs python docs/figures.py
uv run --group docs python docs/build.py
```

## Where is what

| Folder | Content |
|---|---|
| `complaintlens/` | the pipeline, one small file per step, and the web server (`api.py`) |
| `scripts/` | preparation and experiments, numbered in order |
| `results/` | the numbers of the report and of the page Evaluation |
| `tests/` | automatic tests |
| `web/` | the interface (React) |
| `docs/` | data card, sources of the PDF documents |

Start reading with `complaintlens/pipeline.py`: it calls every step in order.

To add a word to an urgency signal, edit `complaintlens/priority.py`. To regroup the problems, change `N_PROBLEMS` in `complaintlens/problems.py` and run steps 6, 7 and 9.
