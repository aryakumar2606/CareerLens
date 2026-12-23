from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_workflow():
    assert client.get("/health").json()["jobs"] >= 5
    data = dict(resume="Backend Engineer, 2 years Java Python Docker", preferences="flexible")
    rows = client.post("/recommend", json=data).json()["results"]
    assert len(rows) == 5
    assert all(a["score"] >= b["score"] for a,b in zip(rows, rows[1:]))
    top = rows[0]
    assert set(top["matched"] + top["gaps"]) == set(top["job"]["must_have_skills"])
    data["evidence"] = [dict(job_id=top["job"]["job_id"], company="Fixture", review="Great flexible hours. Poor pay.")]
    updated = client.post("/recommend", json=data).json()["results"][0]
    assert updated["company"]["cons"] and updated["preference_terms"] == ["flexible"]
    assert updated["score"] >= top["score"]
    assert client.post("/extract/job", json={"text":"Java developer"}).json()["skills"]
    assert client.post("/recommend", json={"resume":"??"}).status_code == 422


def test_compare():
    data = dict(resume="Python SQL", preferences="flexible", openings=[
        dict(company="Fixture A", description="Java"),
        dict(company="Fixture B", description="Python Java", review="Great flexible hours.")])
    rows = client.post("/compare", json=data).json()
    assert rows[0]["company"] == "Fixture B"
    assert rows[0]["gaps"] == ["Java"] and rows[0]["score"] == 52.5

def test_validation_and_unknown_duration():
    response = client.post("/recommend", json={"resume": "private resumé " * 3000})
    assert response.status_code == 422
    assert "private" not in response.text
    response = client.post("/recommend", json={"resume": "Backend Engineer Python"})
    assert response.status_code == 200
    row = response.json()["results"][0]
    assert row["experience_alignment"]["candidate_band"] is None
    assert "level" not in row["score_points"]
    assert abs(sum(row["score_points"].values()) - row["score"]) <= .003

def test_compare_amazon_title_skill_aliases_and_phrases():
    posting = (
        "Junior Machine Learning Engineer. Requires Python, Scikit-learn, TensorFlow, NLP, "
        "Pandas and machine learning fundamentals."
    )
    data = dict(
        resume="Data Analyst. Python, Pandas, TensorFlow and machine learning.",
        preferences="career growth, flexible working hours, remote work",
        openings=[dict(company="Amazon", description=posting,
                       review="xcellent technical exposure and career growth, but demanding deadlines and high workload.")],
    )
    response = client.post("/compare", json=data)
    assert response.status_code == 200
    row = response.json()[0]
    assert row["role"] == "Junior Machine Learning Engineer"
    assert len(row["skills"]) == 6
    assert row["matched"] == ["Machine Learning", "Pandas", "Python", "TensorFlow"]
    assert row["gaps"] == ["NLP", "Scikit-learn"]
    assert row["coverage"] == 4 / 6
    assert row["preference_terms"] == ["career growth"]
    assert row["cons"] == ["demanding deadlines and high workload"]

    data["resume"] += " Built models with sklearn and natural language processing."
    row = client.post("/compare", json=data).json()[0]
    assert row["gaps"] == [] and row["score"] == 100

def test_compare_corrects_review_typos_and_explains_vague_concern():
    response = client.post("/compare", json=dict(
        resume="Data Analyst with Python and SQL.",
        preferences="salry, flexible hours",
        openings=[dict(company="Example", description="Data Analyst. Requires Python and SQL.",
                       review="good salry, but bad")],
    ))
    assert response.status_code == 200
    row = response.json()[0]
    assert row["pros"] == ["good salary"]
    assert row["preference_terms"] == ["salary"]
    assert row["review_explanation"] == [
        "The reviewer describes the salary as good.",
        "The review raises a concern without saying what went wrong.",
    ]

def test_reviewed_profile_drives_ranking_and_employer_comparison():
    reviewed = {"role": "Data Analyst", "skills": ["Python", "SQL"], "years": 4.5}
    response = client.post("/recommend", json={"profile": reviewed, "resume": "Sales Manager. Java."})
    assert response.status_code == 200
    data = response.json()
    assert data["profile"] == reviewed
    assert all(row["experience_alignment"]["years"] == 4.5 for row in data["results"])
    comparison = client.post("/compare", json={
        "profile": reviewed,
        "openings": [{"company": "Fixture", "description": "Data Analyst. Requires Python and Java."}],
    })
    assert comparison.status_code == 200
    assert comparison.json()[0]["matched"] == ["Python"]
    assert comparison.json()[0]["gaps"] == ["Java"]
    assert client.post("/recommend", json={"profile": {**reviewed, "years": -1}}).status_code == 422
    assert client.post("/recommend", json={}).status_code == 422
