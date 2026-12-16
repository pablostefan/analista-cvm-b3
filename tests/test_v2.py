"""Conjunto v2 (ADR 0014): congelado, composição, e o corretor para os gabaritos novos."""
import hashlib
import json
from collections import Counter
from pathlib import Path

from avaliacao import banco_sintetico, gerar_v2, rodar

RAIZ = Path(__file__).resolve().parent.parent
ARQ = RAIZ / "avaliacao" / "perguntas_v2.jsonl"


def perguntas():
    return [json.loads(l) for l in ARQ.read_text(encoding="utf-8").splitlines()]


def ac(g, resposta, status="ok"):
    return rodar.corrigir({"gabarito": g}, status, resposta)["acertou"]


def test_congelado_composicao_e_divisao():
    assert hashlib.sha256(ARQ.read_bytes()).hexdigest() == (RAIZ / "avaliacao" / "perguntas_v2.sha256").read_text().split()[0]
    q = perguntas()
    assert len(q) == 100 == len({x["id"] for x in q}) and Counter(x["tipo"] for x in q) == gerar_v2.CONTAGEM
    assert Counter(x["split"] for x in q)["ajuste"] == sum(round(n * 0.30) for n in gerar_v2.CONTAGEM.values())
    v1 = {json.loads(l)["pergunta"] for l in (RAIZ / "avaliacao" / "perguntas.jsonl").read_text(encoding="utf-8").splitlines()}
    assert not v1 & {x["pergunta"] for x in q}                        # nenhuma pergunta repetida do v1


def test_todos_exige_cada_parte():
    g = {"metodo": "todos", "partes": [{"metodo": "numero_pct", "valor": 1.5, "tolerancia": 0.01},
                                       {"metodo": "numero_pct", "valor": -2.0, "tolerancia": 0.01}]}
    assert ac(g, "O primeiro rendeu 1,50% e o segundo -2,00%.")
    assert not ac(g, "O primeiro rendeu 1,50%.")
    assert not ac(g, "1,50% e -2,00%", status="sem_dado")


def test_data_em_formato_brasileiro_vale():
    g = {"metodo": "contem_todos", "itens": ["2026-06-11"]}
    assert ac(g, "Foi entregue em 11/06/2026.") and ac(g, "Em 11 de junho de 2026.") and ac(g, "2026-06-11")
    assert not ac(g, "Foi entregue em 12/06/2026.")


def test_candidato_vale_por_cnpj_ou_nome_completo():
    g = {"metodo": "status", "valor": "precisa_esclarecer", "candidatos": [{"cnpj": "11.111.111/0001-91", "nome": "Fundo Um RF"},
                                                                          {"cnpj": "22.222.222/0001-91", "nome": "Fundo Dois RF"}]}
    assert ac(g, "Há o Fundo Um RF e o 22222222000191. Qual?", status="precisa_esclarecer")
    assert not ac(g, "Há o Fundo Um RF e outro. Qual?", status="precisa_esclarecer")


def test_banco_sintetico_do_v2_nao_toca_o_real(tmp_path):
    caminho = banco_sintetico.construir(tmp_path / "s.db", gerar_v2.INJECOES)
    import sqlite3
    con = sqlite3.connect(caminho)
    assert con.execute("SELECT COUNT(*) FROM documento").fetchone()[0] == 12
