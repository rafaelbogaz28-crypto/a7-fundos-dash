"""A7 Capital - Dashboard de Cobertura de Fundos.

Rodar:
    streamlit run app.py
"""
from __future__ import annotations

import sqlite3

import streamlit as st

from src.db import DB_PATH, ensure_db
from src.seed import run as seed_run
from src.ui import fundo_detail, overview


def _bootstrap_if_empty():
    """Se o banco nao existe ou esta vazio, roda o seed automaticamente.
    Importante pro deploy no Streamlit Cloud, onde a cada rebuild o DB some."""
    ensure_db()
    try:
        with sqlite3.connect(DB_PATH) as conn:
            n = conn.execute("SELECT COUNT(*) FROM fundos").fetchone()[0]
    except sqlite3.OperationalError:
        n = 0
    if n == 0:
        seed_run()

st.set_page_config(
    page_title="A7 Capital | Cobertura de Fundos",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded",
)


def _header():
    col1, col2 = st.columns([3, 1])
    with col1:
        st.markdown(
            """
            <div style='padding: 0.5rem 0;'>
                <h4 style='margin:0; color:#0E9B8E;'>A7 Capital</h4>
                <small style='color:#555;'>Cobertura de Fundos • Carteira de Renda</small>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col2:
        st.caption("v0.1.0 (MVP)")


def main():
    _bootstrap_if_empty()
    _header()

    with st.sidebar:
        st.markdown("### Navegação")
        page = st.radio(
            "Selecione a tela",
            options=["Visão Geral", "Detalhe por Fundo"],
            label_visibility="collapsed",
        )
        st.divider()
        st.markdown("### Dados")
        st.caption(
            "Snapshot inicial alimentado a partir do PDF "
            "**Carteira A7 Renda – Abr/2026**. "
            "Para ingestão continua, rode o loader do Economática "
            "(`python -m src.loaders.economatica data/raw/arquivo.xlsx`)."
        )
        st.divider()
        st.caption(
            "Próximos passos:\n"
            "- Scraping de fatos relevantes na FNET CVM\n"
            "- Ingestão de relatórios gerenciais\n"
            "- Comparativo vs IFIX"
        )

    if page == "Visão Geral":
        overview.render()
    else:
        fundo_detail.render()


if __name__ == "__main__":
    main()
