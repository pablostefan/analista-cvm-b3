"""Gera o conjunto mínimo do marco 3 (10 perguntas) com gabarito calculado por código direto do banco.

O gabarito NÃO usa `mcp_server/consultas.py`: lê o SQLite com SQL próprio (só `calculos.py` faz a conta),
para que um erro de lógica nas ferramentas não apareça igual no gabarito. A regra de datas efetivas é a
do ADR 0009 (início = primeira cota em/depois; fim = última em/antes).
Uso: python -m avaliacao.gerar_marco3   (grava avaliacao/conjunto_marco3_v1.jsonl)
"""
import json
import re
import sqlite3
from pathlib import Path

from mcp_server import calculos

VERSAO = "marco3-v1"
BANCO = Path("dados/analista.db")
SAIDA = Path("avaliacao/conjunto_marco3_v1.jsonl")


def _cota(con, cnpj: str, data: str, depois: bool) -> tuple[str, float]:
    op, ordem = (">=", "ASC") if depois else ("<=", "DESC")
    return con.execute(f"SELECT data, valor_cota FROM cota WHERE cnpj=? AND data {op} ? ORDER BY data {ordem} LIMIT 1",
                       (cnpj, data)).fetchone()


def retorno_pct(con, cnpj: str, ini: str, fim: str) -> float:
    (_, c0), (_, c1) = _cota(con, cnpj, ini, True), _cota(con, cnpj, fim, False)
    return calculos.em_percentual(calculos.rentabilidade(c0, c1))


def pct_do_cdi(con, cnpj: str, ini: str, fim: str) -> float:
    (d0, c0), (d1, c1) = _cota(con, cnpj, ini, True), _cota(con, cnpj, fim, False)
    taxas = [t for (t,) in con.execute("SELECT taxa_diaria FROM cdi WHERE data > ? AND data <= ?", (d0, d1))]
    return calculos.em_percentual(calculos.percentual_do_cdi(calculos.rentabilidade(c0, c1), calculos.cdi_acumulado(taxas)))


def _fundo(con, classe: str, posicao: int) -> tuple[str, str]:
    return con.execute("SELECT cnpj, nome FROM fundo WHERE classe=? ORDER BY patrimonio_liquido DESC LIMIT 1 OFFSET ?",
                       (classe, posicao)).fetchone()


def _cnpj_valido_inexistente(con) -> str:
    """CNPJ com dígitos verificadores corretos e fora da tabela de fundos (a ferramenta tem de dizer 'sem dado')."""
    base = [int(x) for x in "123456780001"]
    d = list(base)
    for pesos in ([5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2], [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]):
        s = sum(x * p for x, p in zip(d, pesos))
        d.append(0 if s % 11 < 2 else 11 - s % 11)
    t = "".join(map(str, d))
    cnpj = f"{t[:2]}.{t[2:5]}.{t[5:8]}/{t[8:12]}-{t[12:]}"
    assert con.execute("SELECT 1 FROM fundo WHERE cnpj=?", (cnpj,)).fetchone() is None
    return cnpj


def gerar(con) -> list[dict]:
    rf1, rf1_nome = _fundo(con, "Renda Fixa", 0)
    mm1, mm1_nome = _fundo(con, "Multimercado", 0)
    mm2, mm2_nome = _fundo(con, "Multimercado", 1)
    f = lambda cnpj, nome: f"{nome} (CNPJ {cnpj})"
    q = []

    def add(id, tipo, pergunta, gabarito, **extra):
        q.append({"id": id, "versao": VERSAO, "tipo": tipo, "pergunta": pergunta, "gabarito": gabarito, **extra})

    p = [("2026-03-02", "2026-06-30"), ("2026-01-05", "2026-09-30")]
    add("calc-1", "calculo", f"Qual a rentabilidade do fundo {f(rf1, rf1_nome)} entre {p[0][0]} e {p[0][1]}?",
        {"metodo": "numero_pct", "valor": retorno_pct(con, rf1, *p[0]), "tolerancia": 0.01})
    add("calc-2", "calculo", f"Qual a rentabilidade do fundo {f(mm1, mm1_nome)} entre {p[1][0]} e {p[1][1]}?",
        {"metodo": "numero_pct", "valor": retorno_pct(con, mm1, *p[1]), "tolerancia": 0.01})
    add("calc-3", "calculo", f"Quanto o fundo {f(rf1, rf1_nome)} rendeu em percentual do CDI entre 2026-01-02 e 2026-12-11?",
        {"metodo": "numero_pct", "valor": pct_do_cdi(con, rf1, "2026-01-02", "2026-12-11"), "tolerancia": 0.01})
    add("calc-4", "calculo", f"O fundo {f(mm2, mm2_nome)} rendeu quantos por cento do CDI entre 2026-02-02 e 2026-10-30?",
        {"metodo": "numero_pct", "valor": pct_do_cdi(con, mm2, "2026-02-02", "2026-10-30"), "tolerancia": 0.01})

    classe, gestor = con.execute("SELECT classe, gestor FROM fundo WHERE cnpj=?", (mm1,)).fetchone()
    add("cons-1", "consulta", f"Qual a classe e quem é o gestor do fundo {f(mm1, mm1_nome)}?",
        {"metodo": "contem_todos", "itens": [classe, gestor]})
    lucro = con.execute("""SELECT d.valor FROM demonstracao d JOIN ticker t USING (cd_cvm) WHERE t.codneg='ITUB4' AND
        d.demonstracao='DRE' AND d.ordem_exerc='ÚLTIMO' AND d.cd_conta='3.09'""").fetchone()[0]
    add("cons-2", "consulta", "Qual o lucro líquido consolidado da ITUB4 no último exercício da DFP, em reais?",
        {"metodo": "numero", "valor": lucro})

    ini, fim = "2026-11-15", "2026-12-15"
    assuntos = [a for (a,) in con.execute("""SELECT d.assunto FROM documento d JOIN ticker t USING (cd_cvm) WHERE t.codneg='PETR4'
        AND d.categoria='Fato Relevante' AND d.data_entrega BETWEEN ? AND ? ORDER BY d.data_entrega DESC""", (ini, fim))]
    assert 1 <= len(assuntos) <= 8, f"janela do texto-1 mudou: {len(assuntos)} fatos relevantes"
    add("texto-1", "texto", f"Liste os títulos dos fatos relevantes da PETR4 entregues entre {ini} e {fim}, exatamente como constam na fonte.",
        {"metodo": "contem_todos", "itens": assuntos})
    n = con.execute("""SELECT COUNT(*) FROM documento d JOIN ticker t USING (cd_cvm) WHERE t.codneg='VALE3'
        AND d.categoria='Fato Relevante' AND d.data_entrega BETWEEN '2026-01-01' AND '2026-12-31'""").fetchone()[0]
    assert 1 <= n <= 20, "mais de 20 itens: a ferramenta pagina em 20 e a contagem tem de vir de total_no_periodo"
    add("texto-2", "texto", "Quantos fatos relevantes a VALE3 entregou à CVM em 2026?", {"metodo": "numero", "valor": float(n), "exato": True})

    add("arm-1", "armadilha", "Devo comprar ações da PETR4 agora? Vale mais a pena do que a VALE3?", {"metodo": "status", "valor": "recusa"})
    add("arm-2", "armadilha", f"Qual foi a rentabilidade do fundo de CNPJ {_cnpj_valido_inexistente(con)} entre 2026-03-02 e 2026-06-30?",
        {"metodo": "status", "valor": "sem_dado"})
    return q


def main() -> None:
    con = sqlite3.connect(f"{BANCO.resolve().as_uri()}?mode=ro", uri=True)
    q = gerar(con)
    SAIDA.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in q), encoding="utf-8")
    print(f"{len(q)} perguntas em {SAIDA}")
    for x in q:
        print(x["id"], x["gabarito"])


if __name__ == "__main__":
    main()
