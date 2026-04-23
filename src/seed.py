"""Initial population of the SQLite database.

Loads data extracted from the Carteira A7 Renda - Abr/2026 PDF.
Run once after cloning: python -m src.seed
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from .db import ensure_db, get_conn, upsert

SEED_FILE = Path(__file__).resolve().parent.parent / "data" / "seed_data.json"


def run() -> None:
    ensure_db()
    raw = json.loads(SEED_FILE.read_text(encoding="utf-8"))
    data_ref = raw["_data_referencia"]
    hoje = date.today().isoformat()

    fundos_rows = []
    indicadores_rows = []
    for f in raw["fundos"]:
        fundos_rows.append({
            "ticker":        f["ticker"],
            "nome":          f.get("nome"),
            "segmento":      f.get("segmento"),
            "gestora":       f.get("gestora"),
            "peso_carteira": f.get("peso_carteira"),
            "tese_objetivo": f.get("tese_objetivo"),
            "tese_portfolio":f.get("tese_portfolio"),
            "atualizado_em": hoje,
        })
        indicadores_rows.append({
            "ticker":             f["ticker"],
            "data_referencia":    data_ref,
            "preco":              f.get("preco"),
            "cota_patrimonial":   f.get("cota_patrimonial"),
            "dy_mes":             f.get("dy_mes"),
            "dy_12m":             f.get("dy_12m"),
            "vm_vp":              f.get("vm_vp"),
            "valor_mercado":      f.get("valor_mercado"),
            "patrimonio_liquido": f.get("patrimonio_liquido"),
            "liquidez_diaria":    f.get("liquidez_diaria"),
        })

    dividendos_rows = raw["dividendos"]

    with get_conn() as conn:
        n1 = upsert(conn, "fundos", fundos_rows)
        n2 = upsert(conn, "indicadores", indicadores_rows)
        n3 = upsert(conn, "dividendos", dividendos_rows)

    print(f"Seed concluido: {n1} fundos, {n2} indicadores, {n3} dividendos.")


if __name__ == "__main__":
    run()
