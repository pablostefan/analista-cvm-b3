"""Ferramentas do agente: as do servidor MCP, vistas por um cliente MCP. O laço só conhece `Ferramentas`."""
import json
from dataclasses import dataclass
from typing import Protocol


@dataclass
class ResultadoFerramenta:
    texto: str                      # o que o modelo lê (JSON ou a mensagem de erro)
    erro: bool                      # isError: o modelo pode se corrigir
    estruturado: dict | None = None  # structuredContent, para checar fontes e números


class Ferramentas(Protocol):
    def definicoes(self) -> list[dict]: ...
    async def chamar(self, nome: str, args: dict) -> ResultadoFerramenta: ...


class FerramentasMCP:
    """Usa um `mcp.Client` já aberto (stdio contra o servidor real, ou em processo nos testes)."""

    def __init__(self, cliente, definicoes: list[dict]):
        self._cliente, self._definicoes = cliente, definicoes

    @classmethod
    async def criar(cls, cliente) -> "FerramentasMCP":
        tools = (await cliente.list_tools()).tools
        return cls(cliente, [{"name": t.name, "description": t.description or "", "input_schema": t.input_schema}
                             for t in tools])

    def definicoes(self) -> list[dict]:
        return self._definicoes

    async def chamar(self, nome: str, args: dict) -> ResultadoFerramenta:
        r = await self._cliente.call_tool(nome, args)
        if r.is_error:
            return ResultadoFerramenta("".join(getattr(b, "text", "") for b in r.content), True)
        dados = r.structured_content
        texto = json.dumps(dados, ensure_ascii=False) if dados is not None else \
            "".join(getattr(b, "text", "") for b in r.content)
        return ResultadoFerramenta(texto, False, dados if isinstance(dados, dict) else None)
