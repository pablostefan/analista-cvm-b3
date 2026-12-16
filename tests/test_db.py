def test_esquema_cria_tabelas(con):
    nomes = {r[0] for r in con.execute("select name from sqlite_master where type='table'")}
    assert {"fundo", "cota", "cdi", "companhia", "ticker", "demonstracao", "cotacao", "documento"} <= nomes
