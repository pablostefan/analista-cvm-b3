"""Marco 7: tokens, tempo e custo ESTIMADO por pergunta, por rodada.

Na assinatura do Claude Code não há cobrança por token; o valor em dólar é uma estimativa com a tabela de preços da API
(plataforma da Anthropic, página de preços, consultada em 2026-12-22), por milhão de tokens: Claude Opus 5.5 (e 5.6, mesmos
preços) entrada 4, escrita de cache de 5 min 5, leitura de cache 0,20, saída 20; Claude Haiku 5.5, prompts até 100 mil tokens,
0,10, 0,125, 0,01 e 0,50. O real usa a PTAX de venda do Banco Central (API Olinda, 2026-12-21, a última publicada em 2026-12-22).
Os tokens incluem o contexto padrão do Claude Code.
Uso: python -m avaliacao.custo RODADA [RODADA ...]
"""
import json
import statistics
import sys
from pathlib import Path

PRECOS_USD_MTOK = {
    "claude-opus-5-5": {"entrada": 4.0, "cache_escrita": 5.0, "cache_leitura": 0.20, "saida": 20.0},
    "claude-opus-5-6": {"entrada": 4.0, "cache_escrita": 5.0, "cache_leitura": 0.20, "saida": 20.0},
    "claude-haiku-5-5": {"entrada": 0.10, "cache_escrita": 0.125, "cache_leitura": 0.01, "saida": 0.50},
}
PTAX_VENDA = 5.6759   # BRL por USD, cotação de 2026-12-21 (BCB, olinda/PTAX, CotacaoDolarPeriodo)
SAIDA = Path("dados/avaliacoes")


def custo_usd(l: dict) -> float:
    p = PRECOS_USD_MTOK[l["modelo"]]
    return (l["tokens_entrada"] * p["entrada"] + l["cache_escrita"] * p["cache_escrita"]
            + l["cache_leitura"] * p["cache_leitura"] + l["tokens_saida"] * p["saida"]) / 1e6


def resumo(linhas: list[dict]) -> dict:
    n = len(linhas)
    t = sorted(l["duracao_s"] for l in linhas)
    return {"n": n, "acertos": sum(1 for l in linhas if l["acertou"]), "tokens_medio": round(sum(l["tokens"] for l in linhas) / n),
            "saida_media": round(sum(l["tokens_saida"] for l in linhas) / n), "turnos_medio": round(sum(l["turnos"] for l in linhas) / n, 2),
            "tempo_mediana_s": round(statistics.median(t), 1), "tempo_p95_s": round(t[min(n - 1, int(0.95 * n))], 1),
            "usd_por_pergunta": round(sum(custo_usd(l) for l in linhas) / n, 4),
            "brl_por_pergunta": round(PTAX_VENDA * sum(custo_usd(l) for l in linhas) / n, 4)}


def main(rodadas: list[str]) -> int:
    for r in rodadas:
        linhas = [json.loads(x) for x in (SAIDA / f"{r}.jsonl").read_text(encoding="utf-8").splitlines()]
        print(r, resumo(linhas))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
