"""Registro das ferramentas no servidor MCP, em processo e com banco sintético."""
import json
import sqlite3

import anyio
import pytest

pytest.importorskip("mcp")
from mcp import Client  # noqa: E402

from mcp_server import servidor  # noqa: E402
from tests.sintetico import FUNDO, popular  # noqa: E402

TOOLS = {"buscar_fundo", "rentabilidade_periodo", "comparar_com_cdi", "dados_companhia", "buscar_documento"}


@pytest.fixture
def banco(tmp_path, con, monkeypatch):
    popular(con)
    con.commit()
    caminho = tmp_path / "t.db"  # o mesmo arquivo do fixture `con`
    monkeypatch.setenv("ANALISTA_DB", str(caminho))
    return caminho


def chamar(nome, args):
    async def go():
        async with Client(servidor.mcp) as cliente:
            return await cliente.call_tool(nome, args)
    return anyio.run(go)


def test_lista_cinco_ferramentas_com_schema_de_saida_e_fonte():
    async def go():
        async with Client(servidor.mcp) as cliente:
            return (await cliente.list_tools()).tools
    tools = anyio.run(go)
    assert {t.name for t in tools} == TOOLS
    for t in tools:
        assert t.output_schema is not None and "fonte" in t.output_schema["properties"], t.name
        assert "fonte" in t.output_schema["required"], t.name


def test_chamada_valida_devolve_estruturado_com_fonte(banco):
    r = chamar("rentabilidade_periodo", {"cnpj": FUNDO, "data_inicio": "2026-03-02", "data_fim": "2026-03-06"})
    assert not r.is_error
    assert r.structured_content["retorno"] == pytest.approx(0.10) and r.structured_content["fonte"]


@pytest.mark.parametrize("nome,args", [
    ("buscar_fundo", {"consulta": "acao"}),
    ("comparar_com_cdi", {"cnpj": FUNDO, "data_inicio": "2026-03-02", "data_fim": "2026-03-06"}),
    ("dados_companhia", {"identificador": "EMPA3"}),
    ("buscar_documento", {"identificador": "EMPA3", "data_inicio": "2026-01-01", "data_fim": "2026-12-31"}),
])
def test_cada_ferramenta_responde_com_fonte(banco, nome, args):
    r = chamar(nome, args)
    assert not r.is_error and r.structured_content["fonte"]


def test_erro_previsto_vira_is_error_com_mensagem_clara(banco):
    r = chamar("rentabilidade_periodo", {"cnpj": FUNDO, "data_inicio": "2026-06-01", "data_fim": "2026-06-30"})
    assert r.is_error and "sem dado para o período" in r.content[0].text


def test_argumento_de_tipo_errado_vira_is_error(banco):
    assert chamar("buscar_fundo", {"consulta": 123}).is_error


def test_banco_ausente_da_erro_claro(tmp_path, monkeypatch):
    monkeypatch.setenv("ANALISTA_DB", str(tmp_path / "nao_existe.db"))
    r = chamar("buscar_fundo", {"consulta": "x"})
    assert r.is_error and "banco de dados não encontrado" in r.content[0].text


def test_conexao_do_servidor_e_somente_leitura(banco):
    con = servidor.abrir_somente_leitura()
    with pytest.raises(sqlite3.OperationalError, match="readonly"):
        con.execute("DELETE FROM fundo")
    with pytest.raises(sqlite3.OperationalError):
        con.execute("CREATE TABLE x (a)")
    con.close()
    # e o banco continua intacto
    check = sqlite3.connect(banco)
    assert check.execute("SELECT COUNT(*) FROM fundo").fetchone()[0] == 2
    check.close()


def test_buscar_no_texto_so_existe_quando_a_pasta_de_textos_e_informada(tmp_path, con):
    """Braço com busca no texto (marco 5): o servidor em outro processo registra a ferramenta só com ANALISTA_TEXTOS."""
    import sys
    from mcp import StdioServerParameters
    from mcp.client.stdio import stdio_client  # noqa: F401
    popular(con)
    con.commit()
    textos = tmp_path / "txt"
    textos.mkdir()
    (textos / "P1.txt").write_text("A administração aprovou dividendos extraordinários por ação. " * 5)

    def ferramentas(extra):
        params = StdioServerParameters(command=sys.executable, args=["-m", "mcp_server.servidor"], cwd=str(servidor._RAIZ),
                                       env={"PATH": "/usr/bin:/bin", "ANALISTA_DB": str(tmp_path / "t.db"), "PYTHONPATH": str(servidor._RAIZ), **extra})

        async def go():
            async with Client(params) as cli:
                nomes = {t.name for t in (await cli.list_tools()).tools}
                r = await cli.call_tool("buscar_no_texto", {"identificador": "EMPA3", "consulta": "dividendos por ação",
                                                            "data_inicio": "2026-01-01", "data_fim": "2026-12-31"}) if "buscar_no_texto" in nomes else None
                return nomes, r
        return anyio.run(go)

    nomes, r = ferramentas({})
    assert nomes == TOOLS and r is None
    nomes, r = ferramentas({"ANALISTA_TEXTOS": str(textos)})
    assert nomes == TOOLS | {"buscar_no_texto"} and not r.is_error
    assert r.structured_content["trechos"][0]["protocolo"] == "P1" and r.structured_content["fonte"]
