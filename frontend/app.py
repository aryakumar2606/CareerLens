import os

import requests
import streamlit as st

from frontend.resume_pdf import read_resume_pdf

API = os.getenv("CAREERLENS_API", "http://127.0.0.1:8000")
COMPONENTS = {
    "required": "Required skills", "cosine": "Text similarity", "optional": "Optional skills",
    "level": "Experience band", "workplace": "Workplace preference",
}


def request(path, payload=None):
    try:
        if payload is None:
            response = requests.get(API + path, timeout=10)
        else:
            response = requests.post(API + path, json=payload, timeout=180)
        data = response.json()
    except requests.RequestException as exc:
        raise ValueError("CareerLens could not reach the API or read its response.") from exc
    if not 200 <= response.status_code < 300:
        detail = data.get("detail") if isinstance(data, dict) else None
        if isinstance(detail, str):
            raise ValueError(detail)
        if isinstance(detail, list) and detail:
            error = detail[0]
            field = next((part for part in reversed(error["loc"]) if isinstance(part, str)), "input")
            label = {"resume": "Resume", "description": "Job description", "openings": "Job postings"}.get(
                field, field.replace("_", " ").capitalize()
            )
            raise ValueError(f"{label} — {error['msg']}")
        raise ValueError("The API could not complete this request. Try again.")
    return data


def show_result(row):
    job = row["job"]
    experience = row["experience_alignment"]
    role = row["role_alignment"]
    with st.container(border=True):
        info, score = st.columns([4, 1])
        info.subheader(job["job_title"])
        info.caption(f"{job['industry']} · {job['seniority']}")
        score.metric("Match score", f"{row['score']:.1f}/100")
        matched, gaps = row["matched"], row["gaps"]
        total = len(matched) + len(gaps)
        st.progress(len(matched) / max(1, total), text=f"{len(matched)} of {total} required skills found")
        left, right = st.columns(2)
        left.markdown("**Skills found**")
        left.write(", ".join(matched) or "No required skills found")
        right.markdown("**Skills to develop**")
        right.write(", ".join(gaps) or "All required skills found")
        if role["exact"]:
            st.caption("Your extracted role matches the job title.")
        elif role["candidate"]:
            st.caption(f"Your extracted role is {role['candidate']}. The titles differ.")
        else:
            st.caption("No role was extracted from the resume.")
        if experience["candidate_band"]:
            st.caption(f"Experience estimate: {experience['years']:g} years · "
                       f"{experience['candidate_band']} profile · {experience['job_band']} opening")
        else:
            st.caption("Experience duration was unclear. It did not contribute to this score.")
        with st.expander("Why this match scored here"):
            for key, points in sorted(row["score_points"].items(), key=lambda item: -item[1]):
                st.write(f"{COMPONENTS[key]} · {points:.2f} points")
            st.caption("Points sum to the match score before rounding. The experience band is a heuristic.")
            if row["company"]:
                st.write(row["company"]["name"])
                st.write("Positive excerpts", row["company"]["pros"])
                st.write("Concerns", row["company"]["cons"])
                st.write("Preference overlap", row["preference_terms"])
        st.info(row["next_step"])


st.set_page_config(page_title="CareerLens", page_icon="🔎", layout="wide")
st.title("CareerLens")
st.markdown("Explore career matches and see which skills could strengthen your next application.")
try:
    status = request("/health")
except ValueError as exc:
    st.error(str(exc))
    st.stop()
if status["remote"]:
    st.warning("The configured AI provider receives submitted text. Remove personal details first.")

input_col, result_col = st.columns([2, 3], gap="large")
with input_col:
    st.header("Your resume")
    source = st.radio("Resume format", ["Paste text", "Upload PDF"], horizontal=True, key="resume_format")
    if source == "Upload PDF":
        file = st.file_uploader("Searchable PDF", type="pdf", help="Up to 5 MB and 12 pages.")
        resume = ""
        if file:
            try:
                resume = read_resume_pdf(file.getvalue())
                st.success(f"Text extracted from {file.name}")
                with st.expander("Review extracted text"):
                    st.text(resume)
            except ValueError as exc:
                st.error(str(exc))
    else:
        resume = st.text_area("Resume text", key="resume_text", height=180, max_chars=30000)
    with st.form("search"):
        interests = st.text_input("Career interests", placeholder="Healthcare, backend engineering", max_chars=500)
        search = st.form_submit_button("Find my matches", type="primary", disabled=not resume.strip())
    if search:
        st.session_state.pop("recommendations", None)
        try:
            with st.spinner("Matching your resume to job requirements…"):
                st.session_state["recommendations"] = request("/recommend", dict(
                    resume=resume, interests=interests))
        except ValueError as exc:
            st.error(str(exc))

with result_col:
    st.header("Recommended jobs")
    st.caption("Matches use sample postings from the career catalog.")
    result = st.session_state.get("recommendations")
    if result and any(
        not {"experience_alignment", "role_alignment", "score_points"} <= row.keys()
        for row in result["results"]
    ):
        st.session_state.pop("recommendations", None)
        st.warning(
            "These recommendations use an older format. Submit the resume again. "
            "If this message repeats, restart the CareerLens API from the current checkout."
        )
    elif result:
        profile = result["profile"]
        with st.expander("Extracted profile", expanded=True):
            st.write(profile["role"] or "Role unknown")
            years = profile["years"]
            st.caption("Experience unknown" if years is None else f"{years:g} years of experience")
            st.write(", ".join(profile["skills"]) or "No skills extracted")
        for row in result["results"]:
            show_result(row)
    else:
        st.info("Paste your resume or upload a searchable PDF, then choose Find my matches.")

with st.expander("Compare job postings you found"):
    st.caption("Paste up to 10 job descriptions to see how your resume fits each opening.")
    count = st.number_input("Number of postings", min_value=1, max_value=10, value=2)
    with st.form("compare"):
        openings = []
        for index in range(count):
            with st.container(border=True):
                st.markdown(f"**Posting {index + 1}**")
                company = st.text_input("Company", key=f"company_{index}", max_chars=100)
                description_col, review_col = st.columns([3, 2])
                description = description_col.text_area(
                    "Job description", key=f"description_{index}", height=150, max_chars=6000,
                    placeholder="Paste the job title and requirements.",
                )
                review = review_col.text_area(
                    "Workplace review (optional)", key=f"review_{index}", height=150, max_chars=5000,
                    placeholder="Paste a review to compare workplace priorities.",
                )
                openings.append(dict(company=company, description=description, review=review))
        preferences = st.text_input(
            "Workplace priorities (optional)", placeholder="Flexible hours, mentoring", max_chars=500,
            help="CareerLens looks for these priorities in the review excerpts you supply."
        )
        compare = st.form_submit_button("Compare job postings", disabled=not resume.strip())
    if compare:
        try:
            entries = [{key: (value or "").strip() for key, value in row.items()} for row in openings]
            entries = [row for row in entries if any(row.values())]
            if not entries:
                raise ValueError("Add a company name and paste its job description to compare an opening.")
            for number, entry in enumerate(entries, 1):
                if not entry["company"] or not entry["description"]:
                    missing = "a company name" if not entry["company"] else "a job description"
                    raise ValueError(f"Posting {number} needs {missing}.")
            rows = request("/compare", dict(resume=resume, preferences=preferences, openings=entries))
            st.subheader("Comparison results")
            st.caption("Scores reflect recognized skills in the supplied posting. Review evidence can add a small bonus.")
            for item in rows:
                with st.container(border=True):
                    title, score = st.columns([4, 1])
                    title.subheader(item["company"])
                    title.caption(item["role"] or "Job title could not be extracted")
                    score.metric("Match score", f"{item['score']:.1f}/100")
                    gaps = item["gaps"]
                    matched = [skill for skill in item["skills"] if skill not in gaps]
                    coverage = len(matched) / len(item["skills"])
                    st.progress(coverage, text=f"{len(matched)} of {len(item['skills'])} recognized skills matched")
                    found_col, gap_col = st.columns(2)
                    found_col.markdown("**Found on your resume**")
                    found_col.write(", ".join(matched) or "None of the recognized skills")
                    gap_col.markdown("**Missing from your resume**")
                    gap_col.write(", ".join(gaps) or "All recognized skills matched")
                    if item.get("workplace_bonus"):
                        st.caption(f"Review bonus · +{item['workplace_bonus']:.2f} points")
                    if item.get("review_provided"):
                        st.markdown("**What the workplace review says**")
                        explanation = item.get("review_explanation", [])
                        if explanation:
                            st.write(" ".join(explanation))
                        else:
                            st.caption("No clear positive or negative details were recognized in the excerpt.")
                        if item["preference_terms"]:
                            priorities = ", ".join(item["preference_terms"])
                            st.caption(f"The positive feedback mentions these priorities you entered: {priorities}.")
        except ValueError as exc:
            st.error(str(exc))
