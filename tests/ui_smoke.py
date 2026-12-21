"""Exercise the Streamlit pages and the real FastAPI routes via TestClient."""
from contextlib import nullcontext
import os
from unittest.mock import patch

from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

from backend.main import app as api
from test_qa import pdf

client = TestClient(api)


def get(url, **kwargs):
    return client.get("/health")


def post(url, json, **kwargs):
    from urllib.parse import urlsplit
    return client.post(urlsplit(url).path, json=json)


def new_app():
    return AppTest.from_file("../frontend/app.py", default_timeout=30).run()


def assert_clean(app):
    assert not app.exception and not app.error, (app.exception, app.error)


transport = (nullcontext() if os.getenv("CAREERLENS_SMOKE_LIVE") == "1"
             else patch.multiple("requests", get=get, post=post))
with transport:
    app = new_app()
    assert app.button(key="extract_profile").disabled
    app.file_uploader[0].upload("bad.pdf", b"broken", "application/pdf").run()
    assert "not a PDF" in app.error[0].value and app.button(key="extract_profile").disabled

    app = new_app()
    app.file_uploader[0].upload(
        "resume.pdf", pdf("Backend Engineer with 2 years of experience. Python Java Docker"), "application/pdf",
    ).run()
    app.button(key="extract_profile").click().run()
    assert_clean(app)
    assert app.text_input(key="profile_role").value == "Backend Engineer"
    assert app.number_input(key="profile_years").value == 2

    app.text_input(key="profile_role").set_value("Data Analyst")
    app.number_input(key="profile_years").set_value(4.5)
    app.text_area(key="profile_skills").set_value("Python, SQL")
    app.button(key="FormSubmitter:profile_form-Find my matches").click().run()
    assert_clean(app)
    assert len(app.metric) == 5
    assert app.session_state["reviewed_profile"] == {"role": "Data Analyst", "years": 4.5, "skills": ["Python", "SQL"]}
    assert all(row["experience_alignment"]["years"] == 4.5 for row in app.session_state["recommendations"])
    print("PDF extracted and the edited profile produced five matching cards")

    app.radio(key="navigation").set_value("Compare employers").run()
    app.button(key="FormSubmitter:compare-Compare postings").click().run()
    assert "Add a company" in app.error[0].value
    app.text_input(key="company_0").set_value("Amazon")
    app.text_area(key="description_0").set_value(
        "Junior Machine Learning Engineer. Requires Python, Scikit-learn, TensorFlow, NLP, Pandas "
        "and machine learning fundamentals."
    )
    app.text_area(key="review_0").set_value("good salry, but bad")
    app.button(key="FormSubmitter:compare-Compare postings").click().run()
    assert_clean(app)
    assert any("Junior Machine Learning Engineer" in item.value for item in app.caption)
    assert any("Scikit-learn" in item.value for item in app.markdown)
    assert not app.json
    assert any(
        "The reviewer describes the salary as good." in item.value
        and "without saying what went wrong" in item.value
        for item in app.markdown
    )
    print("Employer comparison uses the reviewed skills and explains supplied review evidence")

    app.radio(key="navigation").set_value("Model evaluation").run()
    assert_clean(app)
    assert app.metric[0].value == "4.00%"
    assert sum(len(app.get(kind)) for kind in ("arrow_vega_lite_chart", "vega_lite_chart")) == 2
    app.radio(key="navigation").set_value("Resume workspace").run()
    assert_clean(app)
    assert app.text_input(key="profile_role").value == "Data Analyst" and len(app.metric) == 5
    print("Evaluation displays both measured charts and retains the profile across pages")

    app = new_app()
    app.radio(key="resume_format").set_value("Paste text").run()
    app.text_area(key="resume_text").set_value("Backend Engineer. Python Java Docker.").run()
    app.button(key="extract_profile").click().run()
    assert_clean(app)
    assert app.number_input(key="profile_years").value is None
    app.button(key="FormSubmitter:profile_form-Find my matches").click().run()
    assert_clean(app)
    assert len(app.metric) == 5
    print("Pasted resume produced five matches with unknown experience left blank")

    with patch.dict(os.environ, {"CAREERLENS_TEXT_ONLY": "1"}):
        app = new_app()
        assert_clean(app)
        assert not app.file_uploader
        assert any("PDF uploads are off" in item.value for item in app.caption)
        assert app.button(key="extract_profile").disabled
        app.text_area(key="resume_text").set_value("Data Analyst with 2 years. Python, SQL.").run()
        app.button(key="extract_profile").click().run()
        assert_clean(app)
        assert app.text_input(key="profile_role").value == "Data Analyst"
        app.button(key="FormSubmitter:profile_form-Find my matches").click().run()
        assert_clean(app)
        assert len(app.metric) == 5 and not app.file_uploader
        print("Text-only Render mode hid the uploader and produced five matches")
