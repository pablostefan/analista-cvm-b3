"""Esquema do banco local (SQLite). Dados brutos ficam fora do repositório (pasta dados/)."""
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS fundo (
    cnpj TEXT PRIMARY KEY,
    nome TEXT NOT NULL,
    classe TEXT,
    situacao TEXT,
    fonte TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS cota (
    cnpj TEXT NOT NULL,
    data TEXT NOT NULL,          -- ISO 8601
    valor_cota REAL NOT NULL,
    fonte TEXT NOT NULL,
    PRIMARY KEY (cnpj, data)
);
CREATE TABLE IF NOT EXISTS cdi (
    data TEXT PRIMARY KEY,
    taxa_diaria REAL NOT NULL,   -- fração, ex.: 0.00055
    fonte TEXT NOT NULL
);
"""


def abrir(caminho: str | Path = "dados/analista.db") -> sqlite3.Connection:
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(caminho)
    con.executescript(SCHEMA)
    return con
