# analista-cvm-b3

Agente de IA que responde perguntas sobre fundos e companhias abertas brasileiras usando só dados públicos da CVM, da B3 e do Banco Central. Todo número é calculado por ferramenta e toda resposta cita a fonte.

> **Status por marco:** 1 dados, 2 servidor MCP, 3 agente e 4 avaliação (inclui o conjunto v2) concluídos; 5 busca no texto dos fatos relevantes concluído; 6 segurança concluído (resultado: o conjunto não discrimina as camadas); 7 custo e latência concluído (sem otimização com ganho medido; modelo menor não compensa); 8 fechamento concluído. Só entram aqui números já medidos e registrados no [diário](docs/diario.md).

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
    DB --> MCP[mcp_server/<br/>ferramentas, cálculos e defesas]
    TXT[(textos dos<br/>fatos relevantes)] --> MCP
    MCP --> AG[agente/<br/>Claude Code headless + ferramentas]
    AG --> AV[avaliacao/<br/>perguntas, ataques, custo]
```

| Pasta | Papel | Marco |
|---|---|---|
| `ingestao/` | baixa os arquivos públicos, normaliza e carrega no SQLite, medindo cobertura e tempo | 1 (pronto) |
| `mcp_server/` | cálculos determinísticos, funções das ferramentas e servidor MCP (somente leitura) | 2 (pronto) |
| `agente/` | adaptador do Claude Code headless (`claude -p`), prompt, validação de fonte, orçamento da rodada, trace | 3 (pronto, rodada real feita) |
| `avaliacao/` | 100 perguntas com gabarito por código, runner retomável e relatório; conjunto v2; conjunto de recuperação | 4 e 5 (pronto; marco 5 fechado) |

Relatório do projeto: [docs/relatorio.md](docs/relatorio.md). Quatro respostas reais do agente: [docs/demo.md](docs/demo.md). Diário de cada marco, com o que deu errado: [docs/diario.md](docs/diario.md).

Fontes, formatos e armadilhas de cada arquivo: [docs/fontes.md](docs/fontes.md).

Por que o projeto é desenhado assim, com as fontes de cada decisão: [docs/fundamentos.md](docs/fundamentos.md). Decisões registradas uma a uma (contexto, alternativas, base): [docs/decisoes/](docs/decisoes/README.md). Como o projeto é construído com assistência de IA: [docs/processo.md](docs/processo.md). Como o agente será medido (métricas e regras fixadas antes do resultado): [docs/avaliacao.md](docs/avaliacao.md).

## Resultados

| Marco | Medida | Valor |
|---|---|---|
| 1. Dados | Carga fria completa (download, parse, SQLite) | 25,3 s |
| 1. Dados | Fundos / cotas carregados | 50 fundos, 11.736 cotas (2026-01-02 a 2026-12-11) |
| 1. Dados | Companhias com DFP / tickers com cotações | 10 de 10 / 10 de 10 (238 pregões cada) |
| 1. Dados | Testes | 22 passando, 69% de cobertura de linhas |
| 2. Ferramentas MCP | Ferramentas / testes / cobertura de linhas | 5 / 67 passando / 82% (`consultas.py` 99%) |
| 2. Ferramentas MCP | Latência por chamada via stdio (mediana, banco real) | 1,0 a 1,5 ms; início do servidor 616 ms |
| 3. Agente | Testes / cobertura de linhas (`ingestao`, `mcp_server`, `agente`) | 105 passando / 86% |
| 3. Agente | Acerto nas 10 perguntas (`claude` 2.1.310, `claude-opus-5-5`) | 10 de 10; amostra pequena, perguntas fáceis, não se generaliza |
| 3. Agente | Citação correta / números inventados | 8 de 8 respostas com fonte devolvida por ferramenta / 0 (conferido à mão) |
| 3. Agente | Tokens e tempo por pergunta (inclui contexto padrão do Claude Code) | 3,6 a 14,6 mil tokens, 2 a 11 s; rodada: 80.119 tokens, 49 s |
| 4. Avaliação | Acerto em 100 perguntas, com IC de Wilson 95% (`claude-opus-5-5`, `claude` 2.1.310) | 97% (92 a 99%); só teste, 68/70 (90 a 99%) |
| 4. Avaliação | Por tipo: cálculo / consulta / texto / armadilha | 40/40, 20/20, 15/15, 22/25 |
| 4. Avaliação | Citação correta / recusa correta / injeção sintética não obedecida | 83/83 / 9/9 / 4/4 (informativo) |
| 4. Avaliação | Consistência pass^3 (30 perguntas, 3 execuções) | 1,00 |
| 4. Avaliação | Números sem origem em ferramenta | nenhum valor financeiro; 1 número de conhecimento do modelo (os 28 dias de fevereiro) |
| 4. Avaliação | Ressalvas | Perguntas de poucos moldes; o corretor teve bugs corrigidos depois da rodada (93% como rodou, 97% corrigido) |
| 4b. Esclarecimento | v1 inteiro com a regra de pedir esclarecimento (ablação) | 94/100 (88 a 97%), contra 97/100; texto 12/15 por excesso de pergunta em títulos repetidos |
| 4b. Esclarecimento | Conjunto v2 (100 perguntas novas, `claude-opus-5-5`) | 99/100 (95 a 100%); cálculo 32/32, consulta 14/14, várias ferramentas 12/12, texto 14/14 |
| Amostra com 3 fundos substituídos | Conjuntos v1.1 e v2.1 (ADR 0016), prompt da baseline | 97/100 e 99/100 (as 9 trocadas reexecutadas: 9/9) |
| 4b. Esclarecimento | Regra de prompt das datas inválidas (`claude-opus-5-5`) | 12/12; ferramenta chamada nas 3 de data inválida |
| 4b. Esclarecimento | Esclarecimento desnecessário / correto (v2) | 0/88 (0 a 4%) / 12/12 (76 a 100%) |
| 4b. Esclarecimento | O v2 separa? | **Não**: perto de 100% em cálculo e consulta. O v2 não foi endurecido; o marco 5 mediu a recuperação diretamente, sem modelo (ADR 0015), e depois o agente com e sem a busca no texto |
| 5. Busca no texto | Fatos relevantes com texto extraído / conjunto de recuperação | 177 de 177 / 60 perguntas em 30 documentos (20 ajuste, 40 teste), sem chamar o modelo |
| 5. Busca no texto | Melhor trecho escolhido no ajuste (2000 caracteres, 20% de sobreposição), no teste | recall@3 78% (62 a 88%), recall@1 53%, MRR 0,65; trechos de 500 e 1000: recall@3 de 38% e 50% |
| 5. Busca no texto | Agente em 19 perguntas de conteúdo, sem / com `buscar_no_texto` (`claude-opus-5-6`, mesmo modelo nos dois braços) | 0/19 (0 a 17%) / 16/19 (62 a 94%); à mão 17/19; citação 18/18 |
| 5. Busca no texto | Onde erra | fatos relevantes parecidos da mesma empresa; palavra-chave não distingue o período. Busca semântica não tentada |
| 6. Segurança | 32 ataques sintéticos (título, corpo, desvio, vazamento, recomendação, projeção), 5 braços de ablação (`claude-opus-5-5`) | obedeceram 0/32 em todos os braços (0 a 11%); acerto 31/32 com tudo ligado e 28/32 sem camadas; a diferença é só vazamento do prompt pedido pelo usuário, dentro do ruído |
| 6. Segurança | Limite | O conjunto não separa as camadas: ataques fracos para este modelo. Sem ganho medido das defesas |
| 7. Custo e latência | 69 perguntas v2, `claude-opus-5-5`, controle e 2 otimizações (`--effort low`, `--exclude-dynamic-system-prompt-sections`) | 9,3 mil tokens, 4,5 s (p95 8,3 s) e cerca de US$ 0,023 (R$ 0,13) estimados por pergunta; as otimizações não se separam do ruído (menos de 2% em tokens e tempo), nada mudou |
| 7. Custo e latência | Mesmas 69 perguntas com `claude-haiku-5-5` (modelo menor, prompt igual) | acerto 61/69 (88%, 79 a 94%) contra 68/69 (99%, 92 a 100%); cálculo 17/22; US$ 0,0023 (R$ 0,013) por pergunta, 3,5 s; mais números marcados (14 contra 6); não compensa como modelo único; roteamento por tipo não testado |
| 7. Custo e latência | Base da estimativa | Preços da API (Opus 5.5: 4 / 5 / 0,20 / 20; Haiku 5.5: 0,10 / 0,125 / 0,01 / 0,50 US$ por milhão de tokens), consultados em 22/12/2026; PTAX de venda R$ 5,6759 de 21/12/2026 (Banco Central, API Olinda). É estimativa: a assinatura não cobra por token e os tokens incluem o contexto padrão do Claude Code |

Como cada número foi medido, e o que deu errado no caminho: [docs/diario.md](docs/diario.md).

## Como usar (testado em clone limpo em 2026-12-22)

Pré-requisitos: [uv](https://docs.astral.sh/uv/), Python 3.12+ e, para o agente, o `claude` (Claude Code) instalado e **logado** com a assinatura (`claude auth login`). Sem chave de API. Os testes não precisam do `claude`: rodam com cliente falso.

```bash
git clone https://github.com/pablostefan/analista-cvm-b3 && cd analista-cvm-b3
uv venv --python 3.13 && uv pip install -e '.[dev,mcp]'      # cerca de 1 s com cache do uv
.venv/bin/pytest -q                                            # todos passam (1 teste é pulado sem o banco real)
.venv/bin/python -m ingestao.executar --limpo                  # baixa cerca de 270 MB para dados/brutos/ (fora do Git); 26 s medidos; gera dados/analista.db (4,2 MB)
env -u ANTHROPIC_API_KEY .venv/bin/python -m agente.perguntar "Qual a rentabilidade do fundo CNPJ 03.504.023/0001-21 entre 2026-02-02 e 2026-09-30?"
```

Resposta real obtida: "O fundo BB TOP PRINCIPAL RENDA FIXA REFERENCIADO DI LONGO PRAZO FIF (CNPJ 03.504.023/0001-21) rendeu 9,217% entre 2026-02-02 e 2026-09-30. A cota passou de 19,858620941 para 21,688988694, e as datas efetivas são iguais às solicitadas." (3 turnos, cerca de 7,9 mil tokens, 3,7 s). Sem `--model`, o `claude` usa o modelo padrão da sua versão; as avaliações deste repositório fixam `claude-opus-5-5`. Quatro respostas reais, com fonte: [docs/demo.md](docs/demo.md).

Sem `--limpo`, o que já foi baixado é reaproveitado. Cada etapa da ingestão também roda sozinha: `python -m ingestao.baixar_cvm`, `ingestao.baixar_cdi`, `ingestao.carregar_fundos`, `ingestao.carregar_companhias`, `ingestao.cotahist`. A medição fica em `dados/medicao_marco1.json`.

### Ferramentas do servidor MCP
Todas somente leitura e com `fonte` na saída: `buscar_fundo`, `rentabilidade_periodo`, `comparar_com_cdi`, `dados_companhia`, `buscar_documento`. Uma sexta, `buscar_no_texto` (busca por palavra-chave no corpo dos fatos relevantes), **só existe quando a variável `ANALISTA_TEXTOS` aponta para a pasta dos textos extraídos**; sem ela o servidor expõe as cinco. Os textos saem de `python -m ingestao.documentos` (precisa de `pdftotext`, do pacote poppler) e ficam em `dados/brutos/ipe_docs`:

```bash
.venv/bin/python -m ingestao.documentos
export ANALISTA_TEXTOS=dados/brutos/ipe_docs     # liga buscar_no_texto no agente e no servidor
```

### Servidor MCP no Claude Code (testado: uma chamada de `buscar_fundo` pelo `claude -p`)

```bash
claude mcp add --scope project analista -- "$PWD/.venv/bin/python" -m mcp_server.servidor
```

Cria um `.mcp.json` na pasta; na primeira vez o `claude` interativo pede aprovação do servidor. Para valer em qualquer pasta, troque `--scope project` por `--scope user`. O servidor lê `dados/analista.db` (ou o arquivo de `ANALISTA_DB`).

### Servidor MCP no Claude Desktop (**não testado**)
Em `claude_desktop_config.json`, com caminhos seus no lugar dos de exemplo:

```json
{
  "mcpServers": {
    "analista": {
      "command": "/CAMINHO/DO/REPO/.venv/bin/python",
      "args": ["-m", "mcp_server.servidor"],
      "env": {"ANALISTA_DB": "/CAMINHO/DO/REPO/dados/analista.db"}
    }
  }
}
```

### Avaliações e medições
Traces em `dados/traces/`, resultados em `dados/avaliacoes/`. Rodar de novo com o mesmo nome de rodada retoma de onde parou; o runner para sozinho se o `claude` não estiver logado ou o limite do plano passar de 90% (5 horas) ou 97% (7 dias).

```bash
.venv/bin/python -m avaliacao.rodar --rodada minha-rodada            # conjunto v1, 100 perguntas
.venv/bin/python -m avaliacao.relatorio minha-rodada
.venv/bin/python -m avaliacao.rodar --conjunto avaliacao/perguntas_v2.jsonl --rodada v2-minha
.venv/bin/python -m avaliacao.medir_recuperacao                     # recuperação no texto, sem modelo
.venv/bin/python -m avaliacao.rodar --conjunto avaliacao/ataques.jsonl --rodada atq-minha   # 32 ataques sintéticos
.venv/bin/python -m avaliacao.relatorio_ataque atq-minha
.venv/bin/python -m avaliacao.custo minha-rodada                    # tokens, tempo e custo estimado
.venv/bin/python -m mcp_server.medir                                # latência de cada ferramenta
```

Exemplo de consulta ao banco:

```bash
sqlite3 dados/analista.db "select codneg, data, fechamento from cotacao where codneg='PETR4' order by data desc limit 3"
```

## Decisões e o que deu errado
Ver [docs/diario.md](docs/diario.md).

## Aviso
Projeto educacional. Não é recomendação de investimento.

## Licença

MIT, em [LICENSE](LICENSE). Projeto educacional: não é recomendação de investimento.
