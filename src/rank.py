from functools import lru_cache
import re
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from database import db


def job_text(j):
    return " ".join([j["job_title"], j["industry"], *j["must_have_skills"], *j["nice_to_have_skills"]])


def profile_text(r):
    return " ".join([r["role"], (r.get("industry") or ""), *r["skills"]])


@lru_cache(maxsize=1)
def catalog():
    return db.jobs()


@lru_cache(maxsize=4)
def index(name):
    texts = list(map(job_text, catalog()))
    if name in ("torch", "tensorflow"):
        from src.neural import scorer
        return scorer(name, texts)
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), token_pattern=r"(?u)\b\w[\w+#]*")
    matrix = vectorizer.fit_transform(texts)
    return lambda q: (matrix @ vectorizer.transform([q]).T).toarray().ravel()


def terms(text):
    return set(re.findall(r"[\w+#]+", text.casefold()))


def coverage(required, known):
    return sum(s.casefold() in known for s in required) / max(1, len(required))


def rank(profile, interests="", preferences="", companies=None, method="hybrid"):
    jobs = catalog()
    known = {s.casefold() for s in profile["skills"]}
    required = np.array([coverage(j["must_have_skills"], known) for j in jobs])
    optional = np.array([coverage(j["nice_to_have_skills"], known) for j in jobs])
    query = profile_text(profile) + " " + interests
    cosine = np.zeros(len(jobs)) if method == "skills" else np.clip(
        index(method.removesuffix("_only"))(query), 0, 1
    )
    years = profile.get("years_experience")
    level = None if years is None else "Junior" if years < 3 else "Mid" if years < 6 else "Senior"
    level_match = np.array([bool(level and j["seniority"] == level) for j in jobs], dtype=float)
    title = profile["role"].casefold()
    role_match = np.array([bool(title and j["job_title"].casefold() == title) for j in jobs])
    wants = terms(preferences)
    companies = companies or {}
    workplace = {
        job_id: wants & (terms(" ".join(company.get("pros", []))) -
                         terms(" ".join(company.get("cons", []))))
        for job_id, company in companies.items()
    }
    fit = np.array([len(workplace.get(j["job_id"], ())) / max(1, len(wants)) for j in jobs])

    if method in ("hybrid", "torch", "tensorflow"):
        points = {"required": .52 * required, "cosine": .28 * cosine, "optional": .06 * optional}
        if level:
            points["level"] = .14 * level_match
        else:
            points = {key: values / .86 for key, values in points.items()}
        raw = sum(points.values())
        points["workplace"] = .05 * fit * (1 - raw)
        scores = raw + points["workplace"]
        # Score the small catalog before sorting so preferences and level can affect every job.
        order = np.lexsort((~role_match, -scores))
    else:
        points = {"required": required} if method == "skills" else {"cosine": cosine}
        scores = next(iter(points.values()))
        order = np.argsort(-scores, kind="stable")

    results = []
    for i in order[:5]:
        job = jobs[i]
        required_skills = job["must_have_skills"]
        matched = [skill for skill in required_skills if skill.casefold() in known]
        gaps = [skill for skill in required_skills if skill.casefold() not in known]
        results.append(dict(
            job=job, company=companies.get(job["job_id"], {}), score=round(float(scores[i])*100, 3),
            factors={"required": float(required[i]), "cosine": float(cosine[i]),
                     "optional": float(optional[i]), "level": float(level_match[i]) if level else None,
                     "workplace": float(fit[i])},
            score_points={key: round(float(values[i])*100, 3) for key, values in points.items()},
            role_alignment={"candidate": profile["role"] or None, "job": job["job_title"],
                            "exact": bool(role_match[i])},
            experience_alignment={"years": years, "candidate_band": level,
                                  "job_band": job["seniority"] or None},
            matched=matched, gaps=gaps, preference_terms=sorted(workplace.get(job["job_id"], ())),
            next_step=(f"Build a small project using {gaps[0]} and document what you produced."
                       if gaps else "Show measurable outcomes for the skills you used."),
        ))
    return results
