"""Verify the portfolio dashboard against its experimental source reports."""
import json
from pathlib import Path

from streamlit.testing.v1 import AppTest
from frontend.evaluation import METHODS


def test_dashboard_uses_recorded_results():
    app = AppTest.from_string(
        "from frontend.evaluation import show_evaluation\nshow_evaluation()", default_timeout=20
    ).run()
    assert not app.exception and not app.error
    rows = app.dataframe[0].value.to_dict("records")
    assert len(rows) == len(METHODS)
    root = Path(__file__).resolve().parents[1]
    for (name, label), row in zip(METHODS.items(), rows):
        report = json.loads((root / "docs" / f"{name}.json").read_text(encoding="utf-8"))
        assert row == {
            "Method": label,
            "Precision@5 (%)": round(report["precision_at_5"] * 100, 2),
            "Recall (%)": round(report["recall"] * 100, 2),
            "F1 (%)": round(report["f1"] * 100, 2),
            "Median warm latency (ms)": round(report["median_warm_ms"], 2),
            "Labelled hits": report["hits"],
            "Profiles with zero hits": report["zero_hits"],
        }
    for metric in ("Precision@5 (%)", "Recall (%)", "F1 (%)"):
        app.radio[0].set_value(metric).run()
        assert not app.exception and not app.error
        assert sum(len(app.get(kind)) for kind in ("arrow_vega_lite_chart", "vega_lite_chart")) == 2
