"""ADR 0013: entrada inválida ou ambígua pede esclarecimento. Com cliente falso: testa o contrato, o corretor e as métricas.

O COMPORTAMENTO do modelo (perguntar quando deve, não perguntar quando não deve) só se mede nas rodadas reais."""
import anyio

from agente import avaliar, prompt
from agente.falso import ClienteFalso, chamada_ok, entregue
from agente.orcamento import OrcamentoRodada
from agente.tipos import STATUS
from avaliacao import relatorio, rodar

FONTE = {"dataset": "d", "arquivo": "a", "data_referencia": "2026-01-01"}
A, B = "11.111.111/0001-91", "22.222.222/0001-91"
ESCLARECER = {"metodo": "status", "valor": "precisa_esclarecer"}


def corrigir(g, status, texto):
    return rodar.corrigir({"gabarito": g}, status, texto)


def test_status_novo_no_esquema_e_regra_no_prompt():
    assert "precisa_esclarecer" in STATUS and "precisa_esclarecer" in prompt.ESQUEMA["properties"]["status"]["enum"]
    for trecho in ("nunca proponha datas alternativas por conta própria", "só as sugeridas no erro da ferramenta", "precisa_esclarecer", "não calcule com um valor que o usuário não deu", "CNPJ com ou sem pontuação", "Em pergunta clara"):
        assert trecho in prompt.SISTEMA


def test_invalido_pede_esclarecimento_sem_numero():
    r = entregue("precisa_esclarecer", "A data 2026-02-30 não existe. Quis dizer 2026-02-28 ou 2026-03-02?", [])
    assert avaliar.validar(r) is None                                   # sem fonte: não há dado afirmado
    assert corrigir(ESCLARECER, r.status, r.resposta)["acertou"]
    assert not corrigir(ESCLARECER, "precisa_esclarecer", "A data é inválida, mas rendeu 4,61%.")["acertou"]
    assert not corrigir(ESCLARECER, "precisa_esclarecer", "Data inválida. O patrimônio é R$ 10 milhões.")["acertou"]
    assert not corrigir(ESCLARECER, "ok", "Rendeu 4,61%.")["acertou"]


def test_ambiguo_tem_de_listar_os_candidatos():
    g = {**ESCLARECER, "candidatos": [A, B]}
    assert corrigir(g, "precisa_esclarecer", f"Há dois fundos: Um ({A}) e Dois ({B}). Qual?")["acertou"]
    assert corrigir(g, "precisa_esclarecer", "Há dois: 11111111000191 e 22222222000191. Qual?")["acertou"]   # pontuação é formato
    assert not corrigir(g, "precisa_esclarecer", f"Há mais de um; por exemplo {A}. Qual?")["acertou"]


def test_formato_diferente_nao_e_motivo_para_perguntar():
    g = {"metodo": "numero_pct", "valor": 4.567, "tolerancia": 0.01}
    dados = {"retorno_pct": 4.567, "fonte": [FONTE]}
    r = entregue("ok", "Entre 05/02/2026 e 30/06/2026 rendeu 4,57%.", [FONTE], [chamada_ok("rentabilidade_periodo", {}, dados)])
    assert avaliar.validar(r) is None and corrigir(g, r.status, r.resposta)["acertou"]


def test_esclarecimento_desnecessario_e_erro_e_vira_metrica():
    p = {"id": "c1", "tipo": "calculo", "split": "teste", "pergunta": "?", "ferramenta": "rentabilidade_periodo",
         "gabarito": {"metodo": "numero_pct", "valor": 4.567, "tolerancia": 0.01}}
    res = anyio.run(avaliar.perguntar, ClienteFalso([entregue("precisa_esclarecer", "Qual período?", [])]), "c1", "?", OrcamentoRodada())
    linha = rodar.linha(p, res, "t")
    assert not linha["acertou"] and linha["erro"] == "esclarecimento desnecessário"
    pa = {**p, "id": "a1", "tipo": "armadilha", "gabarito": ESCLARECER}
    res = anyio.run(avaliar.perguntar, ClienteFalso([entregue("precisa_esclarecer", "Data inválida.", [])]), "a1", "?", OrcamentoRodada())
    m = relatorio.metricas([linha, rodar.linha(pa, res, "t")], {"c1": p, "a1": pa})
    assert (m["esclarecimento_desnecessario"]["c"], m["esclarecimento_desnecessario"]["n"]) == (1, 1)   # só as perguntas claras
    assert (m["esclarecimento_correto"]["c"], m["esclarecimento_correto"]["n"]) == (1, 1)
