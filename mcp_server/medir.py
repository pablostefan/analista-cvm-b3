"""Chama cada ferramenta pelo servidor MCP em stdio (cliente do SDK) e mede a latência.

Uso: python -m mcp_server.medir [repeticoes]   (grava dados/medicao_marco2.json)
As mesmas chamadas servem ao teste de ponta a ponta (`tests/test_e2e_stdio.py`).
"""
import json
import os
import sqlite3
import statistics
import sys
import time
from pathlib import Path

import anyio
from mcp import Client, StdioServerParameters

RAIZ = Path(__file__).resolve().parent.parent
BANCO = RAIZ / "dados" / "analista.db"


def chamadas_exemplo(db: Path) -> list[tuple[str, dict]]:
    """Uma chamada válida por ferramenta, montada com o que existe no banco real."""
    con = sqlite3.connect(f"{db.resolve().as_uri()}?mode=ro", uri=True)
    cnpj = con.execute("SELECT cnpj FROM fundo ORDER BY patrimonio_liquido DESC LIMIT 1").fetchone()[0]
    ini, fim = con.execute("SELECT MIN(data), MAX(data) FROM cota WHERE cnpj=?", (cnpj,)).fetchone()
    ticker = con.execute("SELECT codneg FROM ticker ORDER BY codneg LIMIT 1").fetchone()[0]
    con.close()
    return [("buscar_fundo", {"consulta": cnpj}),
            ("rentabilidade_periodo", {"cnpj": cnpj, "data_inicio": ini, "data_fim": fim}),
            ("comparar_com_cdi", {"cnpj": cnpj, "data_inicio": ini, "data_fim": fim}),
            ("dados_companhia", {"identificador": ticker}),
            ("buscar_documento", {"identificador": ticker, "data_inicio": "2026-01-01", "data_fim": "2026-12-31"})]


def parametros(db: Path) -> StdioServerParameters:
    """Sobe `python -m mcp_server.servidor` apontando para `db`."""
    return StdioServerParameters(command=sys.executable, args=["-m", "mcp_server.servidor"], cwd=str(RAIZ),
                                 env={**os.environ, "ANALISTA_DB": str(db.resolve())})


async def medir(db: Path = BANCO, repeticoes: int = 20) -> dict:
    chamadas = chamadas_exemplo(db)
    saida: dict = {"repeticoes": repeticoes, "ferramentas": {}}
    t0 = time.perf_counter()
    async with Client(parametros(db)) as cliente:
        saida["inicio_do_servidor_ms"] = round((time.perf_counter() - t0) * 1000, 1)
        saida["ferramentas_listadas"] = sorted(t.name for t in (await cliente.list_tools()).tools)
        for nome, args in chamadas:
            tempos = []
            for _ in range(repeticoes):
                t = time.perf_counter()
                r = await cliente.call_tool(nome, args)
                tempos.append((time.perf_counter() - t) * 1000)
                assert not r.is_error, (nome, r.content)
            ordenados = sorted(tempos)
            saida["ferramentas"][nome] = {"primeira_ms": round(tempos[0], 2),
                                          "mediana_ms": round(statistics.median(ordenados), 2),
                                          "p95_ms": round(ordenados[int(0.95 * (repeticoes - 1))], 2)}
    return saida


if __name__ == "__main__":
    resultado = anyio.run(medir, BANCO, int(sys.argv[1]) if len(sys.argv) > 1 else 20)
    (RAIZ / "dados" / "medicao_marco2.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=2))
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
