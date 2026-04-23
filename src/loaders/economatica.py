"""Loader para exports do Economatica.

Suporta os formatos mais comuns de exportacao:
- Cotacoes historicas (long: ticker, data, fechamento, volume)
- Cotacoes historicas (wide: data como indice, tickers como colunas)
- Dividendos (ticker, data pagamento, provento)

Uso:
    python -m src.loaders.economatica data/raw/cotacoes.xlsx --tipo cotacoes
    python -m src.loaders.economatica data/raw/dividendos.xlsx --tipo dividendos
    python -m src.loaders.economatica data/raw/indicadores.xlsx --tipo indicadores

Se voce enviar um export de exemplo, eu ajusto este parser para o formato exato.
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

from ..db import ensure_db, get_conn, upsert

# Aliases de colunas comuns no Economatica (pt-br e en-us).
COL_ALIASES = {
    "ticker":      ["ticker", "codigo", "código", "papel", "ativo", "simbolo", "símbolo"],
    "data":        ["data", "date", "dt", "dt_ref", "data_ref"],
    "fechamento":  ["fechamento", "close", "fech", "preco_fechamento", "preço", "preco"],
    "abertura":    ["abertura", "open", "abert"],
    "maxima":      ["maxima", "máxima", "max", "high"],
    "minima":      ["minima", "mínima", "min", "low"],
    "volume":      ["volume", "vol", "vol_fin", "volume_financeiro"],
    "provento":    ["provento", "valor_provento", "dividendo", "rendimento"],
    "data_pagamento": ["data_pagamento", "data_pgto", "pgto", "dt_pgto", "data_pag"],
    "cotacao_pagamento": ["cotacao", "cotação", "cotacao_pgto", "cot_pgto"],
    "dy_12m":      ["dy_12m", "dy 12m", "dy_12", "dividend_yield_12m"],
    "preco":       ["preco", "preço", "ultimo", "último", "cotacao"],
    "vm_vp":       ["vm_vp", "p_vp", "pvp", "p/vp"],
    "patrimonio_liquido": ["pl", "patrimonio_liquido", "patrimônio_líquido"],
    "valor_mercado": ["valor_mercado", "vm", "market_cap"],
}


def _norm(s: str) -> str:
    return str(s).strip().lower().replace("  ", " ")


def _find_col(df: pd.DataFrame, key: str) -> str | None:
    cols_norm = {_norm(c): c for c in df.columns}
    for alias in COL_ALIASES.get(key, []):
        if alias in cols_norm:
            return cols_norm[alias]
    return None


def _read(path: Path) -> pd.DataFrame | dict[str, pd.DataFrame]:
    if path.suffix.lower() in {".csv", ".tsv"}:
        sep = "\t" if path.suffix.lower() == ".tsv" else None
        return pd.read_csv(path, sep=sep, decimal=",", thousands=".")
    return pd.read_excel(path, sheet_name=None)


def load_cotacoes(path: Path) -> int:
    """Tenta detectar formato long ou wide."""
    sheets = _read(path)
    if isinstance(sheets, pd.DataFrame):
        sheets = {"_": sheets}

    rows: list[dict] = []
    for name, df in sheets.items():
        if df.empty:
            continue

        ticker_col = _find_col(df, "ticker")
        data_col   = _find_col(df, "data")
        close_col  = _find_col(df, "fechamento")

        if ticker_col and data_col and close_col:
            # Formato long
            sub = df.rename(columns={
                ticker_col: "ticker",
                data_col:   "data",
                close_col:  "fechamento",
            })
            abert = _find_col(df, "abertura")
            maxc  = _find_col(df, "maxima")
            minc  = _find_col(df, "minima")
            vol   = _find_col(df, "volume")
            for c, k in [(abert, "abertura"), (maxc, "maxima"), (minc, "minima"), (vol, "volume")]:
                if c:
                    sub[k] = df[c]
            sub["data"] = pd.to_datetime(sub["data"], dayfirst=True, errors="coerce")
            sub = sub.dropna(subset=["data", "ticker", "fechamento"])
            for _, r in sub.iterrows():
                rows.append({
                    "ticker":     str(r["ticker"]).strip().upper(),
                    "data":       r["data"].date().isoformat(),
                    "fechamento": float(r["fechamento"]),
                    "abertura":   float(r["abertura"]) if "abertura" in r and pd.notna(r["abertura"]) else None,
                    "maxima":     float(r["maxima"])   if "maxima"   in r and pd.notna(r["maxima"])   else None,
                    "minima":     float(r["minima"])   if "minima"   in r and pd.notna(r["minima"])   else None,
                    "volume":     float(r["volume"])   if "volume"   in r and pd.notna(r["volume"])   else None,
                })
        elif data_col:
            # Formato wide: data como primeira coluna, tickers como demais
            sub = df.copy()
            sub[data_col] = pd.to_datetime(sub[data_col], dayfirst=True, errors="coerce")
            sub = sub.dropna(subset=[data_col])
            ticker_cols = [c for c in sub.columns if c != data_col]
            for _, r in sub.iterrows():
                dt = r[data_col].date().isoformat()
                for t in ticker_cols:
                    v = r[t]
                    if pd.isna(v):
                        continue
                    rows.append({
                        "ticker":     str(t).strip().upper(),
                        "data":       dt,
                        "fechamento": float(v),
                        "abertura": None, "maxima": None, "minima": None, "volume": None,
                    })
        else:
            print(f"[aviso] sheet '{name}' ignorada: nao consegui detectar colunas ticker/data/fechamento")

    ensure_db()
    with get_conn() as conn:
        n = upsert(conn, "cotacoes", rows)
    return n


def load_dividendos(path: Path) -> int:
    sheets = _read(path)
    if isinstance(sheets, pd.DataFrame):
        sheets = {"_": sheets}

    rows: list[dict] = []
    for name, df in sheets.items():
        if df.empty:
            continue
        ticker_col = _find_col(df, "ticker")
        data_col   = _find_col(df, "data_pagamento") or _find_col(df, "data")
        prov_col   = _find_col(df, "provento")
        cot_col    = _find_col(df, "cotacao_pagamento")

        if not (ticker_col and data_col and prov_col):
            print(f"[aviso] sheet '{name}' ignorada para dividendos (colunas nao detectadas)")
            continue

        sub = df.rename(columns={
            ticker_col: "ticker", data_col: "data_pagamento", prov_col: "provento"
        })
        if cot_col:
            sub["cotacao_pagamento"] = df[cot_col]
        sub["data_pagamento"] = pd.to_datetime(sub["data_pagamento"], dayfirst=True, errors="coerce")
        sub = sub.dropna(subset=["data_pagamento", "ticker", "provento"])
        for _, r in sub.iterrows():
            rows.append({
                "ticker":            str(r["ticker"]).strip().upper(),
                "data_pagamento":    r["data_pagamento"].date().isoformat(),
                "provento":          float(r["provento"]),
                "cotacao_pagamento": float(r["cotacao_pagamento"]) if "cotacao_pagamento" in r and pd.notna(r["cotacao_pagamento"]) else None,
            })

    ensure_db()
    with get_conn() as conn:
        n = upsert(conn, "dividendos", rows)
    return n


def load_indicadores(path: Path) -> int:
    """Snapshot fundamentalista (preco, cota patrimonial, DY, etc.)."""
    sheets = _read(path)
    if isinstance(sheets, pd.DataFrame):
        sheets = {"_": sheets}

    rows: list[dict] = []
    data_ref = datetime.today().date().isoformat()
    for name, df in sheets.items():
        if df.empty:
            continue
        tc = _find_col(df, "ticker")
        if not tc:
            print(f"[aviso] sheet '{name}' ignorada para indicadores (sem ticker)")
            continue
        mapping = {
            "preco":              _find_col(df, "preco"),
            "dy_12m":             _find_col(df, "dy_12m"),
            "vm_vp":              _find_col(df, "vm_vp"),
            "valor_mercado":      _find_col(df, "valor_mercado"),
            "patrimonio_liquido": _find_col(df, "patrimonio_liquido"),
        }
        for _, r in df.iterrows():
            ticker = str(r[tc]).strip().upper()
            if not ticker or ticker == "NAN":
                continue
            row = {"ticker": ticker, "data_referencia": data_ref}
            for k, c in mapping.items():
                if c and pd.notna(r[c]):
                    row[k] = float(r[c])
            rows.append(row)

    ensure_db()
    with get_conn() as conn:
        n = upsert(conn, "indicadores", rows)
    return n


def main():
    parser = argparse.ArgumentParser(description="Loader Economatica")
    parser.add_argument("arquivo", help="Caminho para o export")
    parser.add_argument("--tipo", choices=["cotacoes", "dividendos", "indicadores"],
                        default="cotacoes", help="Tipo de dado no export")
    args = parser.parse_args()

    path = Path(args.arquivo).resolve()
    if not path.exists():
        print(f"Arquivo nao encontrado: {path}")
        sys.exit(1)

    if args.tipo == "cotacoes":
        n = load_cotacoes(path)
    elif args.tipo == "dividendos":
        n = load_dividendos(path)
    else:
        n = load_indicadores(path)

    print(f"OK: {n} linhas carregadas de {path.name} ({args.tipo}).")


if __name__ == "__main__":
    main()
