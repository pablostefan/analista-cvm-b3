"""Parser do arquivo COTAHIST da B3 (séries históricas de cotações, largura fixa).

Layout oficial: SeriesHistoricas_Layout.pdf, no site da B3. Cada linha tem 245 caracteres;
o tipo de registro (posições 1-2) vale 00 no cabeçalho, 01 na cotação e 99 no rodapé.
Preços vêm como inteiros com 2 casas decimais implícitas (13 dígitos).
Uso: python -m ingestao.cotahist   (carrega as cotações da amostra de companhias)
"""
import io
import time
import zipfile
from pathlib import Path
from typing import Iterable, Iterator

from ingestao.comum import baixar
from ingestao.db import abrir

URL_ANUAL = "https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A{ano}.ZIP"
MERCADO_A_VISTA = "010"


def _preco(texto: str) -> float:
    return int(texto) / 100


def parse_linha(linha: str) -> dict | None:
    """Converte uma linha tipo 01 em dicionário; devolve None para cabeçalho e rodapé."""
    if not linha.startswith("01"):
        return None
    d = linha[2:10]
    return {
        "data": f"{d[:4]}-{d[4:6]}-{d[6:]}",
        "codbdi": linha[10:12], "codneg": linha[12:24].strip(), "tpmerc": linha[24:27],
        "nome_resumido": linha[27:39].strip(), "especificacao": linha[39:49].strip(),
        "abertura": _preco(linha[56:69]), "maxima": _preco(linha[69:82]),
        "minima": _preco(linha[82:95]), "fechamento": _preco(linha[108:121]),
        "negocios": int(linha[147:152]), "quantidade": int(linha[152:170]),
        "volume": _preco(linha[170:188]), "isin": linha[230:242].strip(),
    }


def ler_cotahist(zip_cotahist: Path) -> Iterator[dict]:
    with zipfile.ZipFile(zip_cotahist) as z:
        with z.open(z.namelist()[0]) as bruto:
            for linha in io.TextIOWrapper(bruto, encoding="latin-1"):
                if (reg := parse_linha(linha)) is not None:
                    yield reg


def carregar_cotacoes(con, tickers: Iterable[str], anos: Iterable[int]) -> dict:
    """Grava no banco as cotações do mercado à vista dos `tickers` nos `anos` dados."""
    t0 = time.perf_counter()
    tickers, n, lidas = set(tickers), 0, 0
    for ano in anos:
        arquivo = baixar(URL_ANUAL.format(ano=ano))
        lote = []
        for r in ler_cotahist(arquivo):
            lidas += 1
            if r["tpmerc"] == MERCADO_A_VISTA and r["codneg"] in tickers:
                lote.append((r["codneg"], r["data"], r["abertura"], r["maxima"], r["minima"],
                             r["fechamento"], r["negocios"], r["quantidade"], r["volume"],
                             f"B3, {arquivo.name}"))
        con.executemany("INSERT OR REPLACE INTO cotacao VALUES (?,?,?,?,?,?,?,?,?,?)", lote)
        n += len(lote)
    con.commit()
    return {"cotacoes_linhas": n, "cotahist_linhas_lidas": lidas,
            "cotacoes_segundos": round(time.perf_counter() - t0, 1)}


if __name__ == "__main__":
    from ingestao.carregar_companhias import AMOSTRA
    print(carregar_cotacoes(abrir(), [t for t, *_ in AMOSTRA], [2026]))
