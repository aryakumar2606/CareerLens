"""One-process supervisor for the Docker demo."""
import subprocess
import sys
import time
import urllib.request

api = subprocess.Popen([sys.executable, "-m", "uvicorn", "backend.main:app"])
try:
    for _ in range(60):
        try:
            urllib.request.urlopen("http://127.0.0.1:8000/health", timeout=2).close()
            break
        except OSError:
            if api.poll() is not None:
                raise
            time.sleep(1)
    else:
        raise RuntimeError("API startup timed out")
    ui = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "frontend/app.py",
                           "--server.port=7860", "--server.address=0.0.0.0", "--server.headless=true"])
    try:
        while api.poll() is None and ui.poll() is None:
            time.sleep(1)
        sys.exit(1)
    finally:
        ui.terminate()
finally:
    api.terminate()
