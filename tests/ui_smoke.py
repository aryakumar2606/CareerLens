"""Exercise Streamlit and the real FastAPI routes via in-process HTTP."""
from unittest.mock import patch
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest
from backend.main import app as api

from test_qa import pdf

client = TestClient(api)


def get(url, **kwargs):
    return client.get("/health")


def post(url, json, **kwargs):
    return client.post("/" + url.rsplit("/", 1)[1], json=json)


with patch("requests.get", get), patch("requests.post", post):
    app = AppTest.from_file("../frontend/app.py", default_timeout=30).run()
    app.text_area(key="resume_text").set_value("Backend Engineer. Python Java Docker.").run()
    app.button[0].click().run()
    assert not app.exception and not app.error, (app.exception, app.error)
    assert len(app.subheader) == 5
    print("Pasted resume produced five results")

    app = AppTest.from_file("../frontend/app.py", default_timeout=30).run()
    app.radio[0].set_value("Upload PDF").run()
    app.file_uploader[0].upload("bad.pdf", b"broken", "application/pdf").run()
    assert "not a PDF" in app.error[0].value and app.button[0].disabled
    app = AppTest.from_file("../frontend/app.py", default_timeout=30).run()
    app.radio[0].set_value("Upload PDF").run()
    app.file_uploader[0].upload("resume.pdf", pdf("Backend Engineer with 2 years of experience. Python Java Docker"), "application/pdf").run()
    app.button[0].click().run()
    assert not app.exception and not app.error, (app.exception, app.error)
    assert len(app.subheader) == 5
    print("Valid PDF produced five results; invalid PDF was rejected")


with patch("requests.get", get), patch("requests.post", post):
    app = AppTest.from_file("../frontend/app.py", default_timeout=30).run()
    legacy = client.post("/recommend", json={"resume": "Data Analyst with Python and SQL"}).json()
    for row in legacy["results"]:
        for key in ("experience_alignment", "role_alignment", "score_points"):
            row.pop(key)
    app.session_state["recommendations"] = legacy
    app.run()
    assert not app.exception
    assert "older format" in app.warning[0].value
    app.text_area(key="resume_text").set_value("Backend Engineer. Python Java Docker.").run()
    app.button[0].click().run()
    assert not app.exception and len(app.subheader) == 5
    print("Legacy results were cleared and a new search recovered")

    assert all(button.label != "Load sample resume" for button in app.button)
    app.text_input(key="company_0").set_value("Amazon")
    app.text_area(key="description_0").set_value(
        "Junior Machine Learning Engineer. Requires Python, Scikit-learn, TensorFlow, NLP, "
        "Pandas and machine learning fundamentals."
    )
    app.text_area(key="review_0").set_value("good salry, but bad")
    app.button[1].click().run()
    assert not app.exception and not app.error
    assert any("Junior Machine Learning Engineer" in item.value for item in app.caption)
    assert any("Scikit-learn" in item.value for item in app.markdown)
    assert not app.json
    assert any(
        "The reviewer describes the salary as good." in item.value
        and "without saying what went wrong" in item.value
        for item in app.markdown
    )
    print("Amazon card displayed the supplied role and skill gaps without raw JSON")
