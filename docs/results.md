# Candidate-to-job evaluation

100 held-out synthetic candidates, 2,500 jobs and 500 returned positions. The benchmark counts unlisted results as misses. Many are unjudged. Precision equals Precision@5 because every candidate gets five results.

| Method | Hits | Precision@5 | Recall | F1 | Warm median ms | Profiles with zero hits |
|---|---:|---:|---:|---:|---:|---:|
| [skills](skills.json) | 17 | 3.40% | 2.27% | 2.72% | 5.00 | 84 |
| [tfidf](tfidf.json) | 13 | 2.60% | 1.74% | 2.08% | 6.60 | 89 |
| [hybrid](hybrid.json) | 20 | 4.00% | 2.67% | 3.21% | 5.85 | 82 |
| [torch_only](torch_only.json) | 18 | 3.60% | 2.41% | 2.88% | 38.88 | 83 |
| [torch](torch.json) | 15 | 3.00% | 2.01% | 2.40% | 25.29 | 85 |
| [tensorflow_only](tensorflow_only.json) | 13 | 2.60% | 1.74% | 2.08% | 206.20 | 87 |
| [tensorflow](tensorflow.json) | 21 | 4.20% | 2.81% | 3.37% | 228.09 | 81 |

Methods ending in _only use cosine alone. Torch and TensorFlow without that suffix include skill and level re-ranking. Hybrid uses TF-IDF with the same re-ranking. Timings depend on system load. Read the linked JSON for first-query timings and examples.

See the [walkthrough](walkthrough.md) for the split, formulas and a missed match. Run python scripts/report.py after regenerating the JSON files.
