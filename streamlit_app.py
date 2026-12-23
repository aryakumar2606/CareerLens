"""Streamlit Community Cloud main file."""
import os
import subprocess

import streamlit as st

from frontend.cloud_backend import ensure_backend

# Do not rely on Docker environment variables on Community Cloud.
os.environ["CAREERLENS_TEXT_ONLY"] = "0"
os.environ["CAREERLENS_REQUIRE_PDF_LIMITS"] = "1"
try:
    os.environ["CAREERLENS_API"] = ensure_backend()
except (OSError, RuntimeError, subprocess.SubprocessError):
    st.set_page_config(page_title="CareerLens")
    st.error("CareerLens could not initialize its backend or PDF worker limits. Reboot the app and check its logs.")
    st.stop()

from frontend.app import render_app

render_app()
