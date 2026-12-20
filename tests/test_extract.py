import io
import json
import os
import unittest
from unittest.mock import patch

from src.extract import extract


@patch.dict(os.environ, {"CAREERLENS_LLM_URL": ""})
class ExtractionTests(unittest.TestCase):
    @patch("src.extract.vocabulary", return_value=(["Engineer"], ["Java", "C++", "Python"]))
    def test_local(self, vocab):
        profile = extract("resume", "Engineer, 2.5 years, JavaScript and C++")
        self.assertEqual((profile.role, profile.skills, profile.years), ("Engineer", ["C++"], 2.5))
        self.assertEqual(extract("job", "python, Python").skills, ["Python"])
        review = extract("review", "Great peers but long hours.")
        self.assertEqual(review.pros, ["Great peers"])
        self.assertEqual(review.cons, ["long hours"])
        self.assertEqual(extract("review", "Pros: Meals\nCons: Travel").cons, ["Travel"])
        with self.assertRaises(ValueError):
            extract("resume", " ")

    @patch("src.extract.urlopen")
    def test_structured(self, call):
        os.environ.update(CAREERLENS_LLM_URL="https://example.invalid/chat/completions",
                          CAREERLENS_LLM_MODEL="test")
        def respond(data):
            body = {"choices": [{"message": {"content": json.dumps(data)}}]}
            call.return_value = io.BytesIO(json.dumps(body).encode())

        job = {"role": "Developer", "skills": ["Python"]}
        for kind, data in [("job", job), ("resume", dict(job, years=2.0)),
                           ("review", {"pros": ["Great peers"], "cons": []})]:
            respond(data)
            result = extract(kind, "Developer Python 2 years. Great peers")
            self.assertEqual(result.model_dump(), data)
            request = json.loads(call.call_args.args[0].data)
            self.assertTrue(request["response_format"]["json_schema"]["strict"])

        for invalid in [dict(job, years=-1), dict(job, years=2, extra=True),
                        dict(job, years=2, skills=["Java"])]:
            respond(invalid)
            with self.assertRaises(ValueError):
                extract("resume", "Developer Python")
