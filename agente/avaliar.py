"""Valida e registra a resposta de uma pergunta: fonte citada, números, trace por pergunta."""
import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from agente.orcamento import MAX_TURNOS_PERGUNTA, OrcamentoRodada
from agente.tipos import FIM_ENTREGUE, FIM_ORCAMENTO, ClienteAgente, RespostaAgente
from agente.verificar import numeros_sem_origem

TRACES = Path("dados/traces")


@dataclass
class ResultadoPergunta:
    id: str
    pergunta: str
    resposta: RespostaAgente
    valida: bool = False                    # entregue E com fontes que as ferramentas devolveram
    motivo_invalida: str = ""
    numeros_sem_origem: list[str] = field(default_factory=list)


def fontes_vistas(r: RespostaAgente) -> list[dict]:
    """Fontes devolvidas pelas ferramentas (campo `fonte` do JSON de cada chamada sem erro)."""
    vistas = []
    for c in r.chamadas:
        if c["erro"]:
            continue
        try:
            dados = json.loads(c["saida"])
        except ValueError:
            continue
        vistas += [f for f in (dados.get("fonte") or []) if isinstance(f, dict)] if isinstance(dados, dict) else []
    return vistas


def validar(r: RespostaAgente) -> str | None:
    """Motivo pelo qual a resposta é rejeitada, ou None."""
    if r.fim != FIM_ENTREGUE:
        return f"não entregue ({r.fim})"
    if not r.resposta.strip():
        return "resposta vazia"
    if r.status == "ok":
        if not r.fontes:
            return "resposta ok sem fonte citada"
        conhecidas = {(f.get("dataset"), f.get("arquivo")) for f in fontes_vistas(r)}
        for f in r.fontes:
            if not isinstance(f, dict) or (f.get("dataset"), f.get("arquivo")) not in conhecidas:
                return f"fonte citada que nenhuma ferramenta devolveu: {f}"
    return None


def _gravar(trace: Path, linhas: list[dict]) -> None:
    trace.parent.mkdir(parents=True, exist_ok=True)
    with open(trace, "a", encoding="utf-8") as f:
        for l in linhas:
            f.write(json.dumps(l, ensure_ascii=False) + "\n")


async def perguntar(cliente: ClienteAgente, pergunta_id: str, pergunta: str, orcamento: OrcamentoRodada, *,
                    trace: Path | None = None, max_turnos: int = MAX_TURNOS_PERGUNTA) -> ResultadoPergunta:
    corte = orcamento.motivo_do_corte
    if corte:
        r = RespostaAgente(fim=FIM_ORCAMENTO, detalhe=corte)
        res = ResultadoPergunta(pergunta_id, pergunta, r, False, f"não rodada: {corte}")
    else:
        r = await cliente.perguntar(pergunta, max_turnos)
        orcamento.registrar(r.medidas)
        motivo = validar(r)
        res = ResultadoPergunta(pergunta_id, pergunta, r, motivo is None, motivo or "")
        if r.fim == FIM_ENTREGUE:
            res.numeros_sem_origem = numeros_sem_origem(r.resposta, [c["saida"] for c in r.chamadas if not c["erro"]])
    if trace is not None:
        base = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"), "pergunta_id": pergunta_id}
        turnos = [{**base, "turno": i, **t} for i, t in enumerate(r.turnos_trace, 1)]
        m = r.medidas
        fim = {**base, "fim": r.fim, "valida": res.valida, "motivo_invalida": res.motivo_invalida, "status": r.status,
               "resposta": r.resposta, "fontes": r.fontes, "detalhe": r.detalhe, "modelo": r.modelo,
               "versao_claude": r.versao_claude, "turnos": m.turnos,
               "tokens": {"entrada": m.tokens_entrada, "saida": m.tokens_saida, "cache_leitura": m.cache_leitura,
                          "cache_escrita": m.cache_escrita, "total": m.tokens_total},
               "duracao_ms": round(m.duracao_ms, 1), "custo_usd_informativo": m.custo_usd_informativo,
               "chamadas": [{"nome": c["nome"], "args": c["args"], "erro": c["erro"]} for c in r.chamadas],
               "numeros_sem_origem": res.numeros_sem_origem}
        _gravar(trace, [*turnos, fim])
    return res


def novo_trace(raiz: Path = TRACES) -> Path:
    return raiz / f"{datetime.now(timezone.utc):%Y%m%dT%H%M%S}.jsonl"
