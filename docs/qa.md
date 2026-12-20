# Ranking and QA audit

## What the labels measure

The catalog has 855 Junior, 825 Mid and 820 Senior jobs. Each of the 2,500 jobs lists exactly 30 resumes. The dataset has 75,000 listed edges across 25 million possible pairs (0.3%). Of 10,000 resumes, 29 have zero labels and 9,971 have 1–27, with median 7. Inverting a job-to-resume top-30 list gives a censored candidate-to-job target. An unlisted pair has unknown relevance. Random unlisted training pairs can therefore include false negatives. Evaluation additionally excludes candidates without labels, so the sample cannot measure coverage for that group.

On the original 100-profile benchmark, hybrid's 500 results included 234 exact roles, 88 same industries and 433 same seniorities. TF-IDF returned 367, 272 and 158 respectively. This confirms that required skills and the seniority rule materially change the lexical ranking. It does not establish the relative importance a graduate assigns to these attributes. The prior walkthrough's R_001311 case is a plausible unjudged recommendation, pending reviewer confirmation.

## Scoring decision

Fixed two structural problems without fitting weights to the test set. The prior 100-job shortlist could discard jobs before accounting for seniority or review evidence. The current ranker evaluates final points over all 2,500 jobs using cached job vectors. Exact title breaks ties among hybrid and neural scores, then catalog order breaks remaining ties. Unknown experience omits the level component and redistributes its weight proportionally. Explicit zero still maps to Junior. Matching roles and levels are reported separately.

The held-out hybrid metrics remained 20/500 hits, 4.00% Precision@5, 2.67% recall, 3.21% F1 and 82/100 profiles with zero hits. The old report is in hybrid_before.json. These observations do not justify tuning the weights. See [current metrics](results.md) for every method and timing.

## Collect independent relevance judgments

Create a JSON array of de-identified profiles with role, skills and optional years_experience and industry. Use real situations with permission or independently designed evaluation scenarios and keep them separate from training data.

```powershell
python -m scripts.human_eval work/review --profiles profiles.json
python -m scripts.human_eval work/review
```

The first command pools the top five from skill coverage, TF-IDF and hybrid and shuffles unique candidate-job pairs. Share only judgments.csv with adjudicators. Keep runs.json private until labels are locked. Enter 2 for a strong plausible match, 1 for adjacent or plausible with meaningful gaps, 0 for irrelevant, and leave uncertain rows blank. Review required skills and expected seniority together. Capture reasons in notes and compare disagreements independently before adjudication. Summarizing reports judged coverage and strict precision where every retrieved pair was judged. It cannot estimate catalog recall from a pooled sample. No human ratings were collected in this run.

## Technical changes

The TensorFlow encoder now passes an explicit padding mask to the recurrent layers and declares that the final vectors carry no time-axis mask. Registered layer types allow save/load without disabling warning checks. Retrain with python -m src.neural to replace the legacy checkpoint. Local extraction distinguishes absent and conflicting durations, supports months, avoids a few common negation patterns and uses the first recognized role mention. Remote duration must match a stated numeric duration. Exact extraction still fails on some role variants, jargon, complex negation and overlapping employment dates. Provider failures return HTTP 502 and request validation avoids echoing documents.

The Streamlit UI exposes required coverage, score contributions, extracted experience and actionable gaps. It accepts pasted text or searchable PDFs under the app limits, and catches unreadable, encrypted and textless files. SQLite rebuilds check both relational and physical integrity. The Docker build context includes theme configuration. Docker execution and public deployment still require an available runtime and hosting account.


## Verification

- Full test suite with MiniLM enabled and Keras mask warnings treated as failures. 18 passed, with no mask warnings.
- Streamlit AppTest through FastAPI TestClient. Sample text and a generated searchable PDF each returned five cards. An invalid PDF showed a validation error and blocked submission.
- Full TensorFlow baseline retrained for three epochs on 8,000 pairs. Final training MSE 0.0547. The retrained model was saved, reloaded and used for the held-out benchmark.
- Median measured hybrid time was 11.10 ms in the final run, compared with 5.85 ms in the previous report. These runs were not under controlled identical load. Full-catalog scoring costs more work and trades a fixed shortlist for complete coverage of ranking signals.
- Docker runtime unavailable. Container execution and hosting are unverified. Live external LLM extraction remains unverified.
