"""Monta o conjunto de recuperação do marco 5 (ADR 0015) a partir de rascunhos de perguntas.

Uso: python -m avaliacao.gerar_recuperacao DOCS.json RASCUNHO1.json [RASCUNHO2.json ...]
`DOCS.json` lista os documentos escolhidos com a divisão ajuste/teste (feita antes de qualquer resultado). Cada rascunho é uma
lista de {protocolo, pergunta, citacao}. Uma citação só entra se aparece palavra por palavra no texto normalizado do documento
e uma só vez; o que falha é contado e não entra. Grava `avaliacao/recuperacao.jsonl` e o hash.
"""
import hashlib
import json
import sys
from pathlib import Path

from ingestao.documentos import PASTA, nome_seguro
from mcp_server.busca import normalizar

SAIDA = Path("avaliacao/recuperacao.jsonl")
HASH = Path("avaliacao/recuperacao.sha256")


def texto_do_documento(protocolo: str, pasta: Path = PASTA) -> str:
    return normalizar((pasta / f"{nome_seguro(protocolo)}.txt").read_text(encoding="utf-8"))


def montar(docs: list[dict], rascunhos: list[dict], pasta: Path = PASTA) -> tuple[list[dict], dict]:
    por_doc = {d["protocolo"]: d for d in docs}
    itens, recusados = [], {"documento_fora_da_lista": 0, "citacao_nao_literal": 0, "citacao_repetida_no_documento": 0, "duplicada": 0}
    vistos = set()
    for r in rascunhos:
        d = por_doc.get(r.get("protocolo"))
        if d is None:
            recusados["documento_fora_da_lista"] += 1
            continue
        texto, cit = texto_do_documento(d["protocolo"], pasta), normalizar(r["citacao"])
        n = texto.count(cit) if cit else 0
        if n == 0:
            recusados["citacao_nao_literal"] += 1
        elif n > 1:
            recusados["citacao_repetida_no_documento"] += 1
        elif (d["protocolo"], cit) in vistos:
            recusados["duplicada"] += 1
        else:
            vistos.add((d["protocolo"], cit))
            ini = texto.index(cit)
            itens.append({"pergunta": r["pergunta"].strip(), "protocolo": d["protocolo"], "ticker": d["ticker"], "split": d["split"],
                          "inicio": ini, "fim": ini + len(cit), "citacao": cit})
    for i, it in enumerate(itens, 1):
        it["id"] = f"rec-{i}"
    return itens, recusados


def main(argv: list[str]) -> int:
    docs = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    rascunhos = [x for a in argv[1:] for x in json.loads(Path(a).read_text(encoding="utf-8"))]
    itens, recusados = montar(docs, rascunhos)
    texto = "".join(json.dumps(i, ensure_ascii=False, sort_keys=True) + "\n" for i in itens)
    SAIDA.write_text(texto, encoding="utf-8")
    HASH.write_text(f"{hashlib.sha256(texto.encode()).hexdigest()}  {SAIDA.name}\n")
    print(f"{len(itens)} de {len(rascunhos)} rascunhos aceitos; recusados: {recusados}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
