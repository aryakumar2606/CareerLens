import os
from typing import Literal
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from src.extract import ProviderError, extract
from src.rank import catalog, rank

app = FastAPI(title="CareerLens")


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    # Report field errors without echoing resume or review contents.
    detail = [{key: error[key] for key in ("loc", "msg", "type")} for error in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": detail})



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
    except ProviderError as exc:
        raise HTTPException(502, str(exc)) from exc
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


class Vacancy(BaseModel):
    company: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1, max_length=6000)
    review: str = Field(default="", max_length=5000)


class Comparison(BaseModel):
    resume: str = Field(min_length=1, max_length=30000)
    preferences: str = Field(default="", max_length=500)
    openings: list[Vacancy] = Field(min_length=1, max_length=10)


@app.post("/compare")
def compare(data: Comparison):
    """Rank user-supplied employer vacancies without modifying the catalog."""
    from src.rank import terms
    candidate = parse("resume", Document(text=data.resume))
    if not candidate.skills:
        raise HTTPException(422, "Include recognizable skills in your resume.")
    known = {s.casefold() for s in candidate.skills}
    wants = terms(data.preferences)
    rows = []
    for opening in data.openings:
        job = parse("job", Document(text=opening.description))
        if not job.skills:
            raise HTTPException(422, "Include recognizable skills in each job description.")
        review = parse("review", Document(text=opening.review)) if opening.review.strip() else None
        pros = review.pros if review else []
        cons = review.cons if review else []
        overlap = wants & (terms(" ".join(pros)) - terms(" ".join(cons)))
        gaps = [s for s in job.skills if s.casefold() not in known]
        coverage = 1 - len(gaps) / len(job.skills)
        bonus = .05 * (1 - coverage) * len(overlap) / max(1, len(wants))
        rows.append(dict(company=opening.company, role=job.role, score=round(100*(coverage+bonus), 2),
                         gaps=gaps, skills=job.skills, pros=pros, cons=cons, preference_terms=sorted(overlap)))
    return sorted(rows, key=lambda row: -row["score"])[:5]
