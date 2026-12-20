import os

import requests
import streamlit as st

from frontend.resume_pdf import read_resume_pdf

API = os.getenv("CAREERLENS_API", "http://127.0.0.1:8000")
DEMO = "Backend Engineer with 2 years of experience. Skills: Java, Python and Docker."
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
        raise ValueError(detail if isinstance(detail, str) else "Check the required fields and length limits.")
    return data


def show_result(row):
    job = row["job"]
    experience = row["experience_alignment"]
    role = row["role_alignment"]
    with st.container(border=True):
        info, score = st.columns([4, 1])
        info.subheader(job["job_title"])
        info.caption(f"{job['industry']} · {job['seniority']} · {job['job_id']}")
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
st.caption(f"{status['jobs']:,} synthetic openings · Career exploration demo")
if status["remote"]:
    st.warning("The configured AI provider receives submitted text. Remove personal details first.")

input_col, result_col = st.columns([2, 3], gap="large")
with input_col:
    st.header("Your resume")
    if st.button("Load sample resume"):
        st.session_state["resume_text"] = DEMO
    source = st.radio("Resume format", ["Paste text", "Upload PDF"], horizontal=True)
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
    preferences = st.text_input("Workplace priorities", placeholder="Flexible hours, mentoring", max_chars=500)
    with st.form("search"):
        interests = st.text_input("Career interests", placeholder="Healthcare, backend engineering", max_chars=500)
        with st.expander("Ranking options and review evidence"):
            method = st.selectbox("Matching method", ["hybrid", "skills", "tfidf", "torch", "tensorflow"])
            jid = st.text_input("Job ID")
            company = st.text_input("Company")
            review = st.text_area("Review excerpt")
        search = st.form_submit_button("Find my matches", type="primary", disabled=not resume.strip())
    if search:
        st.session_state.pop("recommendations", None)
        evidence = [dict(job_id=jid.strip(), company=company, review=review)] if jid or company or review else []
        try:
            with st.spinner("Matching your resume to job requirements…"):
                st.session_state["recommendations"] = request("/recommend", dict(
                    resume=resume, interests=interests, preferences=preferences, evidence=evidence, method=method))
        except ValueError as exc:
            st.error(str(exc))

with result_col:
    st.header("Recommended jobs")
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
        st.info("Add a resume, or load the sample, to see your matches.")

st.divider()
st.header("Compare your own vacancies")
st.caption("Use the same resume to compare openings and review excerpts you supply.")
with st.form("compare"):
    openings = st.data_editor([{"company": "", "description": "", "review": ""}],
                              num_rows="dynamic", hide_index=True)
    compare = st.form_submit_button("Compare employers", disabled=not resume.strip())
if compare:
    try:
        rows = request("/compare", dict(resume=resume, preferences=preferences,
                                      openings=[row for row in openings if row["company"]]))
        for item in rows:
            with st.container(border=True):
                st.subheader(f"{item['company']} · {item['score']:.1f}/100")
                st.write(item["role"] or "Role unknown")
                st.write("Skills to develop", ", ".join(item["gaps"]) or "None identified")
                st.write("Positive excerpts", item["pros"])
                st.write("Concerns", item["cons"])
    except ValueError as exc:
        st.error(str(exc))
