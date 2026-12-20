import os
import requests
import streamlit as st
from pypdf import PdfReader

st.set_page_config(page_title="CareerLens", page_icon="◎")
api = os.getenv("CAREERLENS_API", "http://127.0.0.1:8000")
st.title("CareerLens")
try:
    status = requests.get(api + "/health", timeout=10).json()
except requests.RequestException:
    st.error("Start the CareerLens API and reload.")
    st.stop()
st.caption(f"{status['jobs']:,} synthetic jobs · Practice recommendations only · Scores are not hiring probabilities")
if status["remote"]:
    st.warning("Submitted text goes to the configured AI provider. Remove personal details first.")
with st.form("search"):
    resume = st.text_area("Resume", placeholder="Backend Engineer with 2 years using Java, Python and Docker")
    file = st.file_uploader("Or attach a text-based PDF", type="pdf")
    interests = st.text_input("Career interests", placeholder="Healthcare, backend engineering")
    preferences = st.text_input("Workplace keywords", placeholder="flexible, mentoring")
    with st.expander("Add workplace evidence for a job ID"):
        st.caption("The dataset has no employers. Supply a company and review to explore a hypothetical match.")
        jid = st.text_input("Job ID")
        company = st.text_input("Company")
        review = st.text_area("Review")
    method = st.selectbox("Ranking method", ["hybrid","skills","tfidf","torch","tensorflow"],
                          help="Torch and TensorFlow require optional local models.")
    submit = st.form_submit_button("Find my top five", type="primary")
if submit:
    if file:
        try:
            resume = "\n".join(page.extract_text() or "" for page in PdfReader(file).pages)
        except Exception:
            st.error("Could not read PDF. Paste your resume text instead.")
            st.stop()
    evidence = [dict(job_id=jid.strip(), company=company, review=review)] if jid or company or review else []
    try:
        response = requests.post(api + "/recommend", timeout=180, json=dict(
            resume=resume, interests=interests, preferences=preferences, evidence=evidence, method=method))
        result = response.json()
        if not response.ok:
            detail = result.get("detail")
            st.error(detail if isinstance(detail, str) else "Check resume length and complete all review fields.")
            st.stop()
    except requests.RequestException:
        st.error("No usable API response. Check the service and retry.")
        st.stop()
    st.subheader("Your profile")
    st.write(result["profile"])
    for n, row in enumerate(result["results"], 1):
        j = row["job"]
        with st.container(border=True):
            st.subheader(f"{n}. {j['job_title']} · {row['score']:.1f}/100")
            st.caption(f"{j['job_id']} · {j['industry']} · {j['seniority']}")
            st.write("**Matched**", ", ".join(row["matched"]) or "None")
            st.write("**Skills to develop**", ", ".join(row["gaps"]) or "None")
            st.info(row["next_step"])
            if row["company"]:
                st.write(row["company"])
                st.write("Preference overlap", row["preference_terms"])
            with st.expander("Why this score?"):
                st.write(row["factors"])
                st.caption("Skills and TF-IDF use required coverage or cosine alone. Hybrid and neural modes combine 52% required, 28% cosine, 6% optional and 14% level. Review overlap can add up to 5% of the remaining points.")

st.divider()
st.header("Compare your own vacancies")
st.caption("Paste a resume in the field above and submit the search first. This comparison uses skill coverage plus a small bonus for positive review keywords.")
with st.form("compare"):
    openings = st.data_editor([{"company":"", "description":"", "review":""}],
                              num_rows="dynamic", hide_index=True)
    compare = st.form_submit_button("Compare employers")
if compare:
    if file:
        try:
            file.seek(0)
            resume = "\n".join(page.extract_text() or "" for page in PdfReader(file).pages)
        except Exception:
            st.error("Could not read PDF.")
            st.stop()
    try:
        response = requests.post(api + "/compare", timeout=180, json=dict(
            resume=resume, preferences=preferences, openings=[row for row in openings if row["company"]]))
        if not response.ok:
            st.error("Check your resume, company names and job descriptions. Include recognizable skills.")
        else:
            for item in response.json():
                st.subheader(f"{item['company']} · {item['score']}/100")
                st.write(item)
    except requests.RequestException:
        st.error("Comparison service unavailable.")
