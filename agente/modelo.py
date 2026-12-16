"""Interface mínima do modelo. O laço do agente só conhece isto; a rede fica em `ClienteAnthropic`."""
import os
from dataclasses import dataclass, field
from typing import Protocol

MODELO = "claude-haiku-5-5"


class SemChave(Exception):
    """A variável ANTHROPIC_API_KEY não existe no ambiente."""


@dataclass
class Uso:
    entrada: int = 0
    saida: int = 0
    cache_leitura: int = 0
    cache_escrita: int = 0

    @property
    def tokens_prompt(self) -> int:
        return self.entrada + self.cache_leitura + self.cache_escrita


@dataclass
class RespostaModelo:
    conteudo: list[dict]          # blocos: text, tool_use, thinking... (devolvidos como vieram)
    parada: str                   # end_turn, tool_use, max_tokens, refusal...
    uso: Uso = field(default_factory=Uso)


class ClienteModelo(Protocol):
    async def responder(self, sistema: str, mensagens: list[dict], ferramentas: list[dict],
                        max_tokens: int) -> RespostaModelo: ...


class ClienteAnthropic:
    """Chamada real à API (SDK oficial). A chave vem só de ANTHROPIC_API_KEY e nunca é guardada nem registrada."""

    def __init__(self, modelo: str = MODELO, esforco: str = "low"):
        if not os.environ.get("ANTHROPIC_API_KEY"):
            raise SemChave("a variável de ambiente ANTHROPIC_API_KEY não está definida")
        import anthropic  # import tardio: os testes e o cliente falso não precisam do SDK
        self._cliente = anthropic.AsyncAnthropic()
        self.modelo, self.esforco = modelo, esforco

    async def responder(self, sistema, mensagens, ferramentas, max_tokens) -> RespostaModelo:
        r = await self._cliente.messages.create(
            model=self.modelo, max_tokens=max_tokens, system=sistema, messages=mensagens,
            tools=ferramentas, output_config={"effort": self.esforco})
        u = r.usage
        return RespostaModelo(
            conteudo=[b.model_dump(mode="json", exclude_none=True) for b in r.content],
            parada=r.stop_reason or "",
            uso=Uso(u.input_tokens, u.output_tokens,
                    getattr(u, "cache_read_input_tokens", 0) or 0,
                    getattr(u, "cache_creation_input_tokens", 0) or 0))
