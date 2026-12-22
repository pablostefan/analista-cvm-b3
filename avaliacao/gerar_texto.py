"""Monta o subconjunto endurecido de perguntas sobre o TEXTO dos fatos relevantes (marco 5, ADR 0015).

Regra fixada antes de rodar o agente: dentre as 40 perguntas do TESTE de `recuperacao.jsonl`, entram (a) todas em que a busca da
variante escolhida (2000/20%) NÃO põe o trecho certo no top 3 (documentos irmãos parecidos) e (b) 12 das que acertam, sorteadas
com semente fixa; saem as duas perguntas incompletas já registradas no ADR 0015 (`rec-12` e `rec-18`, "esses juros", "essa
remuneração"). O gabarito é por código: fonte do documento certo citada e, na resposta, as chaves tiradas da citação literal
(números e datas; sem número, as palavras longas) que não estão na pergunta.
Uso: python -m avaliacao.gerar_texto
"""
import hashlib
import json
import random
import re
from pathlib import Path

from avaliacao.medir_recuperacao import carregar_corpus
from mcp_server import busca

ORIGEM = Path("avaliacao/recuperacao.jsonl")
SAIDA = Path("avaliacao/perguntas_texto.jsonl")
HASH = Path("avaliacao/perguntas_texto.sha256")
SEMENTE, ACERTOS, INCOMPLETAS = 20261222, 12, ("rec-12", "rec-18")
_NUM = re.compile(r"\d+(?:[.,/]\d+)*")


def chaves(citacao: str, pergunta: str) -> list[str]:
    """Números/datas da citação que a pergunta não traz; sem nenhum, as 4 palavras mais longas (≥7 letras) que ela não traz."""
    c, q = busca._sem_acento(citacao), busca._sem_acento(pergunta)
    nums = [n.rstrip(".,") for n in dict.fromkeys(_NUM.findall(c)) if n.rstrip(".,") not in q]
    if nums:
        return nums
    return sorted((p for p in dict.fromkeys(re.findall(r"[a-z]{7,}", c)) if p not in q), key=lambda p: (-len(p), p))[:4]


def acertou_top3(corpus: dict[str, str], q: dict) -> bool:
    ix = busca.Indice(corpus, 2000, 400)
    return any(busca.acerta(t, q) for t in ix.buscar(q["pergunta"], k=3))


def montar(recuperacao: list[dict], corpus: dict[str, str]) -> list[dict]:
    teste = [q for q in recuperacao if q["split"] == "teste" and q["id"] not in INCOMPLETAS]
    acerta = [q for q in teste if acertou_top3(corpus, q)]
    erra = [q for q in teste if q not in acerta]
    escolhidas = erra + random.Random(SEMENTE).sample(sorted(acerta, key=lambda q: q["id"]), ACERTOS)
    return [{"id": f"txt-{q['id'][4:]}", "tipo": "texto_conteudo", "split": "teste", "banco": "real", "versao": "texto1",
             "origem": q["id"], "dificuldade": "irmaos_parecidos" if q in erra else "busca_acerta", "pergunta": q["pergunta"],
             "gabarito": {"metodo": "passagem", "protocolo": q["protocolo"], "chaves": chaves(q["citacao"], q["pergunta"]), "ticker": q["ticker"]}}
            for q in sorted(escolhidas, key=lambda q: int(q["id"][4:]))]


def main() -> None:
    itens = montar([json.loads(l) for l in ORIGEM.read_text(encoding="utf-8").splitlines()], carregar_corpus())
    texto = "".join(json.dumps(i, ensure_ascii=False, sort_keys=True) + "\n" for i in itens)
    SAIDA.write_text(texto, encoding="utf-8")
    HASH.write_text(hashlib.sha256(texto.encode()).hexdigest() + "\n")
    print(f"{len(itens)} perguntas ({sum(i['dificuldade'] == 'irmaos_parecidos' for i in itens)} de irmãos parecidos); hash {HASH.read_text().strip()[:16]}")


if __name__ == "__main__":
    main()
