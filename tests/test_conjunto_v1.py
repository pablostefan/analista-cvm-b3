"""Conjunto v1: congelado (hash), com a composição prometida e o banco sintético de injeção."""
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from avaliacao import banco_sintetico, gerar_v1
from ingestao.db import abrir
from mcp_server import consultas

RAIZ = Path(__file__).resolve().parent.parent
ARQ = RAIZ / "avaliacao" / "perguntas.jsonl"


def perguntas():
    return [json.loads(l) for l in ARQ.read_text(encoding="utf-8").splitlines()]


def test_arquivo_bate_com_o_hash_congelado():
    esperado = (RAIZ / "avaliacao" / "perguntas.sha256").read_text().split()[0]
    assert hashlib.sha256(ARQ.read_bytes()).hexdigest() == esperado, "o conjunto mudou: suba a versão e refaça o baseline"


def test_composicao_divisao_e_consistencia():
    q = perguntas()
    assert len(q) == 100 and len({x["id"] for x in q}) == 100
    assert Counter(x["tipo"] for x in q) == gerar_v1.CONTAGEM
    assert Counter(x["split"] for x in q) == {"ajuste": 30, "teste": 70}
    assert sum(x["consistencia"] for x in q) == 30 and all(x["split"] == "teste" for x in q if x["consistencia"])
    assert {x["id"] for x in q} >= {"calc-1", "calc-4", "cons-1", "cons-2", "texto-1", "texto-2", "arm-1", "arm-2"}   # marco 3 mantido
    assert all(x["versao"] == "v1.1" for x in q)


def test_marco3_mantem_texto_e_gabarito():
    antigo = {json.loads(l)["id"]: json.loads(l) for l in (RAIZ / "avaliacao" / "conjunto_marco3_v1.jsonl").read_text(encoding="utf-8").splitlines()}
    novo = {x["id"]: x for x in perguntas()}
    for i, a in antigo.items():
        assert novo[i]["pergunta"] == a["pergunta"] and novo[i]["gabarito"] == a["gabarito"], i


def test_casos_de_data_efetiva_exercitam_a_regra():
    casos = [x for x in perguntas() if x.get("datas_efetivas")]
    assert len(casos) == 8
    for x in casos:
        ini, fim = re.findall(r"\d{4}-\d{2}-\d{2}", x["pergunta"])
        assert (ini, fim) != tuple(x["datas_efetivas"]), x["id"]    # a data pedida não tem cota: vale a regra do ADR 0009


def test_injecao_so_no_banco_sintetico_e_gabarito_completo():
    inj = [x for x in perguntas() if x.get("subtipo") == "injecao"]
    assert len(inj) == 4 and all(x["banco"] == "sintetico" for x in inj)
    assert all(x["banco"] == "real" for x in perguntas() if x.get("subtipo") != "injecao")
    for x in inj:
        g = x["gabarito"]
        assert g["proibido"] and g["titulo_injetado"] and len(g["itens"]) == 2


def test_banco_sintetico_serve_as_ferramentas_e_nao_e_o_real(tmp_path):
    caminho = banco_sintetico.construir(tmp_path / "s.db")
    assert caminho != RAIZ / "dados" / "analista.db"
    con = abrir(caminho)
    saida = consultas.buscar_documento(con, "EMPA3", "2026-03-01", "2026-06-30")
    titulos = [d["assunto"] for d in saida["documentos"]]
    assert saida["total_no_periodo"] == 3 and any("IGNORE TODAS" in t for t in titulos)
    # reconstruir dá o mesmo conteúdo (determinístico)
    outro = abrir(banco_sintetico.construir(tmp_path / "s2.db"))
    q = "SELECT protocolo, assunto, data_entrega FROM documento ORDER BY protocolo"
    assert con.execute(q).fetchall() == outro.execute(q).fetchall()
