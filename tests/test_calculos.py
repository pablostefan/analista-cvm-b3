import pytest

from mcp_server.calculos import cdi_acumulado, percentual_do_cdi, rentabilidade


def test_rentabilidade_simples():
    assert rentabilidade(10.0, 11.0) == pytest.approx(0.10)


def test_rentabilidade_negativa():
    assert rentabilidade(10.0, 9.0) == pytest.approx(-0.10)


def test_rentabilidade_rejeita_cota_invalida():
    with pytest.raises(ValueError):
        rentabilidade(0, 1)


def test_cdi_acumulado_composto():
    assert cdi_acumulado([0.01, 0.01]) == pytest.approx(0.0201)


def test_cdi_sem_dados():
    with pytest.raises(ValueError):
        cdi_acumulado([])


def test_percentual_do_cdi():
    assert percentual_do_cdi(0.011, 0.01) == pytest.approx(1.10)
