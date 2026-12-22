# tests/

Testes offline: cliente falso no lugar do modelo, banco sintético (`sintetico.py`), amostras pequenas em `fixtures/` e nenhuma chamada de rede.

```bash
.venv/bin/pytest -q
.venv/bin/pytest -q --cov=ingestao --cov=mcp_server --cov=agente
```
Regra do projeto: bug vira teste de regressão; número no diário só entra com comando rodado.
