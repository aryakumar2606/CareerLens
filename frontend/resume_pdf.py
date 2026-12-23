"""Parse resume PDFs in a bounded subprocess, with kernel limits on Linux."""
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
from threading import BoundedSemaphore

MAX_PDF_BYTES = 5 * 1024 * 1024
MAX_PAGES = 12
MAX_RESUME_CHARS = 30_000
PDF_CPU_SECONDS = 2
PDF_MEMORY_BYTES = 128 * 1024 * 1024
PDF_WALL_SECONDS = 5
LIMIT_ERROR = "PDF parsing exceeded a resource limit. Try a simpler PDF or paste the resume text."
READ_ERROR = "This PDF could not be read. Export a new copy or paste the text."
_worker_slot = BoundedSemaphore(1)


class InvalidPDF(ValueError):
    """A validation message safe to return to the user."""


def _validate_input(data):
    if len(data) > MAX_PDF_BYTES:
        raise InvalidPDF("Choose a PDF under 5 MB.")
    if not data.startswith(b"%PDF-"):
        raise InvalidPDF("This file is not a PDF.")


def _apply_linux_limits():
    import resource

    for resource_id, cap in (
        (resource.RLIMIT_CPU, PDF_CPU_SECONDS),
        (resource.RLIMIT_AS, PDF_MEMORY_BYTES),
    ):
        _, inherited_hard = resource.getrlimit(resource_id)
        if inherited_hard != resource.RLIM_INFINITY:
            cap = min(cap, inherited_hard)
        resource.setrlimit(resource_id, (cap, cap))
        if resource.getrlimit(resource_id) != (cap, cap):
            raise RuntimeError("Worker limits could not be verified.")


def _extract(data):
    # Load the parser only after the worker establishes its resource limits.
    from pypdf import PdfReader
    from pypdf.errors import PyPdfError

    _validate_input(data)
    try:
        reader = PdfReader(BytesIO(data))
        if reader.is_encrypted:
            raise InvalidPDF("Remove the PDF password before uploading.")
        if len(reader.pages) > MAX_PAGES:
            raise InvalidPDF("Choose a resume with 12 pages or fewer.")
        pages = []
        characters = 0
        for page in reader.pages:
            part = (page.extract_text() or "").strip()
            if not part:
                continue
            characters += len(part) + bool(pages)
            if characters > MAX_RESUME_CHARS:
                raise InvalidPDF("Shorten the resume to 30,000 characters or fewer.")
            pages.append(part)
    except (PyPdfError, TypeError, KeyError, IndexError, RecursionError, OverflowError) as exc:
        raise InvalidPDF(READ_ERROR) from exc
    if not pages:
        raise InvalidPDF("This PDF has no searchable text. Paste the text or run OCR first.")
    return "\n".join(pages)


def _worker():
    linux = sys.platform.startswith("linux")
    require_limits = os.environ.get("CAREERLENS_REQUIRE_PDF_LIMITS") == "1"
    check_only = sys.argv[1:] == ["--check-limits"]
    if linux:
        try:
            _apply_linux_limits()
        except (ImportError, OSError, RuntimeError, ValueError):
            return 2
    elif require_limits or check_only:
        return 2

    if check_only:
        print("Linux PDF worker CPU and address-space limits verified.")
        return 0
    try:
        result = {"text": _extract(sys.stdin.buffer.read(MAX_PDF_BYTES + 1))}
    except MemoryError:
        result = {"error": LIMIT_ERROR}
    except InvalidPDF as exc:
        result = {"error": str(exc)}
    except Exception:
        result = {"error": READ_ERROR}
    sys.stdout.buffer.write(json.dumps(result).encode("ascii"))
    return 0


def read_resume_pdf(data):
    """Read one small resume at a time, killing the worker if its deadline expires."""
    _validate_input(data)
    if not _worker_slot.acquire(blocking=False):
        raise ValueError("A PDF is already being processed. Try again shortly or paste the text.")
    try:
        # Omit application credentials and provider settings from the worker environment.
        env = {key: value for key, value in os.environ.items()
               if key.upper() in {"PATH", "SYSTEMROOT", "WINDIR", "CAREERLENS_REQUIRE_PDF_LIMITS"}}
        try:
            worker = subprocess.run(
                [sys.executable, "-I", str(Path(__file__).resolve())],
                input=data, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                timeout=PDF_WALL_SECONDS, env=env, check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise ValueError(LIMIT_ERROR) from exc
        except OSError as exc:
            raise ValueError("PDF processing is unavailable. Paste the resume text instead.") from exc

        if worker.returncode == 2:
            raise ValueError("The required PDF worker limits are unavailable. Paste the resume text instead.")
        if worker.returncode:
            raise ValueError(LIMIT_ERROR)
        try:
            result = json.loads(worker.stdout)
            if isinstance(result.get("error"), str):
                raise ValueError(result["error"])
            text = result["text"]
        except (json.JSONDecodeError, UnicodeError, AttributeError, KeyError) as exc:
            raise ValueError(READ_ERROR) from exc
        if not isinstance(text, str) or not text or len(text) > MAX_RESUME_CHARS:
            raise ValueError(READ_ERROR)
        return text
    finally:
        _worker_slot.release()


if __name__ == "__main__":
    sys.exit(_worker())
