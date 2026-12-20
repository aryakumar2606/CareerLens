from functools import lru_cache
import re
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from database import db


def job_text(j):
    return " ".join([j["job_title"], j["industry"], *j["must_have_skills"], *j["nice_to_have_skills"]])


def profile_text(r):
    return " ".join([r["role"], r.get("industry", ""), *r["skills"]])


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
    skills = np.array([coverage(j["must_have_skills"], known) for j in jobs])
    query = profile_text(profile) + " " + interests
    cosine = np.zeros(len(jobs)) if method == "skills" else np.clip(index(method.removesuffix("_only"))(query), 0, 1)
    base = skills if method == "skills" else cosine
    rerank = method in ("hybrid", "torch", "tensorflow")
    if rerank:
        base = .65 * skills + .35 * cosine
    years = float(profile.get("years_experience") or 0)
    level = "Junior" if years < 3 else "Mid" if years < 6 else "Senior"
    wants = terms(preferences)
    results = []
    for i in np.argsort(-base, kind="stable")[:100]:
        j = jobs[i]
        company = (companies or {}).get(j["job_id"], {})
        good = terms(" ".join(company.get("pros", [])))
        bad = terms(" ".join(company.get("cons", [])))
        fit = len(wants & (good - bad)) / max(1, len(wants))
        factors = {"required": float(skills[i]), "cosine": float(cosine[i]),
                   "optional": coverage(j["nice_to_have_skills"], known),
                   "level": float(j["seniority"] == level), "workplace": fit}
        score = base[i]
        if rerank:
            score = .80 * score + .06 * factors["optional"] + .14 * factors["level"]
            score += .05 * fit * (1 - score)
        required = j["must_have_skills"]
        gaps = [s for s in required if s.casefold() not in known]
        results.append(dict(job=j, company=company, score=round(float(score)*100, 3),
                            factors=factors, matched=[s for s in required if s not in gaps],
                            gaps=gaps, preference_terms=sorted(wants & (good - bad)),
                            next_step=(f"Build a small {j['industry']} project using {gaps[0]} and document the result."
                                       if gaps else "Add measurable outcomes for your matched skills.")))
    return sorted(results, key=lambda r: -r["score"])[:5]
