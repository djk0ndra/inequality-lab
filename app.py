"""Inequality Lab local application."""

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from inequality_lab.web import app

st.set_page_config(page_title="Inequality Lab", layout="wide", initial_sidebar_state="expanded")
app.main()
