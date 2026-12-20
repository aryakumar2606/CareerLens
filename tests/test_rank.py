import unittest
from unittest.mock import patch
import numpy as np
from src.rank import rank
from src.evaluate import evaluate


class RankingTests(unittest.TestCase):
    def test_explanation_math(self):
        job = dict(job_id="1", job_title="Tester", industry="Retail", seniority="Junior",
                   must_have_skills=["a", "b", "c", "d"], nice_to_have_skills=[])
        profile = dict(role="Tester", skills=["A", "B", "c"], years_experience=0)
        with patch("src.rank.catalog", return_value=[job]), patch("src.rank.index") as index:
            index.return_value.return_value = np.array([.5])
            result = rank(profile)[0]
            self.assertEqual(result["gaps"], ["d"])
            self.assertEqual(result["score"], 67)
            self.assertEqual(rank(profile, method="torch_only")[0]["score"], 50)

    def test_metrics(self):
        rows = [{"job":{"job_id":j}} for j in "ABCDE"]
        with patch("src.evaluate.rank", return_value=rows):
            stats = evaluate("skills", [{"resume_id":"x"}, {"resume_id":"y"}],
                             {"x":{"A", "B", "F"}, "y":{"G"}})
        self.assertEqual(stats["precision_at_5"], .2)
        self.assertEqual(stats["recall"], .5)
        self.assertAlmostEqual(stats["f1"], 4/14)
        self.assertEqual(stats["zero_hits"], 1)
