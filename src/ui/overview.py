"""Pagina Visao Geral: portfolio completo."""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from ..repo import indicadores_consolidados

A7_GREEN = "#0E9B8E"
A7_DARK = "#1A2B29"
A7_ACCENT = "#F2A71B"
PALETTE = ["#0E9B8E", "#1A2B29", "#F2A71B", "#5BC0BE", "#3A506B", "#D8A47F",
           "#6FCF97", "#E57373", "#4A6FA5", "#9B59B6"]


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
    st.title("Carteira de Renda A7 — Visão Geral")
    st.caption("Snapshot mais recente por ticker. Fonte: Economática + seed PDF Abr/2026.")

    df = indicadores_consolidados()
    if df.empty:
        st.warning("Banco vazio. Rode `python -m src.seed` antes de abrir o dashboard.")
        return

    # KPIs topo
    dy_medio = df["dy_12m"].mean()
    vm_vp_medio = df["vm_vp"].mean()
    vm_total = df["valor_mercado"].sum()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Fundos cobertos", f"{len(df)}")
    c2.metric("DY 12M médio", _fmt_pct(dy_medio))
    c3.metric("VM/VP médio", f"{vm_vp_medio:,.2f}".replace(".", ","))
    c4.metric("VM agregado", _fmt_big(vm_total))

    st.divider()

    # Tabela principal
    st.subheader("Resumo por ativo")
    tabela = df.copy()
    tabela["DY mês"]    = tabela["dy_mes"].map(_fmt_pct)
    tabela["DY 12M"]    = tabela["dy_12m"].map(_fmt_pct)
    tabela["Preço"]     = tabela["preco"].map(_fmt_brl)
    tabela["Cota Pat."] = tabela["cota_patrimonial"].map(_fmt_brl)
    tabela["VM"]        = tabela["valor_mercado"].map(_fmt_big)
    tabela["VM/VP"]     = tabela["vm_vp"].map(lambda v: f"{v:,.2f}".replace(".", ",") if pd.notna(v) else "-")
    tabela["Peso"]      = tabela["peso_carteira"].map(_fmt_pct)

    st.dataframe(
        tabela[["ticker", "segmento", "gestora", "Peso", "Preço", "Cota Pat.", "DY mês", "DY 12M", "VM/VP", "VM"]],
        hide_index=True,
        use_container_width=True,
    )

    st.divider()

    # Graficos
    g1, g2 = st.columns(2)
    with g1:
        st.subheader("Alocação por segmento")
        seg = df.groupby("segmento", as_index=False)["peso_carteira"].sum()
        fig = px.pie(seg, values="peso_carteira", names="segmento",
                     color_discrete_sequence=PALETTE, hole=0.45)
        fig.update_traces(textposition="outside", textinfo="label+percent")
        fig.update_layout(showlegend=False, height=380, margin=dict(t=10, b=10, l=10, r=10))
        st.plotly_chart(fig, use_container_width=True)

    with g2:
        st.subheader("DY 12M por ticker")
        d = df.sort_values("dy_12m", ascending=True)
        fig = go.Figure(go.Bar(
            x=d["dy_12m"] * 100, y=d["ticker"],
            orientation="h",
            marker=dict(color=A7_GREEN),
            text=[f"{v*100:.2f}%" for v in d["dy_12m"]],
            textposition="outside",
        ))
        fig.update_layout(height=380, margin=dict(t=10, b=10, l=10, r=10),
                          xaxis_title="DY 12M (%)", yaxis_title=None)
        st.plotly_chart(fig, use_container_width=True)

    st.divider()
    st.subheader("VM/VP - Desconto vs Valor Patrimonial")
    dd = df.sort_values("vm_vp", ascending=True)
    colors = [A7_GREEN if v >= 1 else A7_ACCENT for v in dd["vm_vp"]]
    fig = go.Figure(go.Bar(
        x=dd["ticker"], y=dd["vm_vp"],
        marker=dict(color=colors),
        text=[f"{v:.2f}".replace(".", ",") for v in dd["vm_vp"]],
        textposition="outside",
    ))
    fig.add_hline(y=1.0, line_dash="dash", line_color=A7_DARK,
                  annotation_text="Valor patrimonial", annotation_position="top right")
    fig.update_layout(height=360, margin=dict(t=10, b=10, l=10, r=10),
                      yaxis_title="VM/VP")
    st.plotly_chart(fig, use_container_width=True)
