"""Run Streamlit and its private API in one container."""
import signal
import subprocess
import sys
import time
import urllib.request


def stop(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def exit_on_sigterm(signum, frame):
    raise SystemExit(0)


def main():
    signal.signal(signal.SIGTERM, exit_on_sigterm)
    api = subprocess.Popen([
        sys.executable, "-m", "uvicorn", "backend.main:app",
        "--host", "127.0.0.1", "--port", "8000",
    ])
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen("http://127.0.0.1:8000/health", timeout=2).close()
                break
            except OSError:
                if api.poll() is not None:
                    raise RuntimeError("API exited before reporting ready.")
                time.sleep(1)
        else:
            raise RuntimeError("API startup timed out.")
        ui = subprocess.Popen([
            sys.executable, "-m", "streamlit", "run", "frontend/app.py",
            "--server.port=7860", "--server.address=0.0.0.0", "--server.headless=true",
        ])
        try:
            while api.poll() is None and ui.poll() is None:
                time.sleep(1)
            return 1
        finally:
            stop(ui)
    finally:
        stop(api)


if __name__ == "__main__":
    sys.exit(main())
