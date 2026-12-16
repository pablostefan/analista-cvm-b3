"""Conferência de números: todo número da resposta tem de vir de uma chamada de ferramenta.

É uma heurística, não prova: confere se cada número escrito na resposta aparece, em alguma escala usual
(fração para percentual, reais para milhões ou bilhões), nos resultados das ferramentas, com a precisão
com que foi escrito. Datas e CNPJ são tirados antes. Número errado que coincide com outro número dos
resultados passa; por isso o diário revisa à mão o que a heurística marca e o que ela deixa passar.
"""
import re

# Datas (ISO, dd/mm/aaaa, dd/mm), CNPJ, ticker (PETR4), faixa de anos (2027-2031) e trimestre (3T26) não são números de valor.
_IGNORAR = re.compile(r"\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4}|\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}"
                      r"|\b\d{2}/\d{2}\b|\b[A-Z]{4}\d{1,2}\b|\b\d{4}-\d{4}\b|\b\d[TQ]\d{2}\b|\b(?:dias?|mes(?:es)?) \d{1,2}\b")
_NUMERO_TEXTO = re.compile(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?")
_NUMERO_JSON = re.compile(r"-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?")
_ESCALAS = (1, 100, 1e-3, 1e-6, 1e-9, 1e-12)


def _ler(token: str) -> tuple[float, int]:
    """Número escrito em português -> (valor, casas decimais escritas)."""
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?", token):
        token = token.replace(".", "")
    token = token.replace(",", ".")
    casas = len(token.split(".")[1]) if "." in token else 0
    return float(token), casas


def numeros_da_resposta(texto: str) -> list[tuple[str, float, int]]:
    limpo = _IGNORAR.sub(" ", texto)
    return [(t, *_ler(t)) for t in _NUMERO_TEXTO.findall(limpo)]


def numeros_das_ferramentas(resultados: list[str]) -> list[float]:
    return [float(t) for r in resultados for t in _NUMERO_JSON.findall(r)]


def confere(valor: float, casas: int, fontes: list[float]) -> bool:
    tol = 10.0 ** -casas
    return any(abs(abs(v) * k - valor) <= tol for v in fontes for k in _ESCALAS)   # o sinal é conferido à parte: "caiu 5,06%" vem de -5.06


def numeros_sem_origem(resposta: str, resultados_de_ferramentas: list[str]) -> list[str]:
    """Números escritos na resposta que nenhum resultado de ferramenta explica."""
    fontes = numeros_das_ferramentas(resultados_de_ferramentas)
    return [t for t, v, c in numeros_da_resposta(resposta) if not confere(v, c, fontes)]
