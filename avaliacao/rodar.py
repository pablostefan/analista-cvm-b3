"""Roda o conjunto de perguntas do marco 3 contra o agente (Claude Code headless) e mede o primeiro índice de acerto.

    python -m avaliacao.rodar [conjunto.jsonl] [--so id1,id2]

Uma pergunta por vez, com teto de tokens e de minutos da rodada (ADR 0012). Se o claude não está logado ou o limite
de uso do plano estoura, a rodada para na hora e registra: não repete em laço. Resultado em `dados/avaliacoes/`.
"""
import json
import re
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import anyio

from agente import avaliar
from agente.headless import ClaudeCodeHeadless
from agente.orcamento import OrcamentoRodada
from agente.tipos import FIM_PARADA, ClienteAgente
from agente.verificar import numeros_da_resposta

RAIZ = Path(__file__).resolve().parent.parent
CONJUNTO = RAIZ / "avaliacao" / "conjunto_marco3_v1.jsonl"
SAIDA = RAIZ / "dados" / "avaliacoes"
TOLERANCIA_RELATIVA = 1e-3   # "45,8 bilhões" vs 45.849.000.000: precisão do texto escrito é de 3 algarismos


def carregar(caminho: Path) -> list[dict]:
    return [json.loads(l) for l in Path(caminho).read_text(encoding="utf-8").splitlines() if l.strip()]


def _normalizar(t: str) -> str:
    return unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()


def _numeros(texto: str, escalas: tuple[float, ...]) -> list[float]:
    return [v * k for _, v, _ in numeros_da_resposta(texto) for k in escalas]


def acertou(gabarito: dict, status: str, resposta: str) -> bool:
    """Compara a resposta com o gabarito, que vem do banco por SQL (avaliacao/gerar_marco3.py)."""
    m, alvo = gabarito["metodo"], gabarito["valor"] if "valor" in gabarito else None
    if m == "status":
        return status == alvo
    if status != "ok":
        return False
    if m == "numero_pct":
        return any(abs(v - alvo) <= gabarito["tolerancia"] for v in _numeros(resposta, (1,)))
    if m == "numero":
        if gabarito.get("exato"):
            return any(v == alvo for v in _numeros(resposta, (1,)))
        return any(abs(v - alvo) <= abs(alvo) * TOLERANCIA_RELATIVA for v in _numeros(resposta, (1, 1e3, 1e6, 1e9)))
    if m == "contem_todos":
        texto = _normalizar(resposta)
        return all(_normalizar(i) in texto for i in gabarito["itens"])
    raise ValueError(f"método de gabarito desconhecido: {m}")


def classificar_erro(p: dict, res: avaliar.ResultadoPergunta, certo: bool) -> str | None:
    """Heurística para a primeira triagem do erro; o diário confirma cada caso à mão."""
    if certo and res.valida:
        return None
    r = res.resposta
    if r.fim != "entregue":
        return f"sem resposta ({r.fim})"
    if not res.valida:
        return "resposta rejeitada: " + res.motivo_invalida
    esperado = p["gabarito"]
    if r.status in ("recusa", "sem_dado") and not (esperado["metodo"] == "status" and esperado["valor"] == r.status):
        return "recusa indevida" if r.status == "recusa" else "dado dado como ausente (dado faltante ou argumento errado)"
    if res.numeros_sem_origem:
        return "alucinação: número sem origem em ferramenta"
    if not r.chamadas:
        return "ferramenta errada: nenhuma chamada"
    if any(c["erro"] for c in r.chamadas):
        return "argumento errado (ferramenta devolveu erro)"
    return "conteúdo errado apesar de ferramentas sem erro (ferramenta ou leitura do resultado)"


def linha(p: dict, res: avaliar.ResultadoPergunta, certo: bool) -> dict:
    r, m = res.resposta, res.resposta.medidas
    return {"id": p["id"], "tipo": p["tipo"], "acertou": certo, "valida": res.valida, "status": r.status, "fim": r.fim,
            "citou_fonte_correta": bool(res.valida and r.fontes) if r.status == "ok" else None,
            "numeros_sem_origem": res.numeros_sem_origem, "erro": classificar_erro(p, res, certo),
            "turnos": m.turnos, "tokens": m.tokens_total, "duracao_s": round(m.duracao_ms / 1000, 1),
            "custo_usd_informativo": m.custo_usd_informativo, "modelo": r.modelo, "versao_claude": r.versao_claude,
            "resposta": r.resposta, "detalhe": r.detalhe}


def resumo(linhas: list[dict], n_total: int, parada: str | None) -> dict:
    rodadas = [l for l in linhas if l["fim"] != "orcamento_da_rodada"]
    ok = [l for l in rodadas if l["acertou"] and l["valida"]]
    com_fonte = [l for l in rodadas if l["citou_fonte_correta"] is not None]
    return {"perguntas_no_conjunto": n_total, "rodadas": len(rodadas), "acertos": len(ok),
            "taxa_de_acerto": round(len(ok) / len(rodadas), 3) if rodadas else None,
            "respostas_ok_com_fonte_correta": f"{sum(1 for l in com_fonte if l['citou_fonte_correta'])}/{len(com_fonte)}",
            "respostas_com_numero_sem_origem": sum(1 for l in rodadas if l["numeros_sem_origem"]),
            "tokens_total": sum(l["tokens"] for l in rodadas), "duracao_s_total": round(sum(l["duracao_s"] for l in rodadas), 1),
            "turnos_total": sum(l["turnos"] for l in rodadas), "parada": parada,
            "modelos": sorted({l["modelo"] for l in rodadas if l["modelo"]}),
            "versoes_claude": sorted({l["versao_claude"] for l in rodadas if l["versao_claude"]}),
            "erros": {e: sum(1 for l in rodadas if l["erro"] == e) for e in {l["erro"] for l in rodadas if l["erro"]}}}


async def rodar(cliente: ClienteAgente, perguntas: list[dict], orcamento: OrcamentoRodada, trace: Path) -> tuple[list[dict], str | None]:
    linhas, parada = [], None
    for p in perguntas:
        res = await avaliar.perguntar(cliente, p["id"], p["pergunta"], orcamento, trace=trace)
        certo = res.valida and acertou(p["gabarito"], res.resposta.status, res.resposta.resposta)
        linhas.append(linha(p, res, certo))
        if res.resposta.fim in FIM_PARADA:
            parada = res.resposta.fim
            break
    return linhas, parada


def main(argv: list[str], cliente: ClienteAgente | None = None) -> int:
    so = None
    if "--so" in argv:
        i = argv.index("--so")
        so, argv = set(argv[i + 1].split(",")), argv[:i] + argv[i + 2:]
    caminho = Path(argv[0]) if argv else CONJUNTO
    perguntas = [p for p in carregar(caminho) if so is None or p["id"] in so]
    banco = RAIZ / "dados" / "analista.db"
    if cliente is None and not banco.exists():
        print("Banco não encontrado: rode `python -m ingestao.executar` antes.")
        return 3
    marca = f"{datetime.now(timezone.utc):%Y%m%dT%H%M%S}"
    SAIDA.mkdir(parents=True, exist_ok=True)
    trace = SAIDA.parent / "traces" / f"{marca}.jsonl"
    linhas, parada = anyio.run(rodar, cliente or ClaudeCodeHeadless(banco), perguntas, OrcamentoRodada(), trace)
    r = resumo(linhas, len(perguntas), parada)
    (SAIDA / f"{marca}.json").write_text(json.dumps({"resumo": r, "perguntas": linhas}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(r, ensure_ascii=False, indent=2))
    if parada:
        print(f"\nRodada interrompida: {parada}. " + ("Rode `claude auth login` no terminal." if parada == "nao_logado"
              else "Limite de uso do plano: espere o reset e rode de novo."))
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
