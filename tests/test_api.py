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
