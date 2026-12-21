import subprocess
import sys

import pytest

from frontend import resume_pdf


def test_timeout_releases_worker_and_never_passes_credentials(monkeypatch):
    monkeypatch.setenv("CAREERLENS_LLM_KEY", "fixture-secret")
    data = b"%PDF-1.4"
    original = subprocess.run

    def timeout(argv, **kwargs):
        assert kwargs["timeout"] == 5
        assert kwargs["input"] == data
        assert "CAREERLENS_LLM_KEY" not in kwargs["env"]
        raise subprocess.TimeoutExpired(argv, kwargs["timeout"])

    monkeypatch.setattr(subprocess, "run", timeout)
    with pytest.raises(ValueError, match="resource limit"):
        resume_pdf.read_resume_pdf(data)
    monkeypatch.setattr(subprocess, "run", original)
    assert resume_pdf._worker_slot.acquire(blocking=False)
    resume_pdf._worker_slot.release()


def test_busy_worker_is_rejected_without_spawning(monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail("A second worker was started")

    monkeypatch.setattr(subprocess, "run", unexpected)
    assert resume_pdf._worker_slot.acquire(blocking=False)
    try:
        with pytest.raises(ValueError, match="already being processed"):
            resume_pdf.read_resume_pdf(b"%PDF-1.4")
    finally:
        resume_pdf._worker_slot.release()


def test_required_kernel_limits_fail_closed_off_linux(monkeypatch):
    if sys.platform.startswith("linux"):
        pytest.skip("Linux can enforce the required limits")
    monkeypatch.setenv("CAREERLENS_REQUIRE_PDF_LIMITS", "1")
    with pytest.raises(ValueError, match="required PDF worker limits"):
        resume_pdf.read_resume_pdf(b"%PDF-1.4")


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="requires Linux kernel resource limits")
def test_linux_limit_probe():
    subprocess.run(
        [sys.executable, "-I", resume_pdf.__file__, "--check-limits"],
        check=True, timeout=resume_pdf.PDF_WALL_SECONDS,
    )

def test_wall_timeout_terminates_real_worker(monkeypatch, tmp_path):
    worker = tmp_path / "slow_worker.py"
    worker.write_text("import time\ntime.sleep(30)\n", encoding="utf-8")
    monkeypatch.setattr(resume_pdf, "__file__", str(worker))
    monkeypatch.setattr(resume_pdf, "PDF_WALL_SECONDS", 0.5)
    with pytest.raises(ValueError, match="resource limit"):
        resume_pdf.read_resume_pdf(b"%PDF-1.4")
    assert resume_pdf._worker_slot.acquire(blocking=False)
    resume_pdf._worker_slot.release()
