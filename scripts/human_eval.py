"""Export a blinded candidate/job pool and summarize manually entered labels."""
import argparse
import csv
import json
import random
from pathlib import Path

from src.rank import rank

METHODS = ("skills", "tfidf", "hybrid")


def export(profiles, folder):
    folder.mkdir(parents=True, exist_ok=False)
    rows, runs = [], {}
    for candidate_id, profile in enumerate(profiles, 1):
        runs[str(candidate_id)] = {}
        pool = {}
        for method in METHODS:
            predictions = rank(profile, method=method)
            runs[str(candidate_id)][method] = [row["job"]["job_id"] for row in predictions]
            for row in predictions:
                job = row["job"]
                pool[job["job_id"]] = dict(
                    candidate_id=candidate_id, job_id=job["job_id"],
                    candidate_role=profile["role"], years=profile.get("years_experience"),
                    candidate_skills=", ".join(profile["skills"]), title=job["job_title"],
                    industry=job["industry"], level=job["seniority"],
                    required=", ".join(job["must_have_skills"]),
                    optional=", ".join(job["nice_to_have_skills"]), relevance="", notes="",
                )
        rows.extend(pool.values())
    random.Random(42).shuffle(rows)
    with (folder / "judgments.csv").open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (folder / "runs.json").write_text(json.dumps(runs, indent=2), encoding="utf-8")


def summarize(runs, rows):
    labels = {}
    for row in rows:
        key = (row["candidate_id"], row["job_id"])
        if key in labels or row["relevance"] not in ("", "0", "1", "2"):
            raise ValueError("Use unique candidate/job pairs and labels 0, 1, 2 or blank.")
        labels[key] = row["relevance"]
    report = {}
    for method in METHODS:
        grades = [labels.get((candidate, job), "") for candidate, methods in runs.items()
                  for job in methods[method]]
        judged = sum(bool(grade) for grade in grades)
        relevant = grades.count("2")
        report[method] = dict(
            retrieved=len(grades), judged=judged, relevant=relevant,
            judged_precision=relevant / judged if judged else None,
            precision_at_5=relevant / len(grades) if grades and judged == len(grades) else None,
        )
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--profiles", type=Path, help="Export from a JSON array of de-identified profiles")
    args = parser.parse_args()
    if args.profiles:
        profiles = json.loads(args.profiles.read_text(encoding="utf-8-sig"))
        if not profiles:
            parser.error("Provide at least one profile.")
        export(profiles, args.folder)
    else:
        runs = json.loads((args.folder / "runs.json").read_text(encoding="utf-8"))
        with (args.folder / "judgments.csv").open(newline="", encoding="utf-8-sig") as file:
            print(json.dumps(summarize(runs, csv.DictReader(file)), indent=2))


if __name__ == "__main__":
    main()
