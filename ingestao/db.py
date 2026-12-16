"""Esquema do banco local (SQLite). Dados brutos ficam fora do repositório (pasta dados/).

Toda tabela de dado carrega a coluna `fonte` (arquivo ou endereço de origem), porque
o agente só pode afirmar o que consegue citar.
"""
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS fundo (
    cnpj TEXT PRIMARY KEY,       -- formato 00.000.000/0000-00
    nome TEXT NOT NULL,
    classe TEXT,                 -- Renda Fixa, Multimercado, ...
    situacao TEXT,
    gestor TEXT,
    patrimonio_liquido REAL,
    data_patrimonio_liquido TEXT,
    fonte TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS cota (
    cnpj TEXT NOT NULL,
    data TEXT NOT NULL,          -- ISO 8601
    valor_cota REAL NOT NULL,
    patrimonio_liquido REAL,
    fonte TEXT NOT NULL,
    PRIMARY KEY (cnpj, data)
);
CREATE TABLE IF NOT EXISTS cdi (
    data TEXT PRIMARY KEY,
    taxa_diaria REAL NOT NULL,   -- fração, ex.: 0.00055
    fonte TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS companhia (
    cd_cvm INTEGER PRIMARY KEY,
    cnpj TEXT NOT NULL,
    nome TEXT NOT NULL,
    setor TEXT,
    situacao TEXT,
    fonte TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS ticker (
    codneg TEXT PRIMARY KEY,     -- ex.: PETR4
    cd_cvm INTEGER NOT NULL REFERENCES companhia(cd_cvm)
);
CREATE TABLE IF NOT EXISTS demonstracao (
    cd_cvm INTEGER NOT NULL,
    dt_refer TEXT NOT NULL,      -- fim do exercício da DFP
    demonstracao TEXT NOT NULL,  -- DRE, BPA ou BPP (consolidado)
    ordem_exerc TEXT NOT NULL,   -- ÚLTIMO ou PENÚLTIMO
    dt_fim_exerc TEXT NOT NULL,
    cd_conta TEXT NOT NULL,
    ds_conta TEXT NOT NULL,
    valor REAL,                  -- em reais (escala já aplicada)
    fonte TEXT NOT NULL,
    PRIMARY KEY (cd_cvm, dt_refer, demonstracao, ordem_exerc, cd_conta)
);
CREATE TABLE IF NOT EXISTS cotacao (
    codneg TEXT NOT NULL,
    data TEXT NOT NULL,
    abertura REAL, maxima REAL, minima REAL, fechamento REAL,
    negocios INTEGER, quantidade INTEGER, volume REAL,
    fonte TEXT NOT NULL,
    PRIMARY KEY (codneg, data)
);
CREATE TABLE IF NOT EXISTS documento (
    protocolo TEXT PRIMARY KEY,  -- Protocolo_Entrega do IPE
    cd_cvm INTEGER NOT NULL,
    categoria TEXT,              -- Fato Relevante, Comunicado ao Mercado, ...
    tipo TEXT,
    assunto TEXT,
    data_referencia TEXT,
    data_entrega TEXT,
    link TEXT NOT NULL,
    fonte TEXT NOT NULL
);
"""


def abrir(caminho: str | Path = "dados/analista.db") -> sqlite3.Connection:
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(caminho)
    con.executescript(SCHEMA)
    return con
