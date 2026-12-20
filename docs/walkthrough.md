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
  Rank --> Short[100 candidates]
  Short --> Five[Re-rank and explain five]
  Five --> UI
  Extract --> Compare[Compare supplied employers]
  Compare --> UI
  DB --> Eval[Held-out evaluation]
  Eval --> Reports[JSON reports]
```

Start with database/db.py. The supplied exports contain quoted arrays, so parsing skills as comma-separated words would damage multiword terms. The importer keeps structured payloads and indexes labels separately. See data.md for integrity checks.

Open frontend/app.py. Streamlit reruns the script on submission. The first form reads PDF text with pypdf or uses a pasted resume. It posts JSON to backend/main.py. Search constrains lengths and methods. The health route reports the catalog size and remote mode. The second form uses the last submitted resume. Use synthetic inputs in demos because an enabled LLM receives document text.

In extract.py, parse skills against the catalog or validate provider JSON. Quote checks reduce unsupported facts. Years can be wrong when a resume lists several durations. Unknown experience defaults to zero. See extraction.md for examples.

## Explain a score

In src/rank.py, job_text combines title, industry and both skill lists. profile_text uses role, industry when available and skills. Free-text interests join the query. TF-IDF downweights common words and uses adjacent word pairs. L2-normalized sparse vectors make their dot product cosine similarity. Neural modes substitute dense vectors from src/neural.py. Negative cosine is clipped to zero.

The first stage mixes 65% required coverage with 35% cosine. Stable sorting keeps 100 jobs. Re-ranking retains 80% of that score and adds 6% optional coverage and 14% for matching experience band. Junior means under three years, Mid means three to under six. The rest are Senior. These are design assumptions. Positive preference tokens absent from negative quotes earn up to 5% of the remaining margin. The result is scaled to 100.

Example calculation with 3 of 4 required skills, cosine 0.5, no optional match and matching level gives 39 + 14 + 0 + 14 = 67. The gap list is a set difference in posting order. The suggestion chooses the first missing skill. A missing mention cannot establish lack of ability.

For /compare, each pasted description defines the skill denominator. The formula uses coverage plus the same review bonus. This avoids inventing associations between employers and synthetic jobs. It cannot distinguish mandatory from desirable skills in pasted text.

## Evaluate honestly

src/evaluate.py inverts job labels through db.relevant(). It samples 100 labelled resume IDs below 2000 with seed 42. Neural training excludes that range. Jobs are shared, so this tests new candidates against a known catalog. Each method retrieves five jobs from 2,500. Tests use structured profiles with industry available and bypass PDF and LLM extraction.

Precision@5 averages hits divided by five. Micro precision is identical because every list has five entries. Recall divides total hits by 748 listed positives. F1 is twice the hits divided by predictions plus positives. The timer includes ranking and explanation assembly. First-query time can include index construction. Warm median excludes the first query and all network and UI work.

Hybrid missed every label for R_001311. Its first choice J_000485 matches all three required skills and the candidate's Mid Project Manager role but is in FinTech. Labelled J_001380 matches Cybersecurity and requires Process Improvement, which the profile lacks. This illustrates a trade-off between full coverage and industry alignment. Ask human reviewers to judge unlisted results before changing weights. Reserve new validation and test sets for future tuning.

## Interview questions

**Why keep an API between Python components?** FastAPI exposes typed contracts that a second client can reuse. Direct calls would reduce deployment complexity. tests/ui_smoke.py checks the HTTP boundary while tests/test_api.py exercises the app in process.

**Why cache the job index?** Jobs change slowly. index() retains fitted vectors per method and transforms one query per request. Restart workers after catalog updates. At larger scale use versioned indexes and approximate nearest neighbors.

**Why two stages?** A shortlist limits detailed scoring. It can discard a good workplace match before preferences are considered. Measure shortlist recall before shrinking it.

**What does a low score mean?** The observed profile has limited overlap under these weights. Sparse labels and synthetic data prevent conclusions about employability. The dataset records top resumes per job, which differs from asking graduates to judge jobs.

**How would you operate the service?** launch.py starts a loopback API, waits for readiness and supervises Streamlit. Docker packages a small sample for reproducible demos. Separate services allow independent scaling. Before public use add authentication, rate limits, bounded PDF processing, provider consent and monitoring.

**What would you test next?** Use consented resumes, independently judged opportunities and review annotations. Measure extraction quality, subgroup errors, role diversity and recommendation usefulness separately.

## Resume bullet

Built CareerLens with Python, FastAPI, Streamlit and SQLite. Implemented explainable top-five matching and compared retrieval methods on 100 held-out synthetic profiles against 2,500 job descriptions.
