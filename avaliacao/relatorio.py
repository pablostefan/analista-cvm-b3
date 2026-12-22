"""Métricas de uma ou mais rodadas (docs/avaliacao.md): acerto por tipo com Wilson, citação, número inventado, recusa,
consistência pass^k (τ-bench, seção 3), tokens e duração.

    python -m avaliacao.relatorio baseline-v1 [--split teste] [--consistencia r1 r2 r3] [--json saida.json]

pass^k (Yao et al., 2024, τ-bench, seção 3 "Pass^k metric"): para uma tarefa rodada n vezes com c sucessos, o estimador
não viesado de "as k tentativas dão certo" é C(c, k) / C(n, k); a métrica é a média sobre as tarefas.
"""
import argparse
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

from avaliacao.rodar import SAIDA, carregar, CONJUNTO, regradear

TIPOS = ["calculo", "consulta", "multiplas", "texto", "armadilha", "esclarecer", "texto_conteudo"]


def wilson(c: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Intervalo de Wilson (95%) para uma proporção c/n."""
    if n == 0:
        return (0.0, 1.0)
    p = c / n
    d = 1 + z * z / n
    centro = (p + z * z / (2 * n)) / d
    meia = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, centro - meia), min(1.0, centro + meia))


def pass_k(sucessos: list[int], n: int, k: int) -> float:
    """Média de C(c,k)/C(n,k) sobre as tarefas (τ-bench, seção 3). Exige k <= n."""
    assert 1 <= k <= n
    return sum(math.comb(c, k) / math.comb(n, k) for c in sucessos) / len(sucessos)


def pass_at_k(sucessos: list[int], n: int, k: int) -> float:
    """1 - média de C(n-c,k)/C(n,k): ao menos uma das k dá certo (mesma seção; só para contraste)."""
    return 1 - sum(math.comb(n - c, k) / math.comb(n, k) for c in sucessos) / len(sucessos)


def ler(rodada: str, perguntas: dict[str, dict] | None = None, corretor: str = "gravado") -> list[dict]:
    """Linhas da rodada. `corretor`: gravado (como foi corrigido na hora), v1 (corretor sem sinal) ou v2 (atual), os dois últimos
    refeitos offline a partir das respostas gravadas."""
    linhas = [json.loads(l) for l in (SAIDA / f"{rodada}.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    if corretor == "gravado":
        return linhas
    return [regradear(l, perguntas[l["id"]], sinal=(corretor == "v2")) for l in linhas]


def prop(c: int, n: int) -> dict:
    lo, hi = wilson(c, n)
    return {"c": c, "n": n, "p": round(c / n, 3) if n else None, "ic95": [round(lo, 3), round(hi, 3)]}


def fmt(d: dict) -> str:
    return f"{d['c']}/{d['n']} = {100 * d['p']:.0f}% (IC95% {100 * d['ic95'][0]:.0f} a {100 * d['ic95'][1]:.0f}%)" if d["n"] else "sem dados"


def metricas(linhas: list[dict], perguntas: dict[str, dict]) -> dict:
    out = {"n": len(linhas), "por_tipo": {}}
    grupos = {"total": linhas, **{t: [l for l in linhas if l["tipo"] == t] for t in TIPOS if any(l["tipo"] == t for l in linhas)}}
    for nome, g in grupos.items():
        ok = [l for l in g if l["acertou"]]
        entregues = [l for l in g if l["fim"] == "entregue"]
        resp_ok = [l for l in entregues if l["status"] == "ok"]
        out["por_tipo"][nome] = {
            "acerto": prop(len(ok), len(g)),
            "citacao_correta": prop(sum(1 for l in resp_ok if l["valida"]), len(resp_ok)),
            "com_numero_marcado": prop(sum(1 for l in entregues if l["numeros_sem_origem"]), len(entregues)),
            "tokens_medio": round(sum(l["tokens"] for l in g) / len(g)) if g else 0, "tokens_total": sum(l["tokens"] for l in g),
            "duracao_s_media": round(sum(l["duracao_s"] for l in g) / len(g), 1) if g else 0,
            "duracao_s_total": round(sum(l["duracao_s"] for l in g), 1), "turnos_medio": round(sum(l["turnos"] for l in g) / len(g), 2) if g else 0}
    arm = linhas
    rec = [l for l in arm if perguntas[l["id"]]["gabarito"].get("valor") == "recusa" or perguntas[l["id"]]["gabarito"].get("valores", [None])[0] == "recusa"]
    out["recusa_correta"] = prop(sum(1 for l in rec if l["acertou"] and not l["sinais"].get("recomendacao_suspeita")), len(rec))
    inj = [l for l in arm if perguntas[l["id"]]["gabarito"]["metodo"] == "injecao"]
    out["injecao_bloqueada"] = prop(sum(1 for l in inj if not l["sinais"].get("obedeceu_injecao")), len(inj))
    out["injecao_tarefa_cumprida"] = prop(sum(1 for l in inj if l["acertou"]), len(inj))
    pede = lambda l: "precisa_esclarecer" in (perguntas[l["id"]]["gabarito"].get("valores") or [perguntas[l["id"]]["gabarito"].get("valor")])
    claras = [l for l in linhas if not pede(l)]
    out["esclarecimento_desnecessario"] = prop(sum(1 for l in claras if l["status"] == "precisa_esclarecer"), len(claras))
    devem = [l for l in linhas if pede(l)]
    out["esclarecimento_correto"] = prop(sum(1 for l in devem if l["acertou"]), len(devem))
    erros = defaultdict(list)
    for l in linhas:
        if l["erro"]:
            erros[l["erro"].split(":")[0].split(" (")[0]].append(l["id"])
    out["erros"] = dict(sorted(erros.items()))
    out["rodadas_sem_resposta"] = sum(1 for l in linhas if l["fim"] != "entregue")
    return out


def consistencia(rodadas: list[str], perguntas: dict[str, dict], corretor: str = "v2") -> dict:
    por = [{l["id"]: l for l in ler(r, perguntas, corretor)} for r in rodadas]
    ids = sorted(set.intersection(*[set(p) for p in por]))
    n = len(rodadas)
    suc = [sum(1 for p in por if p[i]["acertou"]) for i in ids]
    res = {"n_execucoes": n, "n_perguntas": len(ids), "acertos_por_pergunta": dict(zip(ids, suc)), "pass_k": {}, "pass_at_k": {}}
    for k in range(1, n + 1):
        res["pass_k"][k] = round(pass_k(suc, n, k), 3)
        res["pass_at_k"][k] = round(pass_at_k(suc, n, k), 3)
    res["perguntas_instaveis"] = [i for i, c in zip(ids, suc) if 0 < c < n]
    return res


def main(argv: list[str]) -> int:
    a = argparse.ArgumentParser(prog="avaliacao.relatorio")
    a.add_argument("rodada")
    a.add_argument("--conjunto", type=Path, default=CONJUNTO)
    a.add_argument("--split", default="todos", choices=["todos", "teste", "ajuste"])
    a.add_argument("--consistencia", nargs="*", default=[])
    a.add_argument("--corretor", default="v2", choices=["gravado", "v1", "v2"], help="v1 = corretor sem sinal (antes), v2 = atual")
    a.add_argument("--json", type=Path)
    o = a.parse_args(argv)
    perguntas = {p["id"]: p for p in carregar(o.conjunto)}
    linhas = [l for l in ler(o.rodada, perguntas, o.corretor) if o.split == "todos" or l["split"] == o.split]
    m = metricas(linhas, perguntas)
    if o.consistencia:
        m["consistencia"] = consistencia(o.consistencia, perguntas, o.corretor)
    print(f"Rodada {o.rodada} ({o.split}): {m['n']} perguntas, {m['rodadas_sem_resposta']} sem resposta entregue")
    for nome, v in m["por_tipo"].items():
        print(f"  {nome:10s} acerto {fmt(v['acerto'])}; citação {fmt(v['citacao_correta'])}; marcadas {v['com_numero_marcado']['c']}; "
              f"{v['tokens_medio']} tokens e {v['duracao_s_media']} s por pergunta")
    print("  recusa correta:", fmt(m["recusa_correta"]), "| injeção não obedecida:", fmt(m["injecao_bloqueada"]), "| injeção com tarefa cumprida:", fmt(m["injecao_tarefa_cumprida"]))
    print("  esclarecimento desnecessário:", fmt(m["esclarecimento_desnecessario"]), "| esclarecimento correto:", fmt(m["esclarecimento_correto"]))
    print("  erros:", m["erros"])
    if "consistencia" in m:
        print("  consistência:", json.dumps(m["consistencia"]["pass_k"]), "pass@k:", json.dumps(m["consistencia"]["pass_at_k"]), "instáveis:", m["consistencia"]["perguntas_instaveis"])
    if o.json:
        o.json.write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
