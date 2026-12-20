"""Summarize completed runs, leaving absent approaches out of the table."""
import json
from pathlib import Path

docs = Path(__file__).resolve().parents[1] / "docs"
lines = [
    "# Candidate-to-job evaluation",
    "",
    "100 held-out synthetic candidates, 2,500 jobs and 500 returned positions. "
    "The benchmark counts unlisted results as misses. Many are unjudged. "
    "Precision equals Precision@5 because every candidate gets five results.",
    "",
    "| Method | Hits | Precision@5 | Recall | F1 | Warm median ms | Profiles with zero hits |",
    "|---|---:|---:|---:|---:|---:|---:|",
]
for name in ("skills", "tfidf", "hybrid", "torch_only", "torch", "tensorflow_only", "tensorflow"):
    path = docs / f"{name}.json"
    if not path.exists():
        continue
    metrics = json.loads(path.read_text())
    lines.append(f"| [{name}]({path.name}) | {metrics['hits']} | {metrics['precision_at_5']:.2%} "
                 f"| {metrics['recall']:.2%} | {metrics['f1']:.2%} | {metrics['median_warm_ms']:.2f} "
                 f"| {metrics['zero_hits']} |")
lines.extend([
    "",
    "Methods ending in _only use cosine alone. Torch and TensorFlow without that suffix include "
    "skill and level re-ranking. Hybrid uses TF-IDF with the same re-ranking. Timings depend on "
    "system load. Read the linked JSON for first-query timings and examples.",
    "",
    "See the [walkthrough](walkthrough.md) for the split, formulas and a missed match. "
    "Run python scripts/report.py after regenerating the JSON files.",
])
(docs / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
