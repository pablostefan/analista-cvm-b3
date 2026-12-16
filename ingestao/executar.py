"""Roda a ingestão completa do marco 1 e grava a medição em dados/medicao_marco1.json.

Uso: python -m ingestao.executar [--limpo]
  --limpo  apaga banco e cache antes (carga fria: mede também o download)

Ao final faz uma verificação de ponta a ponta: rentabilidade de um fundo e comparação com
o CDI no mesmo período, usando só as funções de mcp_server/calculos.py.
"""
import json
import shutil
import sys
import time
from datetime import date, datetime, timezone
from pathlib import Path

from ingestao.baixar_cdi import carregar_cdi
from ingestao.carregar_companhias import AMOSTRA, carregar_companhias
from ingestao.carregar_fundos import carregar_fundos
from ingestao.cotahist import carregar_cotacoes
from ingestao.db import abrir
from mcp_server import calculos

DADOS = Path("dados")


def verificar(con) -> dict:
    """Retorno e % do CDI de um fundo entre a primeira e a última cota carregadas."""
    cnpj, nome = con.execute(
        "SELECT f.cnpj, f.nome FROM fundo f ORDER BY f.patrimonio_liquido DESC LIMIT 1").fetchone()
    (d0, c0), (d1, c1) = (con.execute(
        f"SELECT data, valor_cota FROM cota WHERE cnpj=? ORDER BY data {o} LIMIT 1", (cnpj,)).fetchone()
        for o in ("ASC", "DESC"))
    # Rentabilidade entre d0 e d1: a cota de d0 já embute o CDI de d0, então o CDI acumulado
    # do período vai do dia seguinte a d0 até d1.
    taxas = [t for (t,) in con.execute("SELECT taxa_diaria FROM cdi WHERE data > ? AND data <= ?", (d0, d1))]
    ret, cdi = calculos.rentabilidade(c0, c1), calculos.cdi_acumulado(taxas)
    return {"fundo": nome, "cnpj": cnpj, "de": d0, "ate": d1, "retorno": round(ret, 6),
            "cdi": round(cdi, 6), "percentual_do_cdi": round(calculos.percentual_do_cdi(ret, cdi), 4)}


def main(limpo: bool = False) -> dict:
    if limpo:
        shutil.rmtree(DADOS, ignore_errors=True)
    inicio = time.perf_counter()
    con = abrir(DADOS / "analista.db")
    stats: dict = {"executado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                   "carga_fria": limpo}
    stats.update(carregar_fundos(con))
    stats.update(carregar_cdi(con, date.fromisoformat(stats["janela"][0])))
    stats.update(carregar_companhias(con))
    stats.update(carregar_cotacoes(con, [t for t, *_ in AMOSTRA], [2026]))
    stats["total_segundos"] = round(time.perf_counter() - inicio, 1)
    stats["tamanho_banco_mb"] = round((DADOS / "analista.db").stat().st_size / 1e6, 1)
    stats["tamanho_cache_mb"] = round(sum(f.stat().st_size for f in (DADOS / "brutos").glob("*")) / 1e6, 1)
    stats["tabelas"] = {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in
                        ("fundo", "cota", "cdi", "companhia", "ticker", "demonstracao", "cotacao", "documento")}
    stats["verificacao"] = verificar(con)
    (DADOS / "medicao_marco1.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2))
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    return stats


if __name__ == "__main__":
    main("--limpo" in sys.argv)
