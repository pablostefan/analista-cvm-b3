# mcp_server/

Cálculos determinísticos e as ferramentas que o agente usa, expostas por um servidor MCP (stdio) **somente leitura**. Toda saída traz `fonte`.

| Arquivo | Papel |
|---|---|
| `calculos.py` | rentabilidade, CDI acumulado, percentual do CDI (funções puras) |
| `consultas.py` | as cinco ferramentas, validação de entrada e erros claros (`ErroFerramenta`) |
| `servidor.py` | registro fino das ferramentas no servidor MCP |
| `busca.py` | busca por palavra-chave em trechos do texto dos fatos relevantes (FTS5 com bm25), marco 5; ainda não ligada ao servidor |
| `medir.py` | mede a latência por chamada via stdio |

Ferramentas: `buscar_fundo`, `rentabilidade_periodo`, `comparar_com_cdi`, `dados_companhia`, `buscar_documento`.

```bash
.venv/bin/python -m mcp_server.servidor   # lê dados/analista.db (ou o arquivo de ANALISTA_DB)
.venv/bin/python -m mcp_server.medir
```
