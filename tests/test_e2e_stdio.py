"""Ponta a ponta: sobe o servidor por stdio, chama cada ferramenta uma vez contra o banco real do marco 1."""
import hashlib
import json
import sqlite3
from pathlib import Path

import anyio
import pytest

pytest.importorskip("mcp")
from mcp import Client  # noqa: E402

from mcp_server.medir import BANCO, RAIZ, chamadas_exemplo, parametros  # noqa: E402

pytestmark = pytest.mark.skipif(not BANCO.exists(), reason="banco real ausente: rode python -m ingestao.executar")


def sha(caminho: Path) -> str:
    return hashlib.sha256(caminho.read_bytes()).hexdigest()


def test_cada_ferramenta_uma_vez_pelo_stdio():
    antes = sha(BANCO)
    chamadas = chamadas_exemplo(BANCO)

    async def go():
        async with Client(parametros(BANCO)) as cliente:
            return {nome: await cliente.call_tool(nome, args) for nome, args in chamadas}
    r = anyio.run(go)

    assert set(r) == {"buscar_fundo", "rentabilidade_periodo", "comparar_com_cdi", "dados_companhia", "buscar_documento"}
    for nome, res in r.items():
        assert not res.is_error, (nome, res.content)
        assert res.structured_content["fonte"], nome
        assert all(f["dataset"] and f["arquivo"] for f in res.structured_content["fonte"]), nome

    # gabarito independente: conta feita direto no SQL, sem passar pelo código das ferramentas
    rent = r["rentabilidade_periodo"].structured_content
    con = sqlite3.connect(f"{BANCO.as_uri()}?mode=ro", uri=True)
    c0, c1 = (con.execute("SELECT valor_cota FROM cota WHERE cnpj=? AND data=?", (rent["cnpj"], d)).fetchone()[0]
              for d in (rent["data_inicio_efetiva"], rent["data_fim_efetiva"]))
    con.close()
    assert rent["retorno"] == pytest.approx(c1 / c0 - 1, rel=1e-12)

    # e o mesmo número que a verificação do marco 1 gravou
    medicao = RAIZ / "dados" / "medicao_marco1.json"
    if medicao.exists():
        v = json.loads(medicao.read_text())["verificacao"]
        assert r["comparar_com_cdi"].structured_content["percentual_do_cdi_pct"] == pytest.approx(
            v["percentual_do_cdi"] * 100, abs=0.01)

    assert sha(BANCO) == antes, "o servidor alterou o banco"
