---
title: CareerLens
sdk: docker
app_port: 7860
---

# CareerLens

[Live demo](https://careerlensfindyourcorrectjob.streamlit.app/)

CareerLens turns a searchable PDF or pasted resume into an editable profile, ranks sample job openings, and explains the match and skill gaps. You can also compare actual postings you find and bring your own workplace review excerpts. Match scores express overlap under the ranking rules and do not predict hiring outcomes.

![CareerLens resume workspace](docs/screenshots/workspace.jpg)

<details>
<summary>Recommendations, employer comparison, and evaluation screenshots</summary>

The screenshots use a synthetic test profile and a fictional employer.

![Match score, skill coverage, experience alignment, and score explanation](docs/screenshots/recommendations.jpg)

![Employer comparison with skill gaps and review evidence](docs/screenshots/employer-comparison.jpg)

![Model quality and latency dashboard](docs/screenshots/evaluation.jpg)

</details>

## Run locally

Use Python 3.13. From the repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m database.db
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open a second terminal in the same directory:

```powershell
$env:CAREERLENS_API = "http://127.0.0.1:8000"
.\.venv\Scripts\python.exe -m streamlit run frontend/app.py --server.address 127.0.0.1 --server.port 8501
```

Open the [Streamlit app](http://127.0.0.1:8501/) or [local FastAPI docs](http://127.0.0.1:8000/docs). Keep both processes running. If the app reports an unavailable API, visit [API health](http://127.0.0.1:8000/health) first. A fresh checkout seeds the database from 50 synthetic postings and 15 synthetic profiles. Full research data is optional and is described in [dataset and licensing notes](docs/data.md).

On Windows, a long checkout path can cause pip to fail with WinError 206 while unpacking Streamlit. Move the checkout to a short path or create the virtual environment in a short path and use that environment's Python in both terminals.

The default extractor runs locally and needs no key. Set environment variables only for an intentionally configured [remote extraction provider](docs/extraction.md). The app does not load the example environment file automatically.

## Demo workflow

1. **Resume workspace.** Upload a searchable PDF or paste text. Choose **Extract profile**, then review the role, skills, and duration. You can leave experience blank when it is uncertain.
2. **Recommendations.** Choose **Find my matches** to rank the synthetic catalog with your edits. Open **Why this role matched** to see the contributions behind a score.
3. **Compare employers.** Paste your own company names and job descriptions. An optional review excerpt contributes limited workplace evidence. This uses the reviewed profile and keeps supplied postings separate from the catalog.
4. **Model evaluation.** Switch metrics to compare the seven recorded approaches. Expand **Full results** to see the values used by the charts.

## Architecture

```mermaid
flowchart LR
    Input["Searchable PDF or pasted text"] --> UI["Streamlit workspace"]
    UI -->|"Resume text"| Extract["FastAPI /extract/resume"]
    Extract --> Review["Editable role, experience, skills"]
    Review --> Recommend["/recommend"]
    Review --> Compare["/compare"]
    Catalog[("SQLite synthetic catalog")] --> Recommend
    Recommend --> Ranking["Hybrid ranker and contribution breakdown"]
    Compare --> Evidence["Skill coverage and supplied review excerpts"]
    Ranking --> UI
    Evidence --> UI
    Reports["Committed evaluation JSON"] --> Evaluation["Evaluation dashboard"]
```

PDF text extraction runs in the Streamlit process. FastAPI validates input and routes extraction, ranking, and comparison. The reviewed profile can be sent directly to the matching endpoints. They also accept raw resume text. User resumes and reviews are not added to the SQLite catalog. Text and results can remain in memory in the active Streamlit session.

## Recorded evaluation

100 held-out synthetic profiles, 2,500 postings, and 500 returned positions per method. Values come from the committed [JSON reports and results table](docs/results.md). Latency is the median warmed-up query on the original benchmark machine.

| Method | Precision@5 | Recall | F1 | Warm latency |
| --- | ---: | ---: | ---: | ---: |
| Skill overlap | 3.40% | 2.27% | 2.72% | 7.81 ms |
| TF-IDF | 2.60% | 1.74% | 2.08% | 7.53 ms |
| **Hybrid (app default)** | **4.00%** | **2.67%** | **3.21%** | **11.10 ms** |
| MiniLM | 3.60% | 2.41% | 2.88% | 20.70 ms |
| MiniLM + reranking | 3.00% | 2.01% | 2.40% | 22.17 ms |
| BiLSTM | 2.60% | 1.74% | 2.08% | 306.77 ms |
| BiLSTM + reranking | 4.20% | 2.81% | 3.37% | 292.25 ms |

Hybrid retrieved 20 labelled matches. Each job labels only 30 resumes, so unjudged pairs count as misses and may still be plausible. These experiments use synthetic data and cannot validate usefulness in hiring. See the [evaluation protocol](docs/qa.md), [neural methodology](docs/neural.md), and [technical walkthrough](docs/walkthrough.md).

## Tests

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
$env:PYTHONPATH = (Get-Location).Path
.\.venv\Scripts\python.exe tests/ui_smoke.py
```

To repeat the UI smoke tests against the running FastAPI service, also set `CAREERLENS_SMOKE_LIVE=1` in the test terminal. Optional neural tests require `requirements-ml.txt`, a cached or downloadable MiniLM checkpoint, and `TEST_MINILM=1`. The committed reports do not require the optional models to render.

## Docker and hosted demo

Build and check the Docker image locally before publishing:

```powershell
docker build --pull -t careerlens:release .
docker run --rm --name careerlens -p 127.0.0.1:7860:7860 careerlens:release
```

Open [CareerLens in Docker](http://127.0.0.1:7860/), run the demo workflow with synthetic input, then in another terminal run `docker inspect --format '{{.State.Health.Status}}' careerlens`. Expect `healthy` after startup. The image seeds sample data at build time, runs as a non-root user, and keeps FastAPI on loopback inside the container. The Docker context excludes virtual environments, raw datasets, model weights, generated SQLite files, and secrets.

The image defaults to text-only mode and verifies Linux PDF worker limits during the build. To verify PDF parsing locally in Docker, add `-e CAREERLENS_TEXT_ONLY=0` to the loopback-only Docker command. Running from the Python checkout keeps uploads enabled unless `CAREERLENS_TEXT_ONLY=1` is set. The Linux worker uses kernel limits. On Windows, local parsing has a subprocess timeout and concurrency limit, with no Linux CPU or address-space caps.

### Render portfolio demo

Connect the GitHub branch containing the tested release to a Docker Web Service. Keep the root directory and Docker command blank, select `./Dockerfile` with build context `.`, and set `PORT=7860`. Keep `CAREERLENS_TEXT_ONLY=1` for the first build of the updated revision. After the Docker build and health check pass, set `CAREERLENS_TEXT_ONLY=0` and manually deploy to enable bounded PDF parsing. Leave `CAREERLENS_REQUIRE_PDF_LIMITS=1` (the image default). Set the health check to `/_stcore/health` and turn Auto-Deploy off. Leave `CAREERLENS_API` and all `CAREERLENS_LLM_*` values unset. Test with fictional or de-identified text. The Free Web Service has a public URL, and the worker limits do not add authentication or per-user rate limits.

### Streamlit Community Cloud (free)

Use the tested branch in the [Community Cloud deployment form](https://share.streamlit.io/). Select `streamlit_app.py` as the main file and Python 3.13 in Advanced settings. Leave Secrets empty. Community Cloud launches Streamlit automatically, and the entrypoint starts the existing FastAPI service once on a loopback port. No Docker command or separate service is needed.

PDF upload is enabled with required Linux worker limits. The startup checks those limits before serving the UI, and extraction fails closed if the worker cannot enforce them. Use fictional or de-identified text or PDF for a public demo. The sample database is built from the tracked CSVs on first access. The platform can hibernate or run out of its shared resources.

For a **private staging demo** on Hugging Face, use an approved, committed release revision. [Docker Spaces setup](https://huggingface.co/docs/hub/en/spaces-sdks-docker)

1. Commit the reviewed release files locally and record the commit SHA with `git rev-parse HEAD`. In [New Space](https://huggingface.co/new-space), choose your account, name it `careerlens`, select **Docker** and **CPU Basic**, and create it as **Private**. The README header configures the Docker SDK and port 7860.
2. Export the approved Git revision to a clean temporary directory and upload it. Run this only after approving the release and replace the two placeholder values.

   ```powershell
   $revision = "<approved-commit-sha>"
   $spaceId = "<your-hugging-face-username>/careerlens"
   $release = Join-Path ([System.IO.Path]::GetTempPath()) ("careerlens-" + [guid]::NewGuid())
   New-Item -ItemType Directory -Path $release | Out-Null
   git archive --format=zip -o "$release.zip" $revision
   if ($LASTEXITCODE) { throw "Git archive failed" }
   Expand-Archive -LiteralPath "$release.zip" -DestinationPath $release
   # Install the CLI first if hf is unavailable: python -m pip install --upgrade huggingface_hub
   hf auth login
   hf upload $spaceId $release . --repo-type space --commit-message "Deploy CareerLens portfolio demo"
   ```

3. Leave all `CAREERLENS_LLM_*` values unset for the local extractor. Keep `CAREERLENS_API` unset inside the Space so Streamlit uses its bundled loopback API.
4. Check the Space build and runtime logs. Once running, verify the landing page, PDF extraction, edited-profile matching, employer comparison, both benchmark charts, and a restart with synthetic inputs.

## Limitations and release boundaries

- Local role and experience extraction is heuristic. Employment dates can be approximated from explicit month ranges, and complex histories may need correction. Scanned PDFs require OCR elsewhere. The input limit is 5 MB and 12 pages.
- On Linux, a separate PDF process has caps of 2 CPU seconds, 128 MiB of virtual address space, and a 5-second wall timeout. One parse can run at a time per Streamlit process. Existing 5 MB, 12-page, and 30,000-character limits still apply. The hosted container rejects parsing if required kernel limits cannot be set. These controls bound parsing per attempt. Use public ingress rate limits and a privacy notice before accepting real resumes at scale. [pypdf text extraction memory guidance](https://pypdf.readthedocs.io/en/stable/user/extract-text.html)
- Use synthetic or de-identified input for demonstrations. If remote extraction is enabled, the configured provider receives the submitted document. Review provider retention, hosting logs, and the privacy notice before inviting the public to upload real resumes.
- Workplace excerpts are supplied by users. CareerLens does not verify the source or infer employer-wide ratings.
- Preserve the upstream dataset attribution and license notices before redistributing the bundled samples. [Dataset provenance](docs/data.md)
