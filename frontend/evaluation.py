"""Read the committed experimental reports for the evaluation page."""
import json
from pathlib import Path

import streamlit as st

METHODS = {
    "skills": "Skill overlap",
    "tfidf": "TF-IDF",
    "hybrid": "Hybrid",
    "torch_only": "MiniLM",
    "torch": "MiniLM + reranking",
    "tensorflow_only": "BiLSTM",
    "tensorflow": "BiLSTM + reranking",
}


def show_evaluation():
    st.title("Model evaluation")
    st.write("Compare how the tested ranking methods performed on the same held-out synthetic benchmark.")
    report_dir = Path(__file__).resolve().parents[1] / "docs"
    reports = {}
    missing = []
    for key, label in METHODS.items():
        try:
            data = json.loads((report_dir / f"{key}.json").read_text(encoding="utf-8-sig"))
            reports[key] = {
                "Method": label, "Precision@5 (%)": round(data["precision_at_5"] * 100, 2),
                "Recall (%)": round(data["recall"] * 100, 2), "F1 (%)": round(data["f1"] * 100, 2),
                "Median warm latency (ms)": round(data["median_warm_ms"], 2),
                "Labelled hits": data["hits"], "Profiles with zero hits": data["zero_hits"],
            }
        except (OSError, ValueError, KeyError, TypeError):
            missing.append(label)
    if not reports:
        st.info("Evaluation reports are unavailable in this installation.")
        return
    if missing:
        st.warning("Reports unavailable for " + ", ".join(missing) + ".")
    st.caption("Recorded experiment · 100 held-out profiles · 2,500 synthetic postings · 500 retrieved results per method")
    if hybrid := reports.get("hybrid"):
        with st.container(border=True):
            st.markdown("**Hybrid · current recommendation method**")
            a, b, c = st.columns(3)
            a.metric("Precision@5", f"{hybrid['Precision@5 (%)']:.2f}%")
            b.metric("Labelled hits", f"{hybrid['Labelled hits']} / 500")
            c.metric("Median warm latency", f"{hybrid['Median warm latency (ms)']:.2f} ms")

    values = list(reports.values())
    left, right = st.columns(2)
    with left:
        st.subheader("Retrieval quality")
        metric = st.radio("Quality metric", ["Precision@5 (%)", "Recall (%)", "F1 (%)"], horizontal=True)
        st.bar_chart(values, x="Method", y=metric, horizontal=True, color="#087F79")
    with right:
        st.subheader("Inference latency")
        st.caption("Median warmed-up query on the benchmark machine. Lower is faster.")
        st.bar_chart(values, x="Method", y="Median warm latency (ms)", horizontal=True, color="#254973")
    with st.expander("Full results"):
        st.dataframe(values, hide_index=True)
    with st.container(border=True):
        st.subheader("What the benchmark can tell us")
        st.write(
            "Precision@5 counts labelled hits among five recommendations. Recall measures the share of "
            "known positives found, and F1 combines precision and recall."
        )
        st.write(
            "Each posting labels only 30 candidate profiles. The benchmark counts unjudged pairs as misses, "
            "so a missed label can still be a plausible match. Results use synthetic data and do not measure "
            "real hiring outcomes. Timing depends on the machine and its workload."
        )
        st.caption("Source: the committed experimental reports in docs/ and the protocol in docs/qa.md.")
