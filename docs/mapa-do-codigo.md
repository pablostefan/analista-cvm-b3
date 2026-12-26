# Mapa do código

- `ingestao/`: download, parsers e carga no SQLite. `mcp_server/`: `calculos.py` (números), `consultas.py` (lógica das ferramentas, sem SDK), `servidor.py` (registro fino), `medir.py` (latência). `agente/`: adaptador do `claude -p` (`headless.py`), interface `ClienteAgente` (`tipos.py`), prompt, validação e trace (`avaliar.py`), orçamento (`orcamento.py`), cliente falso para testes; sem chave de API (ADR 0011). `avaliacao/`: conjunto do marco 3 (`gerar_marco3.py`) e `rodar.py`.
