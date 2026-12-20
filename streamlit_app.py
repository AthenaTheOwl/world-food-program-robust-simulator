"""Streamlit Cloud entrypoint.

The app implementation lives in app.py. Keeping this thin wrapper lets local
runs and hosted runs use the same product surface.
"""

from app import render_app

render_app()
