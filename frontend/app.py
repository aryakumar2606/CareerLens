"""CareerLens Streamlit workspace."""
from hashlib import sha256
import os
import re

import requests
import streamlit as st

from frontend.evaluation import show_evaluation
from frontend.resume_pdf import read_resume_pdf
from frontend.theme import HERO, STYLES

TEXT_ONLY = os.getenv("CAREERLENS_TEXT_ONLY") == "1"
COMPONENTS = {
    "required": "Required skills", "cosine": "Text similarity", "optional": "Optional skills",
    "level": "Experience band", "workplace": "Workplace preference",
}


def request(path, payload=None):
    api = os.getenv("CAREERLENS_API", "http://127.0.0.1:8000").rstrip("/")
    try:
        if payload is None:
            response = requests.get(api + path, timeout=8)
        else:
            response = requests.post(api + path, json=payload, timeout=120)
        data = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise ValueError("The CareerLens API is unavailable. Check that the backend is running and try again.") from exc
    if not 200 <= response.status_code < 300:
        detail = data.get("detail") if isinstance(data, dict) else None
        if isinstance(detail, str):
            raise ValueError(detail)
        if isinstance(detail, list) and detail and isinstance(detail[0], dict):
            error = detail[0]
            field = next((part for part in reversed(error.get("loc", [])) if isinstance(part, str)), "input")
            label = {"resume": "Resume", "description": "Job description", "openings": "Job postings"}.get(
                field, field.replace("_", " ").capitalize()
            )
            raise ValueError(f"{label} — {error.get('msg', 'Check this field.')}")
        raise ValueError("The API could not complete this request. Try again.")
    return data


def skill_coverage(matched, gaps, scope):
    total = len(matched) + len(gaps)
    st.progress(len(matched) / max(1, total), text=f"{len(matched)} of {total} {scope} skills matched")
    left, right = st.columns(2)
    left.markdown("**Matching skills**")
    left.write(", ".join(matched) or "No overlap found")
    right.markdown("**Skills to develop**")
    right.write(", ".join(gaps) or "All listed skills matched")


def show_match(row, index):
    job = row["job"]
    experience = row["experience_alignment"]
    role = row["role_alignment"]
    with st.container(border=True, key=f"match_card_{index}"):
        info, score = st.columns([4, 2])
        info.subheader(job["job_title"])
        info.caption(f"{job['industry']} · {job['seniority']} · Sample posting")
        score.metric("Match score", f"{row['score']:.1f}/100")
        skill_coverage(row["matched"], row["gaps"], "required")
        st.markdown("**Experience alignment**")
        if experience["candidate_band"]:
            aligned = "Aligned" if experience["candidate_band"] == experience["job_band"] else "Different bands"
            st.caption(f"{aligned} · {experience['years']:g} years · "
                       f"{experience['candidate_band']} profile · {experience['job_band']} opening")
        else:
            st.caption("Add years to your profile to include experience in the score.")
        with st.expander("Why this role matched"):
            if role["exact"]:
                st.write("Your reviewed role matches the posting title.")
            elif role["candidate"]:
                st.write(f"Your reviewed role is {role['candidate']}.")
            for key, points in sorted(row["score_points"].items(), key=lambda item: -item[1]):
                st.write(f"{COMPONENTS.get(key, key)} · {points:.2f} points")
            st.caption("Experience bands are a ranking heuristic. Displayed points may differ from the total due to rounding.")
            if row.get("company"):
                st.write(row["company"]["name"])
                for detail in row["company"]["pros"] + row["company"]["cons"]:
                    st.write(detail)
        st.info(row["next_step"])


def intake():
    with st.container(border=True, key="resume_intake"):
        if TEXT_ONLY:
            st.header("Paste resume text")
            st.caption("Use fictional or de-identified resume text. PDF uploads are off in this demo.")
            source = "Paste text"
        else:
            st.header("Upload your resume")
            st.caption("Upload a searchable PDF or paste the text. You can edit the extracted details before matching.")
            if os.getenv("CAREERLENS_REQUIRE_PDF_LIMITS") == "1":
                st.caption("For this hosted demo, use a fictional or de-identified resume.")
            source = st.radio("Resume source", ["Upload PDF", "Paste text"], horizontal=True, key="resume_format")
        resume = ""
        filename = "Pasted resume"
        if source == "Upload PDF":
            file = st.file_uploader("Searchable PDF", type="pdf", help="Up to 5 MB and 12 pages.")
            if file:
                try:
                    data = file.getvalue()
                    digest = sha256(data).digest()
                    cached = st.session_state.get("pdf_preview")
                    if cached is None or cached[0] != digest:
                        st.session_state.pop("pdf_preview", None)
                        cached = (digest, read_resume_pdf(data))
                        st.session_state["pdf_preview"] = cached
                    resume = cached[1]
                    filename = file.name
                    st.caption(f"{filename} · {len(resume):,} characters extracted")
                    with st.expander("Preview extracted text"):
                        st.text(resume)
                except ValueError as exc:
                    st.error(str(exc))
            else:
                st.session_state.pop("pdf_preview", None)
        else:
            st.session_state.pop("pdf_preview", None)
            resume = st.text_area("Resume text", key="resume_text", height=160, max_chars=30000)
        if st.button("Extract profile", key="extract_profile", type="primary", disabled=not resume.strip()):
            try:
                with st.spinner("Reading role, skills, and experience…"):
                    profile = request("/extract/resume", {"text": resume})
                for key in ("reviewed_profile", "recommendations", "comparison_results"):
                    st.session_state.pop(key, None)
                st.session_state["extracted_from"] = filename
                st.session_state["profile_role"] = profile["role"]
                st.session_state["profile_years"] = profile["years"]
                st.session_state["profile_skills"] = ", ".join(profile["skills"])
            except (ValueError, KeyError) as exc:
                st.error(str(exc) if isinstance(exc, ValueError) else "The API did not return a usable profile.")


def review_profile():
    source = st.session_state.get("extracted_from")
    if not source:
        st.info("Extract a profile to review your role, experience, and skills here.")
        return
    with st.container(border=True, key="profile_editor"):
        st.header("Review your profile")
        st.caption(f"Source · {source}")
        st.write("Check what was extracted and add anything the parser missed.")
        with st.form("profile_form"):
            left, right = st.columns(2)
            role = left.text_input("Current or target role", key="profile_role", max_chars=150,
                                   placeholder="e.g. Data Analyst")
            years = right.number_input("Years of experience", min_value=0.0, max_value=100.0,
                                       step=0.25, format="%.2f", value=None, key="profile_years",
                                       placeholder="Leave blank if unknown")
            skills = st.text_area("Skills", key="profile_skills", height=100,
                                  help="Use commas or new lines to separate skills.")
            interests = st.text_input("Career interests (optional)", key="career_interests", max_chars=500,
                                      placeholder="e.g. healthcare analytics")
            submit = st.form_submit_button("Find my matches", type="primary")
        if submit:
            parts = (part.strip() for part in re.split(r"[,\n]", skills))
            cleaned = {}
            for skill in filter(None, parts):
                cleaned.setdefault(skill.casefold(), skill)
            if not role.strip() and not cleaned:
                st.error("Add a role or at least one skill before matching.")
                return
            profile = {"role": role.strip(), "years": years, "skills": list(cleaned.values())}
            try:
                with st.spinner("Ranking sample postings against your reviewed profile…"):
                    result = request("/recommend", {"profile": profile, "interests": interests})
                rows = result.get("results") if isinstance(result, dict) else None
                if not isinstance(rows, list) or any(
                    not {"experience_alignment", "role_alignment", "score_points"} <= row.keys() for row in rows
                ):
                    raise ValueError("The running API returned an older result format. Restart it from this checkout.")
                if st.session_state.get("reviewed_profile") != profile:
                    st.session_state.pop("comparison_results", None)
                st.session_state["reviewed_profile"] = profile
                st.session_state["recommendations"] = rows
            except ValueError as exc:
                st.error(str(exc))


def workspace():
    st.markdown(
        HERO.format(resume_step="Paste resume text" if TEXT_ONLY else "Upload your resume"),
        unsafe_allow_html=True,
    )
    intake()
    review_profile()
    st.header("Recommended roles")
    st.caption("Synthetic sample catalog · Scores describe profile fit and do not predict hiring outcomes.")
    rows = st.session_state.get("recommendations", [])
    if isinstance(rows, dict):
        st.session_state.pop("recommendations", None)
        st.info("Run a new match to refresh recommendations from the earlier session.")
    elif rows:
        for index, row in enumerate(rows):
            show_match(row, index)
    else:
        st.info("Your top matches will appear here after you review your profile and run a match.")


def compare_postings():
    st.title("Compare employers")
    st.write("Compare your reviewed skills against job descriptions you bring to CareerLens.")
    st.caption("User-provided postings and workplace excerpts · Separate from the synthetic sample catalog")
    profile = st.session_state.get("reviewed_profile")
    if not profile or not profile["skills"]:
        st.info("In Resume workspace, extract your profile, confirm at least one skill, and choose Find my matches.")
        return
    st.caption(f"Using your reviewed profile · {profile['role'] or 'Role unspecified'} · {len(profile['skills'])} skills")
    st.session_state.setdefault("posting_count", 2)
    count = st.number_input("Number of postings", min_value=1, max_value=10, key="posting_count")
    with st.form("compare"):
        entries = []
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
                    placeholder="Paste a review excerpt you want to include.",
                )
                if company.strip() or description.strip() or review.strip():
                    entries.append((index + 1, dict(company=company.strip(), description=description.strip(),
                                                     review=review.strip())))
        priorities = st.text_input("Workplace priorities (optional)", key="workplace_priorities",
                                   placeholder="e.g. flexible hours, mentoring", max_chars=500)
        submit = st.form_submit_button("Compare postings", type="primary")
    if submit:
        try:
            if not entries:
                raise ValueError("Add a company and job description to compare a posting.")
            for number, entry in entries:
                if not entry["company"] or not entry["description"]:
                    missing = "a company name" if not entry["company"] else "a job description"
                    raise ValueError(f"Posting {number} needs {missing}.")
            with st.spinner("Comparing skill coverage and reviewing the excerpts you provided…"):
                st.session_state["comparison_results"] = request("/compare", {
                    "profile": profile, "preferences": priorities, "openings": [entry for _, entry in entries],
                })
        except ValueError as exc:
            st.error(str(exc))
    if rows := st.session_state.get("comparison_results"):
        st.header("Comparison results")
        st.caption("Shows up to five postings. Scores use recognized skills and may include a small bonus for review evidence.")
        for index, item in enumerate(rows):
            with st.container(border=True, key=f"employer_card_{index}"):
                title, score = st.columns([4, 2])
                title.subheader(item["company"])
                title.caption(item["role"] or "Job title could not be extracted")
                score.metric("Match score", f"{item['score']:.1f}/100")
                match = item.get("matched", [skill for skill in item["skills"] if skill not in item["gaps"]])
                skill_coverage(match, item["gaps"], "recognized")
                if item.get("workplace_bonus"):
                    st.caption(f"Workplace priority bonus · +{item['workplace_bonus']:.2f} points")
                if item.get("review_provided"):
                    st.markdown("**What the supplied review says**")
                    text = " ".join(item.get("review_explanation", []))
                    st.write(text or "No clear positive or negative details were recognized.")
                    if item["preference_terms"]:
                        st.caption("Priorities mentioned · " + ", ".join(item["preference_terms"]))
                    st.caption("Based on the supplied excerpt. CareerLens does not verify employer reviews.")


def render_app():
    # A transparent favicon keeps the browser tab visually text-only.
    st.set_page_config(
        page_title="CareerLens",
        page_icon='<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16"></svg>',
        layout="wide",
    )
    st.markdown(STYLES, unsafe_allow_html=True)
    # Keep committed form values when the sidebar switches pages.
    for key in list(st.session_state.keys()):
        if key in {"resume_format", "resume_text", "profile_role", "profile_years", "profile_skills",
                   "career_interests", "posting_count", "workplace_priorities"} or re.fullmatch(
            r"(?:company|description|review)_\d+", key
        ):
            st.session_state[key] = st.session_state[key]

    with st.sidebar:
        st.header("CareerLens")
        st.caption("Career matching workspace")
        page = st.radio("Navigation", ["Resume workspace", "Compare employers", "Model evaluation"], key="navigation")
        st.divider()
        if reviewed := st.session_state.get("reviewed_profile"):
            st.caption("Reviewed profile")
            st.write(reviewed["role"] or "Role unspecified")
            st.caption(f"{len(reviewed['skills'])} skills")
        else:
            st.caption("Start with pasted resume text." if TEXT_ONLY else "Start by uploading or pasting a resume.")
    if page == "Model evaluation":
        show_evaluation()
    else:
        try:
            status = request("/health")
            if status.get("remote"):
                st.warning("The configured extraction provider receives submitted documents. Remove personal details first.")
        except ValueError as exc:
            st.warning(str(exc))
        if page == "Resume workspace":
            workspace()
        else:
            compare_postings()


if __name__ == "__main__":
    render_app()
