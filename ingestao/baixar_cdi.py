"""CDI diário pela API SGS do Banco Central (série 12, taxa em % ao dia).

A API recusa janelas maiores que 10 anos (HTTP 406), então a busca é dividida em blocos.
Uso: python -m ingestao.baixar_cdi 2025-01-01   (carrega do dia dado até hoje)
"""
import json
import sys
import time
import urllib.request
from datetime import date, datetime, timedelta

from ingestao.comum import _AGENTE
from ingestao.db import abrir

URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados?formato=json&dataInicial={ini}&dataFinal={fim}"
FONTE = "Banco Central, SGS série 12 (CDI diário)"


def parse_sgs(registros: list[dict]) -> list[tuple[str, float]]:
    """Converte [{'data': 'DD/MM/AAAA', 'valor': '0.055131'}] em (data ISO, fração diária)."""
    return [
        (datetime.strptime(r["data"], "%d/%m/%Y").date().isoformat(), float(r["valor"]) / 100)
        for r in registros
    ]


def blocos(ini: date, fim: date, anos: int = 9) -> list[tuple[date, date]]:
    """Divide [ini, fim] em janelas de até `anos` anos (limite da API é 10)."""
    saida, atual = [], ini
    while atual <= fim:
        fim_bloco = min(fim, atual.replace(year=atual.year + anos) - timedelta(days=1))
        saida.append((atual, fim_bloco))
        atual = fim_bloco + timedelta(days=1)
    return saida


def buscar_cdi(ini: date, fim: date) -> list[tuple[str, float]]:
    linhas = []
    for a, b in blocos(ini, fim):
        url = URL.format(ini=a.strftime("%d/%m/%Y"), fim=b.strftime("%d/%m/%Y"))
        req = urllib.request.Request(url, headers={"User-Agent": _AGENTE})
        with urllib.request.urlopen(req, timeout=60) as r:
            linhas += parse_sgs(json.load(r))
    return linhas


def carregar_cdi(con, ini: date, fim: date | None = None) -> dict:
    t0 = time.perf_counter()
    linhas = buscar_cdi(ini, fim or date.today())
    con.executemany(
        "INSERT OR REPLACE INTO cdi (data, taxa_diaria, fonte) VALUES (?, ?, ?)",
        [(d, t, FONTE) for d, t in linhas],
    )
    con.commit()
    return {"cdi_linhas": len(linhas), "cdi_primeira": linhas[0][0], "cdi_ultima": linhas[-1][0],
            "cdi_segundos": round(time.perf_counter() - t0, 2)}


if __name__ == "__main__":
    inicio = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else date.today() - timedelta(days=730)
    print(carregar_cdi(abrir(), inicio))
