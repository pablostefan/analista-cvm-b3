"""Faz uma pergunta ao agente: python -m agente.perguntar "Qual a rentabilidade do fundo ... ?"

Precisa de ANTHROPIC_API_KEY no ambiente (nunca em arquivo do repositório) e do banco da carga
(python -m ingestao.executar). Mostra a resposta, as fontes, o custo estimado e onde ficou o trace.
"""
import json
import sys

import anyio
from mcp import Client

from agente.agente import executar, novo_trace
from agente.custo import Orcamento
from agente.ferramentas import FerramentasMCP
from agente.modelo import ClienteAnthropic, SemChave
from mcp_server.medir import BANCO, parametros

TETO_USD = 2.0

AJUDA_CHAVE = """Falta a variável de ambiente ANTHROPIC_API_KEY.

Defina no terminal antes de rodar (a chave nunca vai para o repositório):
    export ANTHROPIC_API_KEY=...
Chave: https://platform.claude.com (Console). Cada pergunta custa uma fração de centavo com o modelo de teste,
e o agente corta a rodada em US$ 2,00 (docs/decisoes/0010-teto-de-custo.md)."""


async def perguntar(pergunta: str) -> dict:
    modelo = ClienteAnthropic()
    trace = novo_trace()
    async with Client(parametros(BANCO)) as cliente:
        r = await executar(pergunta, modelo, await FerramentasMCP.criar(cliente), Orcamento(TETO_USD), trace=trace)
    return {"fim": r.fim, "status": r.status, "resposta": r.resposta, "fontes": r.fontes, "passos": r.passos,
            "custo_estimado_usd": round(r.custo_usd, 6), "latencia_s": round(r.latencia_s, 2), "trace": str(trace)}


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 1
    try:
        saida = anyio.run(perguntar, " ".join(argv))
    except SemChave:
        print(AJUDA_CHAVE)
        return 2
    print(json.dumps(saida, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
