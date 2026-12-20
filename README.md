---
title: CareerLens
sdk: docker
app_port: 7860
---

# CareerLens

Explore five synthetic openings or compare employer vacancies you supply. Scores measure fit under a ranking rule. They do not estimate hiring odds.

## Run from the repository root

Use Python 3.13. On a clean checkout create the environment with `python -m venv venv`. In PowerShell run

```powershell
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
# Only on a fresh checkout for full data and evaluation
# python scripts/download_datasets.py
python -m database.db
python -m uvicorn backend.main:app
```

In another activated terminal run `python -m streamlit run frontend/app.py --server.address 127.0.0.1`. Open [CareerLens](http://127.0.0.1:8501) or [API docs](http://127.0.0.1:8000/docs). Set environment variables before launch for [remote extraction](docs/extraction.md). Install the core requirements.txt alone if you only want the demo. The example file lists names and is not automatically loaded. Remove sensitive details. Form profiles are processed in memory and never inserted into SQLite.

## Demo

1. Paste “Backend Engineer with 2 years using Java, Python and Docker” or upload a searchable PDF. Scans need external OCR. Enter healthcare as an interest and flexible as a preference.
2. Choose Find my matches. Inspect the parsed profile, skill gaps, and score breakdown on each card.
3. To assess openings you found elsewhere, expand Compare job postings you found. Select the number of postings, then enter a company name and description in each card. An optional employee review can add workplace context to an individual posting.

## Learn the system

[Dataset and licence](docs/data.md) · [Extraction](docs/extraction.md) · [Neural experiments](docs/neural.md) · [Interview walkthrough](docs/walkthrough.md) · [Results](docs/results.md)

## Tests and experiments

```powershell
python -m pytest -q
$env:PYTHONPATH = (Get-Location).Path
python tests/ui_smoke.py  # runs Streamlit against in-process FastAPI routes
python -m src.evaluate   # full data required
python -m pip install -r requirements-ml.txt
python -m src.neural
$env:TEST_MINILM="1"
python -m pytest -q
python -m src.evaluate torch_only torch tensorflow_only tensorflow
```

Optional models need additional RAM, disk and startup time. MiniLM downloads unless cached. Restart after rebuilding the database or changing models.

## Docker demo

Build with `docker build -t careerlens .` and run `docker run --rm -p 127.0.0.1:7860:7860 careerlens`. Open http://localhost:7860. The image uses the tracked sample, local extraction and core dependencies. The UI uses hybrid ranking. The API stays on loopback inside the container.

For hosting, create a Docker Space under your Hugging Face account and upload reviewed tracked files with this README metadata. Check build logs and repeat the demo. Verify redistribution terms first. Keep private pending upload limits, access controls and privacy review. No hosted instance is provisioned by these instructions.

## Quality assurance

See the [ranking audit and human judging workflow](docs/qa.md), [interview walkthrough](docs/walkthrough.md), and [before/after benchmark](docs/results.md). The upload path accepts searchable PDFs up to 5 MB and 12 pages. The sample checkout has no relevance labels. Run the dataset download script and rebuild SQLite to reproduce the synthetic benchmark.
