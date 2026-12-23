"""Start the bundled FastAPI service once per Community Cloud process."""
import atexit
import os
from pathlib import Path
import socket
import subprocess
import sys
from threading import Lock
import time

import requests

ROOT = Path(__file__).resolve().parents[1]
_lock = Lock()
_process = None
_url = None


def _stop():
    global _process, _url
    if _process is not None and _process.poll() is None:
        _process.terminate()
        try:
            _process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            _process.kill()
            _process.wait()
    _process = None
    _url = None


atexit.register(_stop)


def ensure_backend():
    global _process, _url
    with _lock:
        if _process is not None and _process.poll() is None and _url:
            return _url

        # Community Cloud starts Streamlit itself. Choose a private local API port.
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]

        if sys.platform.startswith("linux"):
            subprocess.run(
                [sys.executable, "-I", str(ROOT / "frontend/resume_pdf.py"), "--check-limits"],
                cwd=ROOT, check=True, timeout=5,
            )

        env = {key: value for key, value in os.environ.items()
               if not key.startswith("CAREERLENS_LLM_")}
        env["OMP_NUM_THREADS"] = "1"
        env["OPENBLAS_NUM_THREADS"] = "1"
        env["MKL_NUM_THREADS"] = "1"
        process = subprocess.Popen([
            sys.executable, "-m", "uvicorn", "backend.main:app",
            "--host", "127.0.0.1", "--port", str(port),
        ], cwd=ROOT, env=env)
        _process = process
        url = f"http://127.0.0.1:{port}"
        try:
            deadline = time.monotonic() + 45
            with requests.Session() as session:
                session.trust_env = False
                while time.monotonic() < deadline:
                    if process.poll() is not None:
                        raise RuntimeError("Backend exited during startup.")
                    try:
                        response = session.get(url + "/health", timeout=2)
                        if response.ok and response.json().get("jobs", 0) > 0:
                            _url = url
                            return url
                    except (requests.RequestException, ValueError):
                        pass
                    time.sleep(0.25)
            raise RuntimeError("Backend did not become ready.")
        except BaseException:
            _stop()
            raise
