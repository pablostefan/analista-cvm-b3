"""Busca no texto dos fatos relevantes (marco 5): trechos, índice FTS5 e a regra de acerto."""
import pytest

from mcp_server import busca


def test_normalizar_junta_espacos_e_quebras():
    assert busca.normalizar("a  b\n\n  c\td ") == "a b c d"


def test_fatiar_cobre_o_texto_e_respeita_tamanho_e_sobreposicao():
    t = busca.normalizar(" ".join(f"palavra{i}" for i in range(400)))
    spans = busca.fatiar(t, 500, 100)
    assert spans[0][0] == 0 and spans[-1][1] == len(t)
    assert all(b - a <= 500 for a, b in spans)
    assert all(spans[i + 1][0] < spans[i][1] for i in range(len(spans) - 1))        # há sobreposição
    assert all(t[a] != " " and t[b - 1] != " " for a, b in spans)                    # corta em palavra inteira
    sem = busca.fatiar(t, 500, 0)
    assert all(sem[i + 1][0] >= sem[i][1] for i in range(len(sem) - 1))


def test_fatiar_texto_curto_vira_um_trecho():
    assert busca.fatiar("curto", 500, 100) == [(0, 5)]


def test_fatiar_recusa_sobreposicao_maior_ou_igual_ao_tamanho():
    with pytest.raises(ValueError):
        busca.fatiar("x" * 100, 50, 50)


DOCS = {"D1": "A companhia aprovou a distribuição de dividendos intercalares no valor de R$ 1,00 por ação. " * 3 + "Fim.",
        "D2": "O conselho aprovou o plano de negócios com investimentos em exploração e produção de petróleo. " * 3 + "Fim."}


def test_busca_acha_o_documento_certo_sem_depender_de_acento_nem_caixa():
    ix = busca.Indice(DOCS, tamanho=200, sobreposicao=0)
    r = ix.buscar("DISTRIBUIÇÃO de dividendos por ação", k=3)
    assert r and r[0]["protocolo"] == "D1"
    assert ix.buscar("petroleo exploracao", k=1)[0]["protocolo"] == "D2"


def test_consulta_com_sintaxe_de_fts5_nao_quebra():
    ix = busca.Indice(DOCS, tamanho=200, sobreposicao=0)
    assert isinstance(ix.buscar('dividendos" OR (NEAR AND * -', k=2), list)
    assert ix.buscar("", k=2) == [] and ix.buscar("de a o", k=2) == []                  # só palavras vazias


def test_trecho_devolvido_e_o_texto_original_no_intervalo():
    ix = busca.Indice(DOCS, tamanho=200, sobreposicao=0)
    r = ix.buscar("dividendos", k=1)[0]
    assert busca.normalizar(DOCS["D1"])[r["inicio"]:r["fim"]] == r["texto"]


def test_acerto_exige_metade_da_passagem_no_mesmo_documento():
    ouro = {"protocolo": "D1", "inicio": 100, "fim": 200}
    assert busca.acerta({"protocolo": "D1", "inicio": 0, "fim": 160}, ouro)         # cobre 60%
    assert not busca.acerta({"protocolo": "D1", "inicio": 0, "fim": 140}, ouro)     # cobre 40%
    assert not busca.acerta({"protocolo": "D2", "inicio": 0, "fim": 300}, ouro)     # outro documento


def test_filtro_por_documento_restringe_a_busca():
    ix = busca.Indice(DOCS, tamanho=200, sobreposicao=0)
    assert {r["protocolo"] for r in ix.buscar("aprovou", k=10, protocolos={"D2"})} == {"D2"}
    assert ix.buscar("aprovou", k=10, protocolos=set()) == []
