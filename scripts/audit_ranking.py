"""Describe label coverage and ranking bias without treating unjudged pairs as negatives."""
from collections import Counter
from statistics import median
import random

from database import db
from src.rank import rank


def main():
    jobs = db.jobs()
    resumes = db.resumes()
    labels = db.relevant()
    if not labels:
        raise SystemExit("Full dataset required.")
    counts = Counter(job_id for matches in labels.values() for job_id in matches)
    print("Jobs by level:", Counter(j["seniority"] for j in jobs))
    print("Label counts per job:", Counter(counts.get(j["job_id"], 0) for j in jobs))
    print("Candidate counts with/without labels:", len(labels), len(resumes) - len(labels))
    print("Known positives among all pairs:", sum(counts.values()), "/", len(jobs)*len(resumes))
    print("Positive jobs per labelled candidate (min, median, max):",
          min(map(len, labels.values())), median(map(len, labels.values())), max(map(len, labels.values())))
    pool = [r for r in resumes if int(r["resume_id"][2:]) < 2000 and r["resume_id"] in labels]
    sample = random.Random(42).sample(pool, 100)
    summary = {}
    for method in ("skills", "tfidf", "hybrid"):
        totals = Counter()
        for candidate in sample:
            rows = rank(candidate, method=method)
            truth = labels[candidate["resume_id"]]
            totals["hits"] += sum(row["job"]["job_id"] in truth for row in rows)
            totals["zero_hits"] += not any(row["job"]["job_id"] in truth for row in rows)
            totals["same_role"] += sum(row["job"]["job_title"] == candidate["role"] for row in rows)
            totals["same_industry"] += sum(row["job"]["industry"] == candidate["industry"] for row in rows)
            totals["same_level"] += sum(row["job"]["seniority"] == candidate["seniority"] for row in rows)
        summary[method] = dict(totals)
    print("100 held-out profiles, 500 positions per method:", summary)


if __name__ == "__main__":
    main()
