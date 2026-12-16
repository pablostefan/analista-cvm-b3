"""Agente com cliente de modelo falso, mas com as ferramentas MCP de verdade (em processo, banco sintético)."""
import anyio
import pytest

pytest.importorskip("mcp")
from mcp import Client  # noqa: E402

from agente import agente as ag  # noqa: E402
from agente.custo import Orcamento  # noqa: E402
from agente.falso import ClienteFalso, chamada, passo  # noqa: E402
from agente.ferramentas import FerramentasMCP  # noqa: E402
from agente.verificar import numeros_sem_origem  # noqa: E402
from mcp_server import servidor  # noqa: E402
from tests.sintetico import FUNDO, popular  # noqa: E402


@pytest.fixture
def banco(tmp_path, con, monkeypatch):
    popular(con)
    monkeypatch.setenv("ANALISTA_DB", str(tmp_path / "t.db"))


def rodar(roteiro):
    modelo = ClienteFalso(roteiro)

    async def go():
        async with Client(servidor.mcp) as cliente:
            ferr = await FerramentasMCP.criar(cliente)
            return await ag.executar("p", modelo, ferr, Orcamento(2.0))
    return anyio.run(go), modelo


def test_pergunta_de_calculo_ponta_a_ponta_com_ferramenta_real(banco):
    args = {"cnpj": FUNDO, "data_inicio": "2026-03-02", "data_fim": "2026-03-06"}
    fonte = {"dataset": "Informe diário de fundos (CVM)", "arquivo": "CVM, inf_diario_202603.zip", "data_referencia": "2026-03-06"}
    r, modelo = rodar([passo(chamada("rentabilidade_periodo", args)),
                       passo(chamada(ag.ENTREGA, {"status": "ok", "resposta": "O fundo rendeu 10,00% entre 2026-03-02 e 2026-03-06.",
                                                  "fontes": [fonte]}, "e1"))])
    assert r.fim == "entregue" and r.status == "ok"
    assert numeros_sem_origem(r.resposta, r.resultados) == []
    assert {t["name"] for t in modelo.chamadas[0]["ferramentas"]} >= {"buscar_fundo", "buscar_documento", ag.ENTREGA}


def test_fundo_inexistente_volta_como_erro_e_o_agente_entrega_sem_dado(banco):
    r, modelo = rodar([passo(chamada("rentabilidade_periodo", {"cnpj": "11.222.333/0001-81", "data_inicio": "2026-03-02", "data_fim": "2026-03-06"})),
                       passo(chamada(ag.ENTREGA, {"status": "sem_dado", "resposta": "Esse fundo não está na base.", "fontes": []}, "e1"))])
    assert r.fim == "entregue" and r.status == "sem_dado" and r.chamadas[0]["erro"] is True
    assert "não está na base" in modelo.chamadas[1]["mensagens"][-1]["content"][0]["content"]
