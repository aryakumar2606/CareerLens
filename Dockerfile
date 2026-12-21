FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m -u 1000 career
COPY --chown=career . .
USER career
RUN python -m database.db
ENV CAREERLENS_TEXT_ONLY=1 CAREERLENS_REQUIRE_PDF_LIMITS=1
RUN python -I frontend/resume_pdf.py --check-limits
EXPOSE 7860
HEALTHCHECK CMD python -c "import urllib.request as u; [u.urlopen(url, timeout=4) for url in ['http://127.0.0.1:8000/health','http://127.0.0.1:7860/_stcore/health']]"
CMD ["python", "launch.py"]
