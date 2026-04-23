"""Pagina de detalhe por ticker."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from ..repo import (cotacoes, dividendos, fatos_relevantes, fundo,
                    indicadores_atuais, listar_fundos)

A7_GREEN = "#0E9B8E"
A7_DARK = "#1A2B29"
A7_ACCENT = "#F2A71B"


def _fmt_pct(v):
    return f"{v*100:,.2f}%".replace(",", "X").replace(".", ",").replace("X", ".") if pd.notna(v) else "-"


def _fmt_brl(v):
    if pd.isna(v): return "-"
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _fmt_big(v):
    if pd.isna(v): return "-"
    if v >= 1e9: return f"R$ {v/1e9:,.2f} bi".replace(".", ",")
    if v >= 1e6: return f"R$ {v/1e6:,.2f} mi".replace(".", ",")
    return _fmt_brl(v)


def render():
    st.title("Detalhe por Fundo")

    fundos_df = listar_fundos()
    if fundos_df.empty:
        st.warning("Banco vazio. Rode `python -m src.seed` primeiro.")
        return

    ticker = st.selectbox(
        "Selecione o ticker",
        fundos_df["ticker"].tolist(),
        index=0,
        help="Os 10 fundos da Carteira de Renda A7",
    )

    f = fundo(ticker)
    ind = indicadores_atuais(ticker) or {}

    # Cabecalho
    h1, h2, h3 = st.columns([2, 1, 1])
    with h1:
        st.markdown(f"### {ticker} — {f.get('nome', '')}")
        st.caption(f"**{f.get('segmento', '')}** • Gestora: **{f.get('gestora', '')}** • Peso na Carteira A7: {_fmt_pct(f.get('peso_carteira'))}")
    with h2:
        st.metric("Preço", _fmt_brl(ind.get("preco")))
    with h3:
        st.metric("DY 12M", _fmt_pct(ind.get("dy_12m")))

    # KPIs
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Cota Patrimonial", _fmt_brl(ind.get("cota_patrimonial")))
    k2.metric("VM/VP", f"{ind.get('vm_vp'):,.2f}".replace(".", ",") if ind.get("vm_vp") else "-")
    k3.metric("DY mês", _fmt_pct(ind.get("dy_mes")))
    k4.metric("Valor de Mercado", _fmt_big(ind.get("valor_mercado")))
    k5.metric("Liquidez diária", _fmt_big(ind.get("liquidez_diaria")))

    st.divider()

    # Tese
    st.subheader("Tese de Investimento")
    tese_col1, tese_col2 = st.columns(2)
    with tese_col1:
        st.markdown("**Objetivo**")
        st.write(f.get("tese_objetivo") or "_Sem informação_")
    with tese_col2:
        st.markdown("**Portfólio**")
        st.write(f.get("tese_portfolio") or "_Sem informação_")

    st.divider()

    # Cotacao historica
    st.subheader("Cotação histórica")
    cot = cotacoes(ticker)
    if cot.empty:
        # Fallback: usar cotacoes dos pagamentos de dividendos para ter um recorte
        divs = dividendos(ticker)
        if not divs.empty and divs["cotacao_pagamento"].notna().any():
            plot_df = divs.rename(columns={"data_pagamento": "data", "cotacao_pagamento": "fechamento"})[
                ["data", "fechamento"]
            ].dropna()
            fig = go.Figure(go.Scatter(
                x=plot_df["data"], y=plot_df["fechamento"],
                mode="lines+markers", line=dict(color=A7_GREEN, width=2),
                marker=dict(size=8),
                name="Cotação no pagamento",
            ))
            fig.update_layout(height=340, margin=dict(t=10, b=10, l=10, r=10),
                              yaxis_title="R$", xaxis_title=None)
            st.plotly_chart(fig, use_container_width=True)
            st.caption("_Série limitada: usando cotações de datas de pagamento. Carregue o export do Economática em `data/raw/` e rode o loader para obter histórico diário completo._")
        else:
            st.info("Sem histórico de cotações cadastrado. Rode o loader do Economática.")
    else:
        fig = go.Figure(go.Scatter(
            x=cot["data"], y=cot["fechamento"],
            mode="lines", line=dict(color=A7_GREEN, width=2),
        ))
        fig.update_layout(height=360, margin=dict(t=10, b=10, l=10, r=10),
                          yaxis_title="R$", xaxis_title=None)
        st.plotly_chart(fig, use_container_width=True)

    # Dividendos
    st.subheader("Dividendos (últimos pagamentos)")
    divs = dividendos(ticker)
    if divs.empty:
        st.info("Sem dividendos cadastrados para este ticker.")
    else:
        dcol1, dcol2 = st.columns([3, 2])
        with dcol1:
            fig = go.Figure(go.Bar(
                x=divs["data_pagamento"], y=divs["provento"],
                marker=dict(color=A7_GREEN),
                text=[f"R$ {v:,.2f}".replace(".", ",") for v in divs["provento"]],
                textposition="outside",
            ))
            fig.update_layout(height=320, margin=dict(t=10, b=10, l=10, r=10),
                              yaxis_title="Provento (R$)", xaxis_title=None)
            st.plotly_chart(fig, use_container_width=True)
        with dcol2:
            disp = divs.sort_values("data_pagamento", ascending=False).copy()
            disp["Pagamento"] = disp["data_pagamento"].dt.strftime("%b/%y")
            disp["Cotação"]   = disp["cotacao_pagamento"].map(_fmt_brl)
            disp["Provento"]  = disp["provento"].map(_fmt_brl)
            st.dataframe(
                disp[["Pagamento", "Cotação", "Provento"]].reset_index(drop=True),
                hide_index=True, use_container_width=True,
            )

    st.divider()

    # Fatos relevantes (vazio por enquanto - sera preenchido quando integrarmos FNET)
    st.subheader("Fatos Relevantes")
    fr = fatos_relevantes(ticker)
    if fr.empty:
        st.info("Ainda não ingerimos fatos relevantes para este ticker. Próximo passo: scraper da FNET CVM.")
    else:
        for _, row in fr.iterrows():
            with st.expander(f"{row['data']} — {row['titulo']}"):
                st.write(row["resumo"])
                if row.get("url"):
                    st.markdown(f"[Abrir fonte]({row['url']})")
