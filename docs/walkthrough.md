# CareerLens technical interview walkthrough

## Trace one request

```mermaid
flowchart LR
  CSV[Raw or sample CSV] --> DB[(SQLite)]
  DB --> Jobs[Job dictionaries]
  UI[Streamlit text or PDF] --> API[FastAPI]
  API --> Extract[Local rules or structured LLM]
  Jobs --> Extract
  Extract --> Rank[Cosine and skill coverage]
  Jobs --> Rank
  Rank --> Full[Score all catalog jobs]
  Full --> Five[Sort and explain five]
  Five --> UI
  Extract --> Compare[Compare supplied employers]
  Compare --> UI
  DB --> Eval[Held-out evaluation]
  Eval --> Reports[JSON reports]
```

Start with database/db.py. The supplied exports contain quoted arrays, so parsing skills as comma-separated words would damage multiword terms. The importer keeps structured payloads and indexes labels separately. See data.md for integrity checks.

Open frontend/app.py. Streamlit reruns the script on submission. The first form reads PDF text with pypdf or uses a pasted resume. It posts JSON to backend/main.py. Search constrains lengths and methods. The health route reports the catalog size and remote mode. The second form uses the active resume input independently of search. Use synthetic inputs in demos because an enabled LLM receives document text.

In extract.py, parse skills against the catalog or validate provider JSON. Quote checks reduce unsupported facts. Years can be wrong when a resume lists several durations. Missing or ambiguous experience stays unknown and removes the level component. See extraction.md for examples.

## Explain a score

In src/rank.py, job_text combines title, industry and both skill lists. profile_text uses role, industry when available and skills. Free-text interests join the query. TF-IDF downweights common words and uses adjacent word pairs. L2-normalized sparse vectors make their dot product cosine similarity. Neural modes substitute dense vectors from src/neural.py. Negative cosine is clipped to zero.

Retrieval computes cosine similarity and skill coverage across the catalog. The second stage awards up to 52 points for required coverage, 28 for cosine, six for optional skills and 14 for matching experience band. When experience is unknown it normalizes the remaining weights. Exact role breaks equal scores. Junior means under three years, Mid means three to under six. The rest are Senior. These are design assumptions. Positive preference tokens absent from negative quotes earn up to 5% of the remaining margin. The result is scaled to 100.

Example calculation with 3 of 4 required skills, cosine 0.5, no optional match and matching level gives 39 + 14 + 0 + 14 = 67. The gap list is a set difference in posting order. The suggestion chooses the first missing skill. A missing mention cannot establish lack of ability.

For /compare, each pasted description defines the skill denominator. The formula uses coverage plus the same review bonus. This avoids inventing associations between employers and synthetic jobs. It cannot distinguish mandatory from desirable skills in pasted text.

## Evaluate honestly

src/evaluate.py inverts job labels through db.relevant(). It samples 100 labelled resume IDs below 2000 with seed 42. Neural training excludes that range. Jobs are shared, so this tests new candidates against a known catalog. Each method retrieves five jobs from 2,500. Tests use structured profiles with industry available and bypass PDF and LLM extraction.

Precision@5 averages hits divided by five. Micro precision is identical because every list has five entries. Recall divides total hits by 748 listed positives. F1 is twice the hits divided by predictions plus positives. The timer includes ranking and explanation assembly. First-query time can include index construction. Warm median excludes the first query and all network and UI work.

Hybrid missed every label for R_001311. Its first choice J_000485 matches all three required skills and the candidate's Mid Project Manager role but is in FinTech. Labelled J_001380 matches Cybersecurity and requires Process Improvement, which the profile lacks. This illustrates a trade-off between full coverage and industry alignment. Ask human reviewers to judge unlisted results before changing weights. Reserve new validation and test sets for future tuning.

## Interview questions

**Why keep an API between Python components?** FastAPI exposes typed contracts that a second client can reuse. Direct calls would reduce deployment complexity. tests/ui_smoke.py submits Streamlit widgets through FastAPI TestClient while tests/test_api.py exercises the app in process.

**Why cache the job index?** Jobs change slowly. index() retains fitted vectors per method and transforms one query per request. Restart workers after catalog updates. At larger scale use versioned indexes and approximate nearest neighbors.

**Why two stages?** First compute retrieval features, then apply explicit ranking signals. The catalog is small enough for full final scoring. A future approximate shortlist would need a retrieval recall check.

**What does a low score mean?** The observed profile has limited overlap under these weights. Sparse labels and synthetic data prevent conclusions about employability. The dataset records top resumes per job, which differs from asking graduates to judge jobs.

**How would you operate the service?** launch.py starts a loopback API, waits for readiness and supervises Streamlit. Docker packages a small sample for reproducible demos. Separate services allow independent scaling. Before public use add authentication, rate limits, bounded PDF processing, provider consent and monitoring.

**What would you test next?** Use consented resumes, independently judged opportunities and review annotations. Measure extraction quality, subgroup errors, role diversity and recommendation usefulness separately.

## Resume bullet

Built CareerLens with Python, FastAPI, Streamlit and SQLite. Implemented explainable top-five matching and compared retrieval methods on 100 held-out synthetic profiles against 2,500 job descriptions.

## AI Engineer interview questions

**Is this RAG?** The recommendation engine retrieves jobs from SQLite-backed indexes and shows their evidence. It does not pass retrieved jobs into a language model to generate an answer. The optional LLM receives the user's document and JSON schema for field extraction. A future RAG design could pass a small selection of job evidence into a text-generation stage and validate its citations. The current explanation is deterministic.

**What do the two ML frameworks do?** PyTorch runs a pretrained MiniLM sentence encoder via Sentence Transformers. CareerLens does not fine-tune its weights. TensorFlow trains a task-specific encoder with a shared embedding and BiLSTM for both sides. It learns to bring listed pairs closer and unlisted sampled pairs farther away using mean squared error on cosine targets. Both cache normalized job embeddings.

**How do you know padding is ignored?** Embedding rows include padded positions, but the encoder passes a boolean validity mask to both recurrent directions. A test changes the length and values of masked timesteps and checks the final vector stays the same. Final vectors have no time axis and carry no mask downstream.

**Why are Precision@5 and recall both low?** Each job labels exactly 30 candidates. Inverting the shortlist leaves many reasonable candidate-to-job pairs unjudged. The benchmark also counts different catalog IDs even when job descriptions or titles are close. Report misses as label misses and use blinded independent judgments to evaluate recommendation utility.

**What is cached and what gets persisted?** SQLite stores source records and synthetic relevance edges. Python caches the job dictionaries and per-method encoders or vector indexes in process. The Streamlit session stores the latest recommendation result. The API does not write submitted resumes to SQLite. Restart after a database rebuild or model replacement.

**How would you debug a wrong role?** Compare the extracted role, skills and years with the actual resume. Check the job metadata and raw point components. Determine whether the issue came from extraction, text similarity, score weights or incomplete labels. Add the smallest regression case before changing the relevant component.
