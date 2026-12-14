"""Definitionen und Glossar: alle Begriffe in Worten und alle Werte aus config.py."""

import streamlit as st

from src.config import ROOT
from src.definitions import definitions_table

# Glossar mit allen Begriffen (gleiche Datei wie in docs/), ohne die erste Zeile mit dem Titel
GLOSSARY = ROOT / "docs" / "glossar.md"

st.header("Definitionen und Glossar")
if GLOSSARY.exists():
    with st.expander("Glossar: alle Begriffe des Dashboards"):
        st.markdown(GLOSSARY.read_text(encoding="utf-8").split("\n", 1)[1])

# Alle Werte aus config.py, als feste Tabelle, damit die Erklärungen ganz sichtbar sind
st.subheader("Definitionen")
st.caption("Alle Werte stehen in src/config.py. Werte mit Vorschlag sind mit dem FC St. Gallen abzustimmen.")
st.table(definitions_table().set_index("Name in config.py"))
