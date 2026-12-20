"""Import the supplied synthetic dataset. Run python -m database.db to refresh."""
import csv
import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path

HERE = Path(__file__).resolve().parent
DB = HERE / "career.sqlite3"
DATA = HERE.parent / "data"
ARRAYS = {"skills", "must_have_skills", "nice_to_have_skills", "requirements",
          "responsibilities", "experience_bullets", "relevant_resume_ids"}


def items(value):
    """Parse NumPy's whitespace-separated array representation or JSON lists."""
    if not value:
        return []
    tokens = re.findall(r"""'([^']*)'|"([^"]*)" """.strip(), value)
    if not tokens and value != "[]":
        raise ValueError(f"Malformed array: {value[:60]}")
    return list(dict.fromkeys((a or b).strip() for a, b in tokens if (a or b).strip()))


def records(path, required):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        missing = set(required).difference(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{path} missing columns {missing}")
        for row in reader:
            clean = {k: (v or "").strip() for k, v in row.items()}
            for field in ARRAYS.intersection(clean):
                clean[field] = items(clean[field])
            if "years_experience" in clean:
                clean["years_experience"] = int(clean["years_experience"]) if clean["years_experience"] else None
            if all(clean[k] for k in required):
                yield clean


def build(data=DATA, target=DB):
    raw = data / "raw"
    full = all((raw / name).exists() for name in ("jobs.csv", "resumes.csv", "matches.csv"))
    sample = data / "processed"
    sources = [
        ("jobs", raw / "jobs.csv" if full else sample / "job_descriptions.csv",
         ["job_id", "job_title", "must_have_skills"]),
        ("resumes", raw / "resumes.csv" if full else sample / "student_profiles.csv",
         ["resume_id", "role", "skills"]),
    ]
    with closing(sqlite3.connect(target, timeout=30)) as con, con:
        con.execute("PRAGMA foreign_keys=ON")
        con.executescript("BEGIN IMMEDIATE;\n" + (HERE / "schema.sql").read_text())
        for table, path, fields in sources:
            con.executemany(f"INSERT OR IGNORE INTO {table} VALUES (?, ?)",
                            ((r[fields[0]], json.dumps(r)) for r in records(path, fields)))
            if not con.execute(f"SELECT 1 FROM {table} LIMIT 1").fetchone():
                raise ValueError(f"No valid records in {path}")
        if full:
            rows = records(raw / "matches.csv", ["job_id", "relevant_resume_ids"])
            con.executemany("INSERT OR IGNORE INTO matches VALUES (?, ?)",
                            ((rid, r["job_id"]) for r in rows for rid in r["relevant_resume_ids"]))
        if con.execute("PRAGMA foreign_key_check").fetchone():
            raise ValueError("SQLite foreign-key check failed")
        if con.execute("PRAGMA integrity_check").fetchone() != ("ok",):
            raise ValueError("SQLite integrity check failed")


def _read(query):
    with closing(sqlite3.connect(DB, timeout=30)) as con:
        if not con.execute("SELECT 1 FROM sqlite_master WHERE name='matches'").fetchone():
            build()
        return con.execute(query).fetchall()


def jobs():
    return [json.loads(r[0]) for r in _read("SELECT payload FROM jobs ORDER BY job_id")]


def resumes():
    return [json.loads(r[0]) for r in _read("SELECT payload FROM resumes ORDER BY resume_id")]


def relevant():
    result = {}
    for rid, jid in _read("SELECT resume_id, job_id FROM matches"):
        result.setdefault(rid, set()).add(jid)
    return result


if __name__ == "__main__":
    build()
    print(len(jobs()), "jobs,", len(resumes()), "resumes,", sum(map(len, relevant().values())), "pairs")
