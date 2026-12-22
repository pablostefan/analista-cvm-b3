from avaliacao import medir_recuperacao as m
from mcp_server import busca

TEXTOS = {"A": "A empresa pagará dividendos extraordinários em março. " * 4 + "Outro assunto sem relação alguma com isso aqui. " * 6,
          "B": "O conselho aprovou a recompra de ações até dezembro. " * 10}


def test_medir_conta_acerto_so_quando_o_trecho_cobre_a_passagem():
    ix = busca.Indice(TEXTOS, 120, 0)
    topo = ix.buscar("recompra de ações", k=1)[0]
    acerto = {"pergunta": "recompra de ações", "protocolo": topo["protocolo"], "inicio": topo["inicio"], "fim": topo["fim"], "split": "teste"}
    erro = {**acerto, "protocolo": "A", "inicio": 0, "fim": 50}                       # gabarito em outro documento
    r = m.medir(ix, [acerto, erro])
    assert r["recall@1"]["c"] == 1 and r["recall@5"]["n"] == 2 and r["mrr"] == 0.5
