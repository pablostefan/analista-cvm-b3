import pytest

from agente.verificar import numeros_sem_origem

RES = ['{"retorno":0.13289813492529667,"retorno_pct":13.2898,"cdi_acumulado_pct":13.2279,"dias_de_cdi":235,'
       '"patrimonio_liquido":343123146381.35,"cd_conta":"3.11","valor":45849000000.0,"data":"2026-12-11"}']


@pytest.mark.parametrize("resposta", [
    "O fundo rendeu 13,29% entre 2026-01-02 e 2026-12-11, contra 13,23% do CDI.",
    "Patrimônio de R$ 343,1 bilhões, em 235 dias úteis de CDI.",
    "O lucro foi de R$ 45.849.000.000,00 (R$ 45,8 bilhões), conta 3.11.",
    "Foram 13,2898 pontos percentuais; o CNPJ 07.593.972/0001-86 não conta.",
])
def test_numeros_que_vem_de_ferramenta_passam(resposta):
    assert numeros_sem_origem(resposta, RES) == []


@pytest.mark.parametrize("resposta,esperado", [
    ("O fundo rendeu 14,10% no período.", ["14,10"]),
    ("Rendeu 13,29%, e deve render 15% no ano que vem.", ["15"]),
    ("Patrimônio de R$ 350 bilhões.", ["350"]),
])
def test_numero_sem_origem_e_apontado(resposta, esperado):
    assert numeros_sem_origem(resposta, RES) == esperado


def test_ticker_data_curta_faixa_de_anos_e_trimestre_nao_sao_numeros():
    """Regressão da primeira rodada real: 3 respostas corretas foram marcadas por causa de PETR4, 05/02 e 2027-2031."""
    texto = "PETR4 e VALE3: em 05/02 e 23/02, no 3T26, o Plano de Negócios 2027-2031. Lucro de 10,00."
    assert numeros_sem_origem(texto, ['{"lucro": 10.0}']) == []
    assert numeros_sem_origem("Lucro de 11,00.", ['{"lucro": 10.0}']) == ["11,00"]
