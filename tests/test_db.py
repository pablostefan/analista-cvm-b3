from ingestao.db import abrir


def test_esquema_cria_tabelas(tmp_path):
    con = abrir(tmp_path / "t.db")
    nomes = {r[0] for r in con.execute("select name from sqlite_master where type='table'")}
    assert {"fundo", "cota", "cdi"} <= nomes
