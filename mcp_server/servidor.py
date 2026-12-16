"""Servidor MCP (esqueleto). Requer: pip install -e '.[mcp]'. Ferramentas reais entram no marco 2."""
from mcp.server.fastmcp import FastMCP

from mcp_server import calculos

mcp = FastMCP("analista-cvm-b3")


@mcp.tool()
def rentabilidade_periodo(cota_inicial: float, cota_final: float) -> dict:
    """Retorno simples entre duas cotas. Fonte: informe diário da CVM (informada pelo chamador)."""
    return {"retorno": calculos.rentabilidade(cota_inicial, cota_final)}


if __name__ == "__main__":
    mcp.run()
