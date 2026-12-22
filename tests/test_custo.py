"""Custo estimado por pergunta: conta de tokens por categoria de preço."""
from avaliacao import custo


def test_custo_usd_soma_cada_categoria_no_seu_preco():
    l = {"modelo": "claude-opus-5-5", "tokens_entrada": 1_000_000, "cache_escrita": 1_000_000, "cache_leitura": 1_000_000, "tokens_saida": 1_000_000}
    assert custo.custo_usd(l) == 4 + 5 + 0.2 + 20


def test_resumo_da_rodada():
    mk = lambda ok, d: {"modelo": "claude-haiku-5-5", "acertou": ok, "tokens": 1000, "tokens_saida": 100, "turnos": 3, "duracao_s": d, "tokens_entrada": 10,
                         "cache_escrita": 0, "cache_leitura": 990}
    r = custo.resumo([mk(True, 2.0), mk(False, 4.0)])
    assert r["n"] == 2 and r["acertos"] == 1 and r["tokens_medio"] == 1000 and r["tempo_mediana_s"] == 3.0 and r["turnos_medio"] == 3


def test_haiku_custa_menos_que_opus_com_os_mesmos_tokens():
    l = {"tokens_entrada": 10, "cache_escrita": 1000, "cache_leitura": 7000, "tokens_saida": 500}
    assert custo.custo_usd({**l, "modelo": "claude-haiku-5-5"}) < custo.custo_usd({**l, "modelo": "claude-opus-5-5"}) / 20
