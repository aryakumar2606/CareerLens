"""Evaluate structured candidate-to-job retrieval against inverted labels."""
import json
import sys
import random
from pathlib import Path
from time import perf_counter
from statistics import median
from database import db
from src.rank import rank


def evaluate(method, sample, labels):
    hits = total = 0
    times, errors = [], []
    for r in sample:
        truth = labels[r["resume_id"]]
        start = perf_counter()
        result = rank(r, method=method)
        times.append((perf_counter()-start)*1000)
        ids = [x["job"]["job_id"] for x in result]
        n = len(truth.intersection(ids))
        hits += n
        total += len(truth)
        if not n:
            errors.append(dict(resume=r["resume_id"], predicted=ids, labelled=sorted(truth)))
    precision = hits / (5 * len(sample))
    recall = hits / total
    return dict(hits=hits, labelled=total, precision_at_5=precision, precision=precision,
                recall=recall, f1=2*hits/(total+5*len(sample)), first_ms=times[0],
                median_warm_ms=median(times[1:]), zero_hits=len(errors), examples=errors[:3])


if __name__ == "__main__":
    labels = db.relevant()
    pool = [r for r in db.resumes() if int(r["resume_id"][2:]) < 2000 and r["resume_id"] in labels]
    if len(pool) < 100:
        sys.exit("Rebuild database from full raw files first")
    sample = random.Random(42).sample(pool, 100)
    methods = sys.argv[1:] or ["skills", "tfidf", "hybrid"]
    for method in methods:
        if method not in {"skills", "tfidf", "hybrid", "torch", "tensorflow", "torch_only", "tensorflow_only"}:
            sys.exit("Unknown evaluation method")
        report = evaluate(method, sample, labels)
        print(method, {k:v for k,v in report.items() if k != "examples"}, flush=True)
        Path(f"docs/{method}.json").write_text(json.dumps(report, indent=2))
