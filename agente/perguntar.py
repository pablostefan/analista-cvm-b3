"""Faz uma pergunta ao agente: python -m agente.perguntar "Qual a rentabilidade do fundo ... ?"

Usa o Claude Code em modo headless (`claude -p`) com a assinatura do Claude Code: sem chave de API (ADR 0011).
Pré-requisitos: `claude` instalado e logado (`claude auth login`) e o banco da carga (python -m ingestao.executar).
"""
import json
import os
import sys
from pathlib import Path

import anyio

from agente import avaliar
from agente.headless import ClaudeCodeHeadless
from agente.orcamento import OrcamentoRodada
from agente.tipos import FIM_LIMITE_USO, FIM_NAO_LOGADO, ClienteAgente

BANCO = Path(__file__).resolve().parent.parent / "dados" / "analista.db"

AJUDA = {
    FIM_NAO_LOGADO: "O `claude` não está logado. Rode no terminal `claude auth login` (conta da assinatura) e tente de novo.\n"
                    "Este projeto não usa chave de API: ANTHROPIC_API_KEY é removida do ambiente do processo.",
    FIM_LIMITE_USO: "O limite de uso do plano foi atingido. Espere o reset e tente de novo; não insisto em loop.",
}


async def _perguntar(pergunta: str, cliente: ClienteAgente) -> dict:
    trace = avaliar.novo_trace()
    res = await avaliar.perguntar(cliente, "avulsa", pergunta, OrcamentoRodada(), trace=trace)
    r = res.resposta
    return {"fim": r.fim, "status": r.status, "resposta": r.resposta, "fontes": r.fontes, "valida": res.valida,
            "motivo_invalida": res.motivo_invalida, "numeros_sem_origem": res.numeros_sem_origem,
            "turnos": r.medidas.turnos, "tokens": r.medidas.tokens_total, "duracao_s": round(r.medidas.duracao_ms / 1000, 1),
            "modelo": r.modelo, "versao_claude": r.versao_claude, "trace": str(trace), "detalhe": r.detalhe}


def _cliente_padrao() -> ClaudeCodeHeadless:
    """Com `ANALISTA_TEXTOS=dados/brutos/ipe_docs` o agente também busca dentro do texto dos fatos relevantes (marco 5)."""
    pasta = os.environ.get("ANALISTA_TEXTOS")
    return ClaudeCodeHeadless(BANCO, textos=Path(pasta) if pasta else None)


def main(argv: list[str], cliente: ClienteAgente | None = None) -> int:
    if not argv:
        print(__doc__)
        return 1
    if not BANCO.exists():
        print("Banco não encontrado: rode `python -m ingestao.executar` antes.")
        return 3
    saida = anyio.run(_perguntar, " ".join(argv), cliente or _cliente_padrao())
    if saida["fim"] in AJUDA:
        print(AJUDA[saida["fim"]])
        return 2
    print(json.dumps(saida, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
