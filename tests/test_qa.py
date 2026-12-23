import csv
from io import BytesIO, StringIO

import pytest
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from frontend.resume_pdf import read_resume_pdf
from scripts.human_eval import summarize
from src.extract import extract


def pdf(text="", password=None):
    writer = PdfWriter()
    page = writer.add_blank_page(612, 792)
    if text:
        font = DictionaryObject({
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        })
        page[NameObject("/Resources")] = DictionaryObject({
            NameObject("/Font"): DictionaryObject({NameObject("/F1"): font}),
        })
        stream = DecodedStreamObject()
        stream.set_data(f"BT /F1 12 Tf 50 750 Td ({text}) Tj ET".encode("ascii"))
        page[NameObject("/Contents")] = stream
    if password:
        writer.encrypt(password)
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


def test_pdf():
    assert read_resume_pdf(pdf("Python SQL")) == "Python SQL"
    for data, error in [(b"plain", "not a PDF"), (b"%PDF-1.7\n", "could not be read"),
                        (pdf(), "no searchable text"), (pdf(password="secret"), "password"),
                        (b"x" * (5 * 1024 * 1024 + 1), "5 MB")]:
        with pytest.raises(ValueError, match=error):
            read_resume_pdf(data)


def test_extraction_edge_cases(monkeypatch):
    monkeypatch.delenv("CAREERLENS_LLM_URL", raising=False)
    result = extract("resume", "Backend Engineer with 6 months of experience. No Python. Used JavaScript.")
    assert result.years == .5 and "Java" not in result.skills and "Python" not in result.skills
    assert extract("resume", "Python. Degree lasted 4 years.").years is None
    assert extract("resume", "Python with 2 years of experience and 5 years of experience.").years is None


def test_human_judgments():
    runs = {"1": {method: ["A", "B"] for method in ("skills", "tfidf", "hybrid")}}
    rows = csv.DictReader(StringIO("candidate_id,job_id,relevance\n1,A,2\n1,B,\n"))
    result = summarize(runs, rows)["hybrid"]
    assert result["judged_precision"] == 1
    assert result["precision_at_5"] is None


def test_extracts_resume_title_and_nonoverlapping_work_months(monkeypatch):
    monkeypatch.delenv("CAREERLENS_LLM_URL", raising=False)
    profile = extract("resume", """Candidate Name
Junior Machine Learning Engineer
Work Experience
ML Intern | Jan 2023 – Dec 2023
Research Assistant | Oct 2023 – Mar 2024
Education
BSc | Jan 2019 – Dec 2022
Skills: Python, TensorFlow
""")
    assert profile.role == "Junior Machine Learning Engineer"
    assert profile.years == 1.25


def test_ignores_education_dates_and_prefers_declared_duration(monkeypatch):
    monkeypatch.delenv("CAREERLENS_LLM_URL", raising=False)
    assert extract("resume", "Python\nEducation\nJan 2019 – Dec 2022").years is None
    text = "Machine Learning Engineer with 18 months of experience. Python\nWork Experience\nJan 2023 – Dec 2023"
    assert extract("resume", text).years == 1.5

    assert extract("resume", "Python. 1 year and 6 months of experience.").years == 1.5
