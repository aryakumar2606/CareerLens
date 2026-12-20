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
    app.button[0].click().run()
    app.button[1].click().run()
    assert not app.exception and not app.error, (app.exception, app.error)
    assert len(app.subheader) == 5
    print("Sample text produced five results")

    app = AppTest.from_file("../frontend/app.py", default_timeout=30).run()
    app.radio[0].set_value("Upload PDF").run()
    app.file_uploader[0].upload("bad.pdf", b"broken", "application/pdf").run()
    assert "not a PDF" in app.error[0].value and app.button[1].disabled
    app = AppTest.from_file("../frontend/app.py", default_timeout=30).run()
    app.radio[0].set_value("Upload PDF").run()
    app.file_uploader[0].upload("resume.pdf", pdf("Backend Engineer with 2 years of experience. Python Java Docker"), "application/pdf").run()
    app.button[1].click().run()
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
    app.button[0].click().run()
    app.button[1].click().run()
    assert not app.exception and len(app.subheader) == 5
    print("Legacy results were cleared and a new search recovered")


with patch("requests.get", get), patch("requests.post", post):
    app = AppTest.from_file("../frontend/app.py", default_timeout=30).run()
    app.radio[0].set_value("Upload PDF").run()
    app.button[0].click().run()
    assert app.radio[0].value == "Paste text"
    assert "Backend Engineer" in app.text_area[0].value
    assert not app.selectbox
    app.button[2].click().run()
    assert "Add a company name and paste its job description" in app.error[0].value
    app.button[1].click().run()
    assert not app.exception and not app.error and len(app.subheader) == 5
    print("Sample switches from PDF to text; comparison validation is independent")
