import os
from typing import Literal
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from src.extract import extract
from src.rank import catalog, rank

app = FastAPI(title="CareerLens")


class Evidence(BaseModel):
    job_id: str
    company: str = Field(min_length=1, max_length=100)
    review: str = Field(min_length=1, max_length=5000)


class Search(BaseModel):
    resume: str = Field(min_length=1, max_length=30000)
    interests: str = Field(default="", max_length=500)
    preferences: str = Field(default="", max_length=500)
    evidence: list[Evidence] = Field(default_factory=list, max_length=10)
    method: Literal["hybrid", "skills", "tfidf", "torch", "tensorflow"] = "hybrid"


class Document(BaseModel):
    text: str = Field(min_length=1, max_length=30000)


@app.get("/health")
def health():
    return {"jobs": len(catalog()), "remote": bool(os.getenv("CAREERLENS_LLM_URL"))}


@app.post("/extract/{kind}")
def parse(kind: Literal["job", "review", "resume"], document: Document):
    try:
        return extract(kind, document.text)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@app.post("/recommend")
def recommend(data: Search):
    candidate = parse("resume", Document(text=data.resume))
    if not candidate.skills and not candidate.role:
        raise HTTPException(422, "Include a recognizable job title or skills.")
    companies = {}
    valid = {j["job_id"] for j in catalog()}
    for item in data.evidence:
        if item.job_id not in valid or item.job_id in companies:
            raise HTTPException(422, "Use one review per valid job ID.")
        review = parse("review", Document(text=item.review))
        companies[item.job_id] = {"name": item.company, **review.model_dump()}
    profile = dict(role=candidate.role, skills=candidate.skills, years_experience=candidate.years)
    try:
        results = rank(profile, data.interests, data.preferences, companies, data.method)
    except (ImportError, OSError, RuntimeError) as exc:
        raise HTTPException(503, "Model unavailable. Check dependencies and weights or select hybrid.") from exc
    return {"profile": candidate, "results": results}
