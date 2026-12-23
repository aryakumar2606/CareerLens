import os
import re
from typing import Literal
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from typing import Annotated
from src.extract import ProviderError, extract, skill_key
from src.rank import catalog, rank
from src.review import correct_review_spelling, explain_review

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


class ReviewedProfile(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    role: str = Field(default="", max_length=150)
    skills: list[Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]] = Field(
        default_factory=list, max_length=150
    )
    years: float | None = Field(default=None, ge=0, le=100)


def resolve_candidate(data):
    if data.profile is not None:
        return data.profile
    if data.resume is None:
        raise HTTPException(422, "Provide a resume or a reviewed profile.")
    return parse("resume", Document(text=data.resume))


class Search(BaseModel):
    resume: str | None = Field(default=None, min_length=1, max_length=30000)
    profile: ReviewedProfile | None = None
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
    candidate = resolve_candidate(data)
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
    resume: str | None = Field(default=None, min_length=1, max_length=30000)
    profile: ReviewedProfile | None = None
    preferences: str = Field(default="", max_length=500)
    openings: list[Vacancy] = Field(min_length=1, max_length=10)


def contains_phrase(text, phrase):
    words = re.findall(r"\w+", phrase.casefold())
    normalized = " ".join(re.findall(r"\w+", text.casefold()))
    return bool(words) and f" {' '.join(words)} " in f" {normalized} "


@app.post("/compare")
def compare(data: Comparison):
    """Rank user-supplied employer vacancies without modifying the catalog."""
    candidate = resolve_candidate(data)
    if not candidate.skills:
        raise HTTPException(422, "Include recognizable skills in your resume.")
    known = {skill_key(skill) for skill in candidate.skills}
    priorities = correct_review_spelling(data.preferences)
    wants = dict.fromkeys(phrase.strip() for phrase in re.split(r"[,;\n]", priorities) if phrase.strip())
    rows = []
    for opening in data.openings:
        job = parse("job", Document(text=opening.description))
        if not job.skills:
            raise HTTPException(422, "Include recognizable skills in each job description.")
        review_text = correct_review_spelling(opening.review)
        review = parse("review", Document(text=review_text)) if review_text.strip() else None
        pros = review.pros if review else []
        cons = review.cons if review else []
        overlap = [phrase for phrase in wants
                   if any(contains_phrase(quote, phrase) for quote in pros)
                   and not any(contains_phrase(quote, phrase) for quote in cons)]
        skills = list({skill_key(skill): skill for skill in job.skills}.values())
        matched = [skill for skill in skills if skill_key(skill) in known]
        gaps = [skill for skill in skills if skill_key(skill) not in known]
        coverage = len(matched) / len(skills)
        bonus = .05 * (1 - coverage) * len(overlap) / max(1, len(wants))
        rows.append(dict(
            company=opening.company, role=job.role, score=round(100 * (coverage + bonus), 2),
            coverage=coverage, workplace_bonus=round(100 * bonus, 2), matched=matched,
            gaps=gaps, skills=skills, pros=pros, cons=cons, preference_terms=overlap,
            review_provided=review is not None, review_explanation=explain_review(pros, cons),
        ))
    return sorted(rows, key=lambda row: -row["score"])[:5]
