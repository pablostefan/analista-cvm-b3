# analista-cvm-b3

Agente de IA que responde perguntas sobre fundos e companhias abertas brasileiras usando só dados públicos da CVM, da B3 e do Banco Central. Todo número é calculado por ferramenta e toda resposta cita a fonte.

> **Status:** marco 1 de 8 concluído (dados). O agente ainda não existe: hoje o repositório entrega a ingestão, o banco local e os cálculos. Veja o [diário](docs/diario.md).

## O que ele faz
- Responde perguntas em português com fonte citada
- Recusa quando não há dado e nunca recomenda compra ou venda

## Como funciona

```mermaid
flowchart LR
    CVM[CVM<br/>fundos, DFP, IPE] --> ING[ingestao/<br/>baixa, normaliza, carrega]
    BCB[Banco Central<br/>CDI] --> ING
    B3[B3<br/>COTAHIST] --> ING
    ING --> DB[(SQLite<br/>dados/analista.db)]
    DB --> MCP[mcp_server/<br/>ferramentas e cálculos]
    MCP --> AG[agente/<br/>laço com ferramentas]
    AG --> AV[avaliacao/<br/>perguntas com gabarito]
```

| Pasta | Papel | Marco |
|---|---|---|
| `ingestao/` | baixa os arquivos públicos, normaliza e carrega no SQLite, medindo cobertura e tempo | 1 (pronto) |
| `mcp_server/` | cálculos determinísticos e servidor MCP | cálculos prontos; servidor no 2 |
| `agente/` | laço do agente, saída com fonte, recusa | 3 |
| `avaliacao/` | perguntas com gabarito e script de avaliação | 4 |

Fontes, formatos e armadilhas de cada arquivo: [docs/fontes.md](docs/fontes.md).

Por que o projeto é desenhado assim, com as fontes de cada decisão: [docs/fundamentos.md](docs/fundamentos.md). Como o agente será medido (métricas e regras fixadas antes do resultado): [docs/avaliacao.md](docs/avaliacao.md).

## Resultados

| Marco | Medida | Valor |
|---|---|---|
| 1. Dados | Carga fria completa (download, parse, SQLite) | 25,3 s |
| 1. Dados | Fundos / cotas carregados | 50 fundos, 11.736 cotas (2026-01-02 a 2026-12-11) |
| 1. Dados | Companhias com DFP / tickers com cotações | 10 de 10 / 10 de 10 (238 pregões cada) |
| 1. Dados | Testes | 22 passando, 69% de cobertura de linhas |
| 3. Agente, 4. Avaliação | Acerto, citação correta, números inventados | (a medir) |
| 7. Custo e latência | R$ por pergunta, tempo médio | (a medir) |

Como cada número foi medido, e o que deu errado no caminho: [docs/diario.md](docs/diario.md).

## Como rodar

Requer [uv](https://docs.astral.sh/uv/) e Python 3.11 ou mais novo. Não precisa de chave de API.

```bash
uv venv --python 3.13
uv pip install -e '.[dev]'
.venv/bin/pytest -q
```

Carga completa dos dados (baixa cerca de 270 MB para `dados/brutos/`, que não vai para o Git; cria `dados/analista.db`):

```bash
.venv/bin/python -m ingestao.executar --limpo
```

Sem `--limpo`, o que já foi baixado é reaproveitado. Cada etapa também roda sozinha: `python -m ingestao.baixar_cvm`, `ingestao.baixar_cdi`, `ingestao.carregar_fundos`, `ingestao.carregar_companhias`, `ingestao.cotahist`. A medição fica em `dados/medicao_marco1.json`.

Exemplo de consulta ao banco:

```bash
sqlite3 dados/analista.db "select codneg, data, fechamento from cotacao where codneg='PETR4' order by data desc limit 3"
```

## Decisões e o que deu errado
Ver [docs/diario.md](docs/diario.md).

## Aviso
Projeto educacional. Não é recomendação de investimento.
