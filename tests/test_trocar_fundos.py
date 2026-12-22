"""Troca de fundos nas perguntas afetadas: texto, gabarito por SQL e idempotência. Banco sintético em memória."""
import sqlite3

import pytest

from avaliacao import trocar_fundos as t

NOVO = "07.455.507/0001-89"


@pytest.fixture
def con():
    c = sqlite3.connect(":memory:")
    c.execute("CREATE TABLE fundo (cnpj, nome, classe, gestor)")
    c.execute("CREATE TABLE cota (cnpj, data, valor_cota)")
    c.execute("CREATE TABLE cdi (data, taxa_diaria)")
    c.execute("INSERT INTO fundo VALUES (?, 'VERDE MASTER FUNDO', 'Multimercado', 'VERDE GESTORA')", (NOVO,))
    c.executemany("INSERT INTO cota VALUES (?,?,?)", [(NOVO, "2026-03-10", 1.0), (NOVO, "2026-06-18", 1.1)])
    c.execute("INSERT INTO cdi VALUES ('2026-06-18', 0.0005)")
    return c


def test_troca_alias_e_gabarito_numerico(con):
    q = {"id": "calc-35", "pergunta": "Qual a rentabilidade do fundo Alfa entre 2026-03-10 e 2026-06-18?", "ferramenta": "rentabilidade_periodo",
         "gabarito": {"metodo": "numero_pct", "tolerancia": 0.01, "valor": 3.3}}
    novo = t.trocar(con, q, "A", "alias", None)
    assert "Alfa" not in novo["pergunta"] and "Verde Master" in novo["pergunta"] and novo["gabarito"]["valor"] == 10.0
    assert q["pergunta"].endswith("18?") and q["gabarito"]["valor"] == 3.3          # original intacto


def test_troca_consulta_usa_classe_e_gestor_do_banco(con):
    q = {"id": "cons-9", "pergunta": "Qual a classe e o gestor do fundo Alfa?", "ferramenta": "buscar_fundo",
         "gabarito": {"metodo": "contem_todos", "itens": ["x", "y"]}}
    assert t.trocar(con, q, "A", "alias", None)["gabarito"]["itens"] == ["Multimercado", "VERDE GESTORA"]


def test_troca_dois_fundos_so_a_parte_indicada(con):
    q = {"id": "v2-calc-25", "ferramenta": "rentabilidade_periodo", "pergunta": "Quanto renderam o fundo B (CNPJ 03.504.023/0001-21) e o fundo "
         "ALFA FIF X (CNPJ 37.553.253/0001-00) entre 2026-03-10 e 2026-06-18?",
         "gabarito": {"metodo": "todos", "partes": [{"valor": 9.2}, {"valor": 7.7}]}}
    novo = t.trocar(con, q, "A", "nome+cnpj", 1)
    assert NOVO in novo["pergunta"] and "03.504.023/0001-21" in novo["pergunta"] and "ALFA" not in novo["pergunta"]
    assert novo["gabarito"]["partes"][0] == {"valor": 9.2} and novo["gabarito"]["partes"][1]["valor"] == 10.0
