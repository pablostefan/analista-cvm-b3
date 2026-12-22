"""Troca, nos conjuntos v1/v2 e no do marco 3, as perguntas sobre fundos que saíram da amostra (ADR 0016).

Só as perguntas afetadas mudam: o fundo (nome, CNPJ, apelido) é trocado por um fundo da amostra nova e o gabarito é refeito por
SQL, com as mesmas funções de `gerar_marco3`. As demais ficam como estavam; a versão sobe (v1.1, v2.1) e o hash é regravado.
Uso: python -m avaliacao.trocar_fundos   (idempotente: roda de novo sem mudar nada)
"""
import hashlib
import json
import re
import sqlite3
from pathlib import Path

from avaliacao.gerar_marco3 import pct_do_cdi, retorno_pct

BANCO = Path("dados/analista.db")
NOVOS = {"A": "07.455.507/0001-89", "B": "43.508.561/0001-09", "C": "53.449.043/0001-15"}
APELIDO = {"A": "Verde Master", "B": "FGTS I", "C": "Safra Building"}
# id da pergunta -> (fundo novo, onde está o fundo antigo no texto, índice da ocorrência/parte quando há dois fundos)
TROCAS = {
    "v1": {"calc-4": ("A", "nome+cnpj", None), "calc-35": ("A", "alias", None), "calc-36": ("B", "alias", None),
           "calc-37": ("C", "alias", None), "cons-9": ("A", "alias", None)},
    "v2": {"v2-calc-23": ("B", "nome+cnpj", 0), "v2-calc-25": ("A", "nome+cnpj", 1), "v2-cons-1": ("C", "alias", None),
           "v2-cons-3": ("B", "alias", None)},
    "marco3": {"calc-4": ("A", "nome+cnpj", None)},
}
ARQUIVOS = {"v1": ("avaliacao/perguntas.jsonl", "avaliacao/perguntas.sha256", "v1.1"),
            "v2": ("avaliacao/perguntas_v2.jsonl", "avaliacao/perguntas_v2.sha256", "v2.1"),
            "marco3": ("avaliacao/conjunto_marco3_v1.jsonl", None, "marco3-v1.1")}
_DATAS = re.compile(r"\d{4}-\d{2}-\d{2}")
_NOME_CNPJ = re.compile(r"fundo ([^()]+?) \(CNPJ [\d./-]+\)")        # "fundo NOME (CNPJ ...)": a n-ésima ocorrência
_APELIDO = re.compile(r"(?<=fundo )[A-Za-zÀ-ú]+|(?<=gestor do )[a-zà-ú]+(?=\?)")    # "fundo Apelido" ou "gestor do apelido?"


def gabarito_numerico(con, q: dict, cnpj: str) -> dict:
    pergunta = q["pergunta"]
    ferramenta = q.get("ferramenta") or ("comparar_com_cdi" if "CDI" in pergunta else "rentabilidade_periodo")   # o marco 3 não grava a ferramenta
    ini, fim = _DATAS.findall(pergunta)[:2]
    conta = pct_do_cdi if ferramenta == "comparar_com_cdi" else retorno_pct
    return {"metodo": "numero_pct", "tolerancia": 0.01, "valor": round(conta(con, cnpj, ini, fim), 4)}


def trocar(con, q: dict, fundo: str, modo: str, parte: int | None) -> dict:
    cnpj = NOVOS[fundo]
    classe, gestor, nome = con.execute("SELECT classe, gestor, nome FROM fundo WHERE cnpj=?", (cnpj,)).fetchone()
    q = json.loads(json.dumps(q))
    if modo == "nome+cnpj":
        m = list(_NOME_CNPJ.finditer(q["pergunta"]))[parte or 0]
        q["pergunta"] = q["pergunta"][:m.start()] + f"fundo {nome} (CNPJ {cnpj})" + q["pergunta"][m.end():]
    else:
        m = _APELIDO.search(q["pergunta"])
        novo = APELIDO[fundo] if q["pergunta"][m.start() - 6:m.start()] == "fundo " else APELIDO[fundo].lower()
        q["pergunta"] = q["pergunta"][:m.start()] + novo + q["pergunta"][m.end():]
    g = q["gabarito"]
    if g["metodo"] == "contem_todos":
        g["itens"] = [classe, gestor]
    elif g["metodo"] == "todos":
        g["partes"][parte] = gabarito_numerico(con, q, cnpj)
    else:
        q["gabarito"] = gabarito_numerico(con, q, cnpj)
    return q


def aplicar(con, conjunto: str, linhas: list[dict]) -> list[dict]:
    trocas, versao = TROCAS[conjunto], ARQUIVOS[conjunto][2]
    saida = [trocar(con, q, *trocas[q["id"]]) if q["id"] in trocas else q for q in linhas]
    for q in saida:
        q["versao"] = versao
    return saida


def main() -> None:
    con = sqlite3.connect(f"{BANCO.resolve().as_uri()}?mode=ro", uri=True)
    for conjunto, (arquivo, hash_arq, _) in ARQUIVOS.items():
        linhas = [json.loads(l) for l in Path(arquivo).read_text(encoding="utf-8").splitlines()]
        sort = conjunto != "marco3"
        texto = "".join(json.dumps(q, ensure_ascii=False, sort_keys=sort) + "\n" for q in aplicar(con, conjunto, linhas))
        Path(arquivo).write_text(texto, encoding="utf-8")
        if hash_arq:
            Path(hash_arq).write_text(f"{hashlib.sha256(texto.encode()).hexdigest()}  {Path(arquivo).name}\n")
        print(arquivo, "sha256", hashlib.sha256(texto.encode()).hexdigest()[:16])


if __name__ == "__main__":
    main()
