"""Read queries reused by the UI."""
from __future__ import annotations

import pandas as pd

from .db import get_conn


def listar_fundos() -> pd.DataFrame:
    with get_conn() as conn:
        return pd.read_sql_query("SELECT * FROM fundos ORDER BY ticker", conn)


def fundo(ticker: str) -> dict | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM fundos WHERE ticker = ?", (ticker,)).fetchone()
    return dict(row) if row else None


def indicadores_atuais(ticker: str) -> dict | None:
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT * FROM indicadores
            WHERE ticker = ?
            ORDER BY data_referencia DESC LIMIT 1
            """,
            (ticker,),
        ).fetchone()
    return dict(row) if row else None


def indicadores_consolidados() -> pd.DataFrame:
    """Latest snapshot row per ticker for the overview table."""
    with get_conn() as conn:
        return pd.read_sql_query(
            """
            SELECT f.ticker, f.segmento, f.gestora, f.peso_carteira,
                   i.preco, i.cota_patrimonial, i.dy_mes, i.dy_12m,
                   i.vm_vp, i.valor_mercado, i.patrimonio_liquido, i.liquidez_diaria
            FROM fundos f
            LEFT JOIN indicadores i
              ON i.ticker = f.ticker
              AND i.data_referencia = (
                SELECT MAX(data_referencia) FROM indicadores WHERE ticker = f.ticker
              )
            ORDER BY f.ticker
            """,
            conn,
        )


def dividendos(ticker: str) -> pd.DataFrame:
    with get_conn() as conn:
        df = pd.read_sql_query(
            """
            SELECT data_pagamento, cotacao_pagamento, provento
            FROM dividendos WHERE ticker = ?
            ORDER BY data_pagamento
            """,
            conn,
            params=(ticker,),
        )
    if not df.empty:
        df["data_pagamento"] = pd.to_datetime(df["data_pagamento"])
    return df


def cotacoes(ticker: str) -> pd.DataFrame:
    with get_conn() as conn:
        df = pd.read_sql_query(
            "SELECT data, fechamento, volume FROM cotacoes WHERE ticker = ? ORDER BY data",
            conn,
            params=(ticker,),
        )
    if not df.empty:
        df["data"] = pd.to_datetime(df["data"])
    return df


def retornos_mensais(ticker: str) -> pd.DataFrame:
    with get_conn() as conn:
        df = pd.read_sql_query(
            "SELECT mes, retorno FROM retornos_mensais WHERE ticker = ? ORDER BY mes",
            conn,
            params=(ticker,),
        )
    if not df.empty:
        df["mes"] = pd.to_datetime(df["mes"])
    return df


def fatos_relevantes(ticker: str) -> pd.DataFrame:
    with get_conn() as conn:
        df = pd.read_sql_query(
            "SELECT data, titulo, resumo, url FROM fatos_relevantes WHERE ticker = ? ORDER BY data DESC",
            conn,
            params=(ticker,),
        )
    return df
