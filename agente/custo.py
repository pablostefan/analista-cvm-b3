"""Custo estimado por chamada (tokens × preço do arquivo versionado) e teto de gasto da rodada."""
import json
from pathlib import Path

from agente.modelo import Uso

PRECOS = Path(__file__).with_name("precos.json")


def carregar_precos(caminho: Path = PRECOS) -> dict:
    return json.loads(Path(caminho).read_text(encoding="utf-8"))


def custo_usd(uso: Uso, precos: dict) -> float:
    """Preço da faixa escolhida pelo tamanho do prompt da chamada; valores são US$ por milhão de tokens."""
    faixa = next(f for f in precos["faixas"]
                 if f["ate_tokens_prompt"] is None or uso.tokens_prompt <= f["ate_tokens_prompt"])
    return (uso.entrada * faixa["entrada"] + uso.saida * faixa["saida"]
            + uso.cache_leitura * faixa["cache_leitura"] + uso.cache_escrita * faixa["cache_escrita"]) / 1e6


class Orcamento:
    """Soma o gasto da rodada. Quem usa consulta `esgotado` antes de cada chamada ao modelo."""

    def __init__(self, teto_usd: float):
        self.teto_usd, self.gasto_usd = teto_usd, 0.0

    def registrar(self, valor: float) -> None:
        self.gasto_usd += valor

    @property
    def esgotado(self) -> bool:
        return self.gasto_usd >= self.teto_usd
