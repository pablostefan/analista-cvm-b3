"""Cálculos determinísticos. Todo número que o agente fala vem daqui, nunca do modelo."""
from math import prod


def rentabilidade(cota_inicial: float, cota_final: float) -> float:
    """Retorno simples no período, como fração (0.10 = 10%)."""
    if cota_inicial <= 0 or cota_final <= 0:
        raise ValueError("cotas devem ser positivas")
    return cota_final / cota_inicial - 1


def cdi_acumulado(taxas_diarias: list[float]) -> float:
    """CDI acumulado no período a partir das taxas diárias (frações)."""
    if not taxas_diarias:
        raise ValueError("sem taxas de CDI no período")
    return prod(1 + t for t in taxas_diarias) - 1


def percentual_do_cdi(retorno_fundo: float, cdi: float) -> float:
    """Retorno do fundo como percentual do CDI (1.10 = 110% do CDI)."""
    if cdi == 0:
        raise ValueError("CDI acumulado igual a zero")
    return retorno_fundo / cdi


def em_percentual(fracao: float) -> float:
    """Fração em pontos percentuais, com 4 casas (0.1329 vira 13.29)."""
    return round(fracao * 100, 4)
