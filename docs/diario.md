# Diário do projeto

Cada marco registra: data, o que foi feito, decisão, número medido, erro encontrado. Esta é a matéria-prima dos posts: nada aqui deve ser inventado.

## Marco 0: setup (2026-12-16)
**Feito**
- Estrutura de pastas, README, pyproject, .gitignore (sem chaves, sem dados no repositório).
- Funções puras de cálculo (rentabilidade no período e comparação com CDI) com testes unitários em dados sintéticos.
- Esqueleto de ingestão (SQLite), servidor MCP e script de avaliação.

**Decisões**
- Banco local: SQLite (biblioteca padrão). Motivo: zero dependência para começar. Reavaliar DuckDB se a consulta analítica ficar lenta.
- Cálculo separado do servidor MCP, para testar sem rede e sem SDK.

**Números**
- Testes unitários: 7 de 7 passando (cálculo de rentabilidade e CDI, esquema do banco). Cobertura ainda não medida.

**O que deu errado / limitações**
- O ambiente de setup não alcança dados.cvm.gov.br, www.b3.com.br nem api.bcb.gov.br (proxy bloqueou). Fontes não verificadas; ver docs/fontes.md.
- Ainda não há avaliação com gabarito: as 100 perguntas ficam para o marco 4.
