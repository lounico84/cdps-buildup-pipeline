"""Zwei kleine Bausteine, die mehrere Seiten des Dashboards brauchen."""

import pandas as pd
import streamlit as st


def show_chart(fig, place=st) -> None:
    """Plotly-Grafik über die ganze Breite, mit unseren Farben statt dem Streamlit-Thema."""
    place.plotly_chart(fig, width="stretch", theme=None)


def show_table(table: pd.DataFrame, title: str = "Zahlen als Tabelle") -> None:
    """Tabelle zum Aufklappen. Kommazahlen (Prozent, Meter) werden auf ganze Zahlen gerundet."""
    table = table.copy()
    for column in table.select_dtypes("float").columns:
        table[column] = table[column].round().astype("Int64")
    with st.expander(title):
        st.dataframe(table, hide_index=True, width="stretch")
