# Turning text into evidence

In src/extract.py, extract(kind, text) returns a Pydantic Resume, Job or Review.
Try the local path from the repository root.

    python -c "from src.extract import extract; print(extract('resume', 'Backend Engineer with 2 years Python Java'))"
    python -m unittest discover -s tests -p test_extract.py

The example returns Backend Engineer, Java and Python, and 2.0 years. vocabulary()
caches the titles and skill lists read by database.db.jobs() plus common technical
terms. Restart after changing the catalog. mentions() escapes punctuation so C++
works and checks word boundaries so Java does not match JavaScript. The longest
known title wins. The first year count wins, and missing years map to zero.
Multiple roles, negated skills, ages and unrelated durations can mislead these
rules. Unknown roles return an empty string. Job skills combine required and
optional mentions.

local_review() splits clauses, honors Pros and Cons headings and otherwise
looks for positive or negative cues. Mixed or explicitly negated unlabelled
clauses can be omitted. Returned phrases are opinion evidence from that input.
They cannot establish company-wide conditions. Sarcasm and section changes
without new headings are especially difficult.

## Optional model

Set these process environment variables on the server to opt in.

- CAREERLENS_LLM_URL is the full trusted Chat Completions endpoint ending in /chat/completions.
- CAREERLENS_LLM_MODEL selects a model supporting strict JSON Schema responses.
- CAREERLENS_LLM_KEY supplies an optional bearer token.

Leave the URL unset for offline processing. Only enable a remote endpoint with
permission to send the full submitted text to that provider. Use HTTPS for
remote calls and keep credentials outside source control. No dotenv file is
loaded by this module.

remote() sends the Pydantic schema and untrusted input in separate fields,
uses a 30-second socket timeout, parses the returned JSON and checks each
quoted phrase against the source. The caller gets ValueError for common
provider and validation failures. Tests mock the HTTP boundary. A real model
may still assign the wrong polarity or infer incorrect years. Inspect outputs
before relying on them.

## Interview questions

**Why keep two extraction paths?** Vocabulary matching is fast, repeatable and
private. A language model can interpret unusual phrasing and unfamiliar skills
at the cost of network latency, privacy considerations and variable quality.

**Why validate after requesting strict JSON?** A schema enforces shape. A
plausible skill can still be absent from the source. Checking explicit spans
reduces that risk while rejecting some valid paraphrases.

**How would you test extraction quality?** Annotate held-out texts with roles,
skill sets, experience and review spans. Compare per-field precision and recall,
absolute year errors and polarity confusion separately from ranking quality.
