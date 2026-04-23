"""SQLite schema and connection helpers."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "fundos.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS fundos (
    ticker           TEXT PRIMARY KEY,
    nome             TEXT,
    segmento         TEXT,
    gestora          TEXT,
    peso_carteira    REAL,
    tese_objetivo    TEXT,
    tese_portfolio   TEXT,
    atualizado_em    TEXT
);

CREATE TABLE IF NOT EXISTS indicadores (
    ticker              TEXT,
    data_referencia     TEXT,
    preco               REAL,
    cota_patrimonial    REAL,
    dy_mes              REAL,
    dy_12m              REAL,
    vm_vp               REAL,
    valor_mercado       REAL,
    patrimonio_liquido  REAL,
    liquidez_diaria     REAL,
    PRIMARY KEY (ticker, data_referencia),
    FOREIGN KEY (ticker) REFERENCES fundos(ticker)
);

CREATE TABLE IF NOT EXISTS cotacoes (
    ticker     TEXT,
    data       TEXT,
    abertura   REAL,
    maxima     REAL,
    minima     REAL,
    fechamento REAL,
    volume     REAL,
    PRIMARY KEY (ticker, data),
    FOREIGN KEY (ticker) REFERENCES fundos(ticker)
);

CREATE TABLE IF NOT EXISTS dividendos (
    ticker            TEXT,
    data_pagamento    TEXT,
    cotacao_pagamento REAL,
    provento          REAL,
    PRIMARY KEY (ticker, data_pagamento),
    FOREIGN KEY (ticker) REFERENCES fundos(ticker)
);

CREATE TABLE IF NOT EXISTS retornos_mensais (
    ticker    TEXT,
    mes       TEXT,
    retorno   REAL,
    PRIMARY KEY (ticker, mes),
    FOREIGN KEY (ticker) REFERENCES fundos(ticker)
);

CREATE TABLE IF NOT EXISTS fatos_relevantes (
    ticker   TEXT,
    data     TEXT,
    titulo   TEXT,
    resumo   TEXT,
    url      TEXT,
    PRIMARY KEY (ticker, data, titulo),
    FOREIGN KEY (ticker) REFERENCES fundos(ticker)
);

CREATE INDEX IF NOT EXISTS idx_cotacoes_ticker_data ON cotacoes(ticker, data);
CREATE INDEX IF NOT EXISTS idx_divs_ticker_data    ON dividendos(ticker, data_pagamento);
"""


def ensure_db() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        conn.executescript(SCHEMA)


@contextmanager
def get_conn():
    ensure_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def upsert(conn: sqlite3.Connection, table: str, rows: list[dict]) -> int:
    """Insert-or-replace batch of rows."""
    if not rows:
        return 0
    cols = list(rows[0].keys())
    placeholders = ",".join("?" * len(cols))
    col_list = ",".join(cols)
    sql = f"INSERT OR REPLACE INTO {table} ({col_list}) VALUES ({placeholders})"
    values = [[r.get(c) for c in cols] for r in rows]
    conn.executemany(sql, values)
    return len(values)
