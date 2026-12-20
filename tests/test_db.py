import sqlite3
import tempfile
import unittest
from pathlib import Path
from database import db


class DatasetTests(unittest.TestCase):
    def test_arrays(self):
        self.assertEqual(db.items("['Git'\n 'Unit Testing' 'Git']"), ["Git", "Unit Testing"])
        self.assertEqual(db.items(""), [])
        self.assertEqual(db.items('["Python", "SQL"]'), ["Python", "SQL"])

    def test_sample_and_refresh(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "test.db"
            root = Path(tmp)
            sample = root / "processed"
            sample.mkdir()
            for source in (db.DATA / "processed").glob("*.csv"):
                (sample / source.name).write_bytes(source.read_bytes())
            db.build(root, target)
            (sample / "student_profiles.csv").write_text("wrong\n")
            with self.assertRaises(ValueError):
                db.build(root, target)
            with db.closing(sqlite3.connect(target)) as con:
                self.assertEqual(con.execute("SELECT count(*) FROM jobs").fetchone(), (50,))
                self.assertEqual(con.execute("SELECT count(*) FROM resumes").fetchone(), (15,))
                self.assertFalse(con.execute("SELECT 1 FROM matches").fetchall())

    def test_references(self):
        ids = {job["job_id"] for job in db.jobs()}
        labels = db.relevant()
        self.assertTrue(labels.keys() <= {r["resume_id"] for r in db.resumes()})
        self.assertTrue(all(jobs <= ids for jobs in labels.values()))
