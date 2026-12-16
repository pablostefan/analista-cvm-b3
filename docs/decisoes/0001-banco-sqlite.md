# 0001. Banco local em SQLite (biblioteca padrão)
Status: aceita (reavaliar no marco 5)
**Contexto.** Amostra pequena (dezenas de fundos, 10 companhias), consultas por chave e período.
**Decisão.** SQLite via `sqlite3` da biblioteca padrão.
**Alternativas.** DuckDB: melhor para varredura analítica de milhões de linhas, mas adiciona dependência.
**Base.** Medição do marco 1: carga fria de 25,3 s e banco de 4,4 MB, mesmo lendo 6 milhões de linhas do informe (ver `docs/diario.md`). Não há evidência de gargalo.
**Consequências.** Zero dependência. Se a amostra crescer e a consulta ficar lenta, medir e trocar por DuckDB num novo ADR.
