"""Inequality Lab local application."""

import os
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from inequality_lab.web import app

st.set_page_config(page_title="Inequality Lab", layout="wide", initial_sidebar_state="expanded")
from inequality_lab.web.cloud import session_scope

# Set this in Community Cloud's deployment secrets.
try:
    cloud = str(st.secrets.get("INEQUALITY_LAB_CLOUD", os.environ.get("INEQUALITY_LAB_CLOUD", ""))) == "1"
except FileNotFoundError:
    cloud = os.environ.get("INEQUALITY_LAB_CLOUD") == "1"
with session_scope(st.session_state, cloud):
    if cloud:
        st.sidebar.caption("Облачная сессия. Скачайте результаты до закрытия вкладки.")
    app.main()
