"""Shared styles, including role-based result tabs across Streamlit versions."""
from pathlib import Path


def load_theme():
    sheets = ("ui_theme.css", "studio.css", "library_studio.css", "account_studio.css")
    css = "\n".join(Path(__file__).with_name(sheet).read_text(encoding="utf-8") for sheet in sheets)
    return f"<style>{css}</style>"
