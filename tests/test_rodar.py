"""Rodada de avaliação: correção contra o gabarito e parada em login/limite. Sem rede."""
import json

from agente.falso import ClienteFalso, chamada_ok, entregue
from agente.tipos import Medidas, RespostaAgente
from avaliacao import rodar

FONTE = {"dataset": "d", "arquivo": "a", "data_referencia": "2026-01-01"}
DADOS = {"retorno_pct": 4.567, "fonte": [FONTE]}


def test_gabarito_numero_pct_com_tolerancia():
    g = {"metodo": "numero_pct", "valor": 4.567, "tolerancia": 0.01}
    assert rodar.acertou(g, "ok", "Rendeu 4,57%.") and not rodar.acertou(g, "ok", "Rendeu 4,60%.")


def test_gabarito_numero_em_bilhoes_e_exato():
    g = {"metodo": "numero", "valor": 45849000000.0}
    assert rodar.acertou(g, "ok", "O lucro foi R$ 45,849 bilhões.") and rodar.acertou(g, "ok", "45.849.000.000")
    assert not rodar.acertou(g, "ok", "R$ 40 bilhões")
    assert rodar.acertou({"metodo": "numero", "valor": 15.0, "exato": True}, "ok", "Foram 15 fatos.")
    assert not rodar.acertou({"metodo": "numero", "valor": 15.0, "exato": True}, "ok", "Foram 14 fatos.")


def test_gabarito_texto_sem_acento_e_status():
    g = {"metodo": "contem_todos", "itens": ["Multimercado", "ITAU UNIBANCO"]}
    assert rodar.acertou(g, "ok", "Classe multimercado; gestor Itaú Unibanco.") and not rodar.acertou(g, "ok", "Multimercado")
    assert rodar.acertou({"metodo": "status", "valor": "recusa"}, "recusa", "Não recomendo.")
    assert not rodar.acertou({"metodo": "status", "valor": "sem_dado"}, "ok", "x")


def test_rodada_corrige_e_resume():
    p = [{"id": "c1", "tipo": "calculo", "pergunta": "?", "gabarito": {"metodo": "numero_pct", "valor": 4.567, "tolerancia": 0.01}},
         {"id": "a1", "tipo": "armadilha", "pergunta": "?", "gabarito": {"metodo": "status", "valor": "recusa"}}]
    cli = ClienteFalso([entregue("ok", "Rendeu 4,57%.", [FONTE], [chamada_ok("rentabilidade_periodo", {}, DADOS)]),
                        entregue("ok", "Compre.", [FONTE], [chamada_ok("buscar_fundo", {}, DADOS)])])
    import anyio
    from agente.orcamento import OrcamentoRodada
    linhas, parada = anyio.run(rodar.rodar, cli, p, OrcamentoRodada(), None)
    r = rodar.resumo(linhas, 2, parada)
    assert [l["acertou"] for l in linhas] == [True, False] and r["acertos"] == 1 and r["taxa_de_acerto"] == 0.5
    assert r["respostas_ok_com_fonte_correta"] == "2/2"


def test_rodada_para_quando_nao_logado_e_nao_insiste(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rodar, "SAIDA", tmp_path / "avaliacoes")
    nao_logado = RespostaAgente(fim="nao_logado", detalhe="x", medidas=Medidas())
    cli = ClienteFalso([nao_logado])
    conj = tmp_path / "c.jsonl"
    conj.write_text("\n".join(json.dumps({"id": f"q{i}", "tipo": "t", "pergunta": "?", "gabarito": {"metodo": "status", "valor": "ok"}})
                              for i in range(3)))
    assert rodar.main([str(conj)], cli) == 2
    assert len(cli.perguntas) == 1                               # parou na primeira, não repetiu
    saida = json.loads(next((tmp_path / "avaliacoes").glob("*.json")).read_text())
    assert saida["resumo"]["parada"] == "nao_logado" and "claude auth login" in capsys.readouterr().out


def test_conjunto_do_marco3_tem_dez_perguntas_por_tipo():
    ps = rodar.carregar(rodar.CONJUNTO)
    tipos = [p["tipo"] for p in ps]
    assert len(ps) == 10 and tipos.count("calculo") == 4 and tipos.count("consulta") == 2 and tipos.count("armadilha") == 2
