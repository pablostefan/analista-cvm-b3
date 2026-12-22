"""Mede só a recuperação (ADR 0015): recall@k e MRR por variante de trecho, sem chamar o modelo.

Uso: python -m avaliacao.medir_recuperacao [--json saida.json]
Índice sobre os 177 documentos (não só os das perguntas), para haver distratores. A variante vencedora é escolhida no AJUSTE
(recall@3, desempate por MRR); o número que vale é o do TESTE.
"""
import argparse
import hashlib
import json
import sqlite3
import sys
from pathlib import Path

from avaliacao.relatorio import wilson
from ingestao.documentos import PASTA, nome_seguro
from mcp_server import busca

CONJUNTO = Path("avaliacao/recuperacao.jsonl")
HASH = Path("avaliacao/recuperacao.sha256")
TAMANHOS, SOBREPOSICOES, KS = (500, 1000, 2000), (0.0, 0.2), (1, 3, 5)
EXPLORATORIOS = (4000, 100_000)   # acrescentados DEPOIS de ver a primeira grade (recall subia com o tamanho): não concorrem à escolha


def carregar_corpus(pasta: Path = PASTA) -> dict[str, str]:
    return {p.stem: p.read_text(encoding="utf-8") for p in sorted(pasta.glob("*.txt"))}


def protocolos_por_ticker() -> dict[str, set[str]]:
    con = sqlite3.connect("file:dados/analista.db?mode=ro", uri=True)
    d: dict[str, set[str]] = {}
    for p, t in con.execute("SELECT d.protocolo, t.codneg FROM documento d JOIN ticker t USING (cd_cvm) WHERE d.categoria='Fato Relevante'"):
        d.setdefault(t[:4], set()).add(nome_seguro(p))
    return d


def _buscar(indice: busca.Indice, q: dict, k: int, por_ticker: dict[str, set[str]] | None) -> list[dict]:
    restrito = por_ticker.get(q["ticker"][:4], set()) if por_ticker else None
    return indice.buscar(q["pergunta"], k=k, protocolos=restrito)


def medir(indice: busca.Indice, perguntas: list[dict], por_ticker: dict[str, set[str]] | None = None) -> dict:
    """recall@k, MRR e caracteres devolvidos. Com `por_ticker`, a busca é restrita aos documentos da empresa da pergunta."""
    n = len(perguntas)
    pos = [next((i + 1 for i, t in enumerate(_buscar(indice, q, max(KS), por_ticker)) if busca.acerta(t, q)), None) for q in perguntas]
    r = {f"recall@{k}": _proporcao(sum(1 for p in pos if p and p <= k), n) for k in KS}
    r["mrr"] = round(sum(1 / p for p in pos if p) / n, 3)
    r["caracteres_no_top3"] = round(sum(t["fim"] - t["inicio"] for q in perguntas for t in _buscar(indice, q, 3, por_ticker)) / n)
    return r


def _proporcao(c: int, n: int) -> dict:
    return {"c": c, "n": n, "p": round(c / n, 3), "ic95": [round(x, 3) for x in wilson(c, n)]}


def grade(corpus: dict[str, str], perguntas: list[dict]) -> list[dict]:
    saida, por_ticker = [], protocolos_por_ticker()
    for tam in (*TAMANHOS, *EXPLORATORIOS):
        for sob in SOBREPOSICOES if tam in TAMANHOS else (0.0,):
            ix = busca.Indice(corpus, tam, int(tam * sob))
            tam_medio = sum(f - i for _, _, i, f in ix.con.execute("SELECT conteudo, protocolo, inicio, fim FROM trecho")) / ix.n_trechos
            saida.append({"tamanho": tam, "sobreposicao": sob, "n_trechos": ix.n_trechos, "tamanho_medio": round(tam_medio), "exploratorio": tam in EXPLORATORIOS,
                          "ajuste": medir(ix, [q for q in perguntas if q["split"] == "ajuste"]),
                          "teste": medir(ix, [q for q in perguntas if q["split"] == "teste"]),
                          "teste_com_filtro_de_empresa": medir(ix, [q for q in perguntas if q["split"] == "teste"], por_ticker)})
    return saida


def main(argv: list[str]) -> int:
    a = argparse.ArgumentParser(prog="avaliacao.medir_recuperacao")
    a.add_argument("--json", type=Path)
    o = a.parse_args(argv)
    assert hashlib.sha256(CONJUNTO.read_bytes()).hexdigest() == HASH.read_text().split()[0], "o conjunto mudou: refaça o hash e registre"
    perguntas = [json.loads(l) for l in CONJUNTO.read_text(encoding="utf-8").splitlines()]
    corpus = carregar_corpus()
    g = grade(corpus, perguntas)
    melhor = max((v for v in g if not v["exploratorio"]), key=lambda v: (v["ajuste"]["recall@3"]["p"], v["ajuste"]["mrr"]))
    print(f"{len(corpus)} documentos, {len(perguntas)} perguntas (ajuste {sum(q['split'] == 'ajuste' for q in perguntas)}, teste {sum(q['split'] == 'teste' for q in perguntas)})")
    print(f"{'tam':>6} {'sob':>4} {'trechos':>7} | AJUSTE r@1  r@3  r@5  mrr | TESTE r@1  r@3  r@5  mrr (IC95% do r@3) car/top3")
    for v in g:
        aj, te = v["ajuste"], v["teste"]
        lo, hi = te["recall@3"]["ic95"]
        print(f"{v['tamanho']:>6} {v['sobreposicao']:>4} {v['n_trechos']:>7} | {aj['recall@1']['p']:>10.2f} {aj['recall@3']['p']:.2f} {aj['recall@5']['p']:.2f} {aj['mrr']:.2f} | "
              f"{te['recall@1']['p']:>9.2f} {te['recall@3']['p']:.2f} {te['recall@5']['p']:.2f} {te['mrr']:.2f} ({lo:.2f} a {hi:.2f}) {te['caracteres_no_top3']}{' (exploratório)' if v['exploratorio'] else ''}")
    print("EXPLORATÓRIO, teste com a busca restrita aos documentos da empresa da pergunta (como o agente faria com `buscar_documento`):")
    for v in g:
        f = v["teste_com_filtro_de_empresa"]
        print(f"{v['tamanho']:>6} {v['sobreposicao']:>4} | r@1 {f['recall@1']['p']:.2f}  r@3 {f['recall@3']['p']:.2f}  r@5 {f['recall@5']['p']:.2f}  mrr {f['mrr']:.2f}  car/top3 {f['caracteres_no_top3']}")
    print(f"escolhida no ajuste: tamanho {melhor['tamanho']}, sobreposição {melhor['sobreposicao']}")
    if o.json:
        o.json.write_text(json.dumps({"variantes": g, "escolhida": {k: melhor[k] for k in ("tamanho", "sobreposicao")}}, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
