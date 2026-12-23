"""Smoke-test the Cloud entrypoint with a real loopback FastAPI service."""
import sys
from pathlib import Path

from streamlit.testing.v1 import AppTest
from frontend import cloud_backend
from test_qa import pdf


try:
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "streamlit_app.py"),
                            default_timeout=60).run()
    assert not app.error and not app.exception
    assert app.file_uploader
    url = cloud_backend.ensure_backend()
    process = cloud_backend._process
    app.radio(key="resume_format").set_value("Paste text").run()
    app.text_area(key="resume_text").set_value("Data Analyst with 2 years of experience. Python, SQL.").run()
    app.button(key="extract_profile").click().run()
    assert not app.error and not app.exception
    app.button(key="FormSubmitter:profile_form-Find my matches").click().run()
    assert not app.error and not app.exception and len(app.metric) == 5
    assert cloud_backend.ensure_backend() == url and cloud_backend._process is process
    app.radio(key="resume_format").set_value("Upload PDF").run()
    app.file_uploader[0].upload("resume.pdf", pdf("Data Analyst. Python SQL."), "application/pdf").run()
    if sys.platform.startswith("linux"):
        app.button(key="extract_profile").click().run()
        assert not app.error and not app.exception
        assert app.text_input(key="profile_role").value == "Data Analyst"
        print("Linux guarded PDF upload and extraction passed.")
    else:
        assert any("required PDF worker limits" in item.value for item in app.error)
        print("Cloud PDF worker fails closed on Windows. Linux upload remains to verify on Cloud.")
    print("Cloud entrypoint started the API once and returned five recommendations.")
finally:
    cloud_backend._stop()
