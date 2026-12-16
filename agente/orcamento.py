"""Orçamento de uma rodada de avaliação, em tokens e em minutos de relógio (ADR 0012). Corte automático."""
import time

from agente.tipos import Medidas

MAX_TOKENS_RODADA = 300_000   # hipótese inicial, a ajustar depois de medir
MAX_MINUTOS_RODADA = 30       # hipótese inicial
MAX_TURNOS_PERGUNTA = 6       # hipótese inicial


class OrcamentoRodada:
    def __init__(self, max_tokens: int = MAX_TOKENS_RODADA, max_minutos: float = MAX_MINUTOS_RODADA, relogio=time.monotonic):
        self.max_tokens, self.max_segundos, self._relogio = max_tokens, max_minutos * 60, relogio
        self._inicio = relogio()
        self.tokens = 0

    def registrar(self, m: Medidas) -> None:
        self.tokens += m.tokens_total

    @property
    def motivo_do_corte(self) -> str | None:
        if self.tokens >= self.max_tokens:
            return f"teto de tokens da rodada ({self.tokens} de {self.max_tokens})"
        if self._relogio() - self._inicio >= self.max_segundos:
            return f"teto de tempo da rodada ({self.max_segundos / 60:.0f} min)"
        return None
