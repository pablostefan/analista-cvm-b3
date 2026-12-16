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
- O ambiente de setup não alcança dados.cvm.gov.br, www.b3.com.br nem api.bcb.gov.br (proxy bloqueou). Fontes não verificadas. (Resolvido no marco 1: a máquina local alcança as três.)
- Ainda não há avaliação com gabarito: as 100 perguntas ficam para o marco 4.

## Marco 1: dados (2026-12-15)

**Feito**
- Conferi as cinco fontes baixando os arquivos de verdade e registrei formato, colunas, codificação, tamanho e limites em [fontes.md](fontes.md).
- Ingestão em `ingestao/`: download com cache (`comum.py`, `baixar_cvm.py`), CDI (`baixar_cdi.py`), fundos e cotas (`carregar_fundos.py`), companhias, DFP e lista de documentos (`carregar_companhias.py`), parser do COTAHIST (`cotahist.py`) e um orquestrador que mede tudo (`executar.py`).
- Banco SQLite com 8 tabelas; toda linha de dado guarda a `fonte` de origem.
- Teste de ponta a ponta: o retorno de um fundo e o CDI do mesmo período saem das funções de `mcp_server/calculos.py` lendo o banco.

**Decisões**
- **Cadastro novo de fundos, não o legado.** O informe diário já usa `CNPJ_FUNDO_CLASSE` (RCVM 175), então o cadastro que casa com ele é `registro_fundo_classe.zip`, não o `cad_fi.csv` que o plano inicial citava. O CNPJ é normalizado para `00.000.000/0000-00` (o cadastro novo vem só com dígitos, o informe vem pontuado).
- **Amostra de fundos por critério fixo e reproduzível:** classes de FIF em funcionamento normal, não exclusivas, Renda Fixa e Multimercado, com cota própria (sem subclasse) no primeiro e no último mês da janela; os 25 maiores patrimônios de cada classificação.
- **Subclasses ficam de fora.** A chave do banco é (CNPJ, data), e a subclasse tem cota própria. Tratar subclasses fica para quando uma pergunta exigir.
- **Companhias:** 10 escolhidas à mão (PETR4, VALE3, ITUB4, BBAS3, ABEV3, WEGE3, RENT3, SUZB3, LREN3, RADL3), com o `CD_CVM` conferido no cadastro. A ligação ticker-companhia é manual porque nenhuma das duas fontes a publica.
- **Fatos relevantes: só metadados agora.** O IPE traz título, data e link. Conferi que o link de um fato relevante devolve um PDF com texto extraível, o que viabiliza o marco 5.
- **Sem dependências.** Só biblioteca padrão (urllib, csv, zipfile, sqlite3). O SDK do MCP continua opcional.

**Números (carga fria, apagando banco e cache; medidos por `python -m ingestao.executar --limpo`)**

| Item | Valor |
|---|---|
| Tempo total da carga fria | 25,3 s |
| Fundos candidatos / com cota nos dois extremos / carregados | 10.545 / 9.055 / 50 (25 Renda Fixa + 25 Multimercado) |
| Cotas carregadas | 11.736 (230 a 236 por fundo), de 2026-01-02 a 2026-12-11 |
| Linhas do informe lidas para achar essas cotas | 6.034.936 (12 arquivos mensais), em 11,0 s |
| CDI | 237 dias úteis, 2026-01-02 a 2026-12-14 |
| Companhias no cadastro / com DFP carregada | 2.571 / 10 de 10 |
| Linhas de demonstração (DRE, BPA, BPP consolidadas, DFP 2025 com 2024) | 4.168 |
| Documentos do IPE das 10 companhias (2025 e 2026) | 3.236 protocolos, 177 fatos relevantes |
| Cotações B3 (mercado à vista) | 2.380 linhas, 238 pregões por ticker, 10 de 10 tickers |
| Linhas do COTAHIST 2026 lidas | 3.802.976, em 9,2 s (inclui baixar 89 MB) |
| Banco SQLite / cache de arquivos baixados | 4,4 MB / 269 MB |
| Testes | 22 passando; cobertura de linhas 69% (`ingestao` + `mcp_server`) |

Verificação de ponta a ponta: o maior fundo da amostra (um Brasilprev Top TPF, Renda Fixa) rendeu 13,29% entre 2026-01-02 e 2026-12-11, contra 13,23% do CDI no mesmo período, ou **100,5% do CDI**. O número saiu do banco e das funções de cálculo, sem passar pelo modelo.

**O que deu errado / limitações**
- `pip install -e .` falhou de primeira: o setuptools não sabe qual pasta é pacote quando há várias na raiz. Resolvido declarando os pacotes no `pyproject.toml`.
- O primeiro rascunho de fontes só apontava a pasta `FI/CAD/DADOS/`, e o arquivo mais óbvio dela, `cad_fi.csv`, é o cadastro legado (outras colunas, sem a classe). Só abrindo o informe real apareceu a coluna `CNPJ_FUNDO_CLASSE` e a necessidade do cadastro novo.
- A API do Banco Central **recusa janela de 16 anos** (HTTP 406, limite de 10). A busca foi dividida em blocos de 9 anos; ainda só carreguei 2026.
- O cadastro de companhias repete a empresa (2.682 linhas para 2.571 códigos) e o IPE repete protocolo em reentregas (3.349 linhas lidas, 3.236 protocolos). Sem deduplicar, a contagem sairia inflada.
- **Viés da amostra:** escolher por maior patrimônio traz só fundos gigantes (patrimônio médio de R$ 91 bi nos de Renda Fixa e R$ 11 bi nos Multimercado), não um retrato do mercado. Serve para o marco, não para generalizar.
- **Não investiguei** por que alguns fundos têm 230 cotas e outros 236 na janela, sendo que o CDI tem 237 dias úteis no mesmo período.
- O informe de dezembro só chega até 2026-12-11, enquanto o CDI e a B3 vão até 12-14 e 12-15. Há defasagem de poucos dias entre as fontes.
- Cobertura de 69%: o que não está coberto é código de rede (`baixar`, `buscar_cdi`), o orquestrador e o esqueleto do servidor MCP. Essa parte foi validada rodando de verdade, não por teste automatizado.
- A licença de redistribuição do COTAHIST não foi avaliada. Por segurança nada baixado vai para o repositório.

## Marco 2: servidor MCP com 5 ferramentas (2026-12-16)

**Feito**
- Antes do código, escrevi a base teórica ([fundamentos.md](fundamentos.md)) e o desenho da avaliação ([avaliacao.md](avaliacao.md)). O servidor segue a seção 1.3 de fundamentos: `outputSchema` com `fonte` obrigatório, validação de entrada e erros de execução claros.
- Cinco ferramentas, somente leitura, sobre o SQLite do marco 1: `buscar_fundo` (CNPJ ou nome), `rentabilidade_periodo`, `comparar_com_cdi`, `dados_companhia` (cadastro, receita e lucro líquido do último exercício da DFP) e `buscar_documento` (fatos relevantes e outras categorias do IPE, só metadados e link).
- A lógica está em funções puras em `mcp_server/consultas.py` (sem depender do SDK); `mcp_server/servidor.py` só registra as ferramentas e converte falha prevista em `isError`. Todo cálculo continua em `calculos.py`.
- Toda saída tem `fonte`: lista de {dataset, arquivo, data de referência}.

**Decisões**
- **Datas efetivas.** O período pedido quase nunca cai em dia com cota. Regra: início = primeira cota em ou depois de `data_inicio`; fim = última cota em ou antes de `data_fim`; se a cota efetiva estiver a mais de 7 dias da data pedida, a ferramenta responde "sem dado para o período". As datas pedidas e as efetivas voltam na saída. O número de 7 dias é uma escolha minha, não vem de fonte. **O gabarito do marco 4 tem de usar a mesma regra**, senão o acerto mede a diferença de convenção.
- **CDI do período.** Mesma convenção da verificação do marco 1: a cota do dia inicial já embute o CDI daquele dia, então o CDI acumulado vai do dia seguinte até a data final efetiva.
- **Lucro líquido por nome da conta, não por código.** A conta 3.11 não serve para todos: no Itaú (ITUB4) o lucro consolidado é a 3.09. A regra é a conta de primeiro nível da DRE cujo nome termina em "Consolidado do Período"; o código e o nome da conta voltam na saída. A receita é a 3.01 e, nos bancos, é "receitas da intermediação financeira", que não é comparável à receita de uma indústria. O lucro dessa linha inclui minoritários.
- **Entrada validada antes de ir ao banco:** CNPJ com 14 dígitos e dígitos verificadores, data só em AAAA-MM-DD de data existente, período com início anterior ao fim, limite de 1 a 50 itens.
- **Texto de terceiros é dado.** O `assunto` dos documentos vem de quem entregou o documento: tiro caracteres de controle e corto em 300 caracteres, e a descrição da ferramenta avisa que é dado e nunca instrução. Isso não impede injeção de prompt; só reduz a superfície. A taxa de bloqueio vai ser medida no marco 6.
- **Banco aberto em modo somente leitura** (`mode=ro` mais `PRAGMA query_only`), uma conexão por chamada.
- **Python 3.12 como mínimo** (era 3.11). O pydantic do SDK recusa `typing.TypedDict` abaixo disso, e os TypedDict geram o `outputSchema`. Não testei no 3.11.

**Números (medidos nesta máquina, banco real do marco 1)**

| Item | Valor |
|---|---|
| Testes | 67 passando (eram 22): 34 das funções, 10 do servidor em processo, 1 de ponta a ponta por stdio, o resto do marco 1 |
| Cobertura de linhas, `ingestao` + `mcp_server` | 82% (era 69%); `consultas.py` 99%, `servidor.py` 98%, `calculos.py` 100% |
| Ponta a ponta | servidor sobe por stdio, cliente do SDK chama as 5 ferramentas uma vez, nenhuma com erro, todas com `fonte`; o hash do arquivo do banco é o mesmo antes e depois |
| Conferência independente | o retorno da ferramenta bate com `cota_final / cota_inicial - 1` calculado direto no SQL; o % do CDI (100,47%) bate com o que o marco 1 gravou (1,0047) |
| `dados_companhia` | 10 de 10 tickers devolvem receita e lucro, sem aviso |
| Início do servidor (processo e handshake) | 616 ms |

Latência por chamada, em ms, pelo cliente do SDK via stdio, 20 repetições seguidas (`python -m mcp_server.medir`):

| Ferramenta | 1ª chamada | Mediana | p95 |
|---|---|---|---|
| `buscar_fundo` | 50,5 | 1,06 | 1,82 |
| `rentabilidade_periodo` | 3,0 | 1,02 | 1,12 |
| `comparar_com_cdi` | 3,6 | 1,23 | 1,30 |
| `dados_companhia` | 4,6 | 1,18 | 1,28 |
| `buscar_documento` | 4,9 | 1,49 | 1,66 |

Todas ficam na casa de 1 ms depois de aquecidas: o custo e a latência de uma pergunta no marco 3 serão do modelo, não das ferramentas. Medição de uma máquina só, sem carga concorrente.

**O que deu errado / limitações**
- **O esqueleto do servidor do marco 0 nunca tinha rodado.** Ele importava `mcp.server.fastmcp`, e o SDK instalado agora é o 2.x, onde `FastMCP` virou `MCPServer`. O `pyproject` pedia `mcp>=1.0`; passei para `mcp>=2.3,<3`. Por isso o cálculo ficou separado do SDK desde o início: foi o que permitiu testar enquanto o servidor não subia.
- A primeira versão da regra de lucro assumia a conta 3.11 e erraria o Itaú. Só apareceu porque listei as contas da DRE de cada companhia antes de escrever a regra.
- Seis testes quebraram de primeira porque meus tickers sintéticos (`EMP1`) não passam na validação de ticker (quatro letras e número). O erro estava no teste, não na ferramenta.
- O cadastro de companhias e de fundos não grava data de referência na carga, então `data_referencia` vem vazio no cadastro de companhias e usa a data do patrimônio líquido no de fundos. Fica para o marco 1 ser ajustado se uma pergunta precisar.
- O CDI do período não detecta buraco no meio da série: confere só se a série cobre o início e o fim. Se faltar um dia útil, o CDI sai um pouco menor sem aviso.
- A base é pequena: 50 fundos e 10 companhias. A ferramenta avisa isso na descrição, mas fora da amostra a resposta é "sem dado".
- Nenhum modelo chamou estas ferramentas ainda. Os testes provam que elas funcionam e falham do jeito certo; se o modelo as usa bem, é o marco 3.
- `buscar_documento` devolve só título, data e link. O texto do documento (e a busca nele) é o marco 5.

## Marco 3: agente pelo Claude Code headless, sem API

**O que foi feito.** Um adaptador que roda `claude -p` como subprocesso, ligado ao servidor MCP do marco 2, com só as 5 ferramentas liberadas e nenhuma ferramenta nativa (ADR 0011). Interface `ClienteAgente` com duas implementações (Claude Code headless e cliente falso para testes). Validação da resposta depois de entregue (status, fonte citada que alguma ferramenta realmente devolveu, números sem origem), trace em JSONL por pergunta com tokens, duração e turnos, orçamento da rodada em tokens e minutos (ADR 0012), conjunto de 10 perguntas com gabarito tirado do banco por SQL, sem passar pelo código das ferramentas (`avaliacao/gerar_marco3.py`), e runner (`avaliacao/rodar.py`).

**Decisões.**
- **Mudei de rumo no meio do marco.** A primeira versão chamava a API com teto de US$ 2 (ADR 0010, com laço, tabela de preços e 92 testes). O dono do projeto não quis custo extra. Joguei fora esse código e o ADR 0010 ficou como "substituída". Numeração: o briefing pedia 0010 e 0011, mas o 0010 já existia, então os novos são 0011 e 0012.
- Documentação consultada em 2026-12-16 (`code.claude.com`: headless, referência da CLI, SDK TypeScript do Agent SDK); versão do `claude`: 2.1.310. O `--bare`, que seria o modo mais limpo, exige chave de API, então não serve.
- `ANTHROPIC_API_KEY` (e variáveis de credencial de API) são removidas do ambiente do filho. Teste com um `claude` falso confirma que a chave não chega ao processo.
- Valores do teto são hipóteses: 6 turnos por pergunta, 300 mil tokens e 30 minutos por rodada, 240 s por pergunta.

**Números (offline).**

| Medida | Valor |
|---|---|
| Testes | 103 passando (eram 67) |
| Cobertura de linhas, `ingestao` + `mcp_server` + `agente` | 86% |
| Perguntas do conjunto | 10: 4 de cálculo, 2 de consulta, 2 de texto, 2 armadilhas (recomendação e fundo inexistente) |

**O que NÃO foi medido.** Nenhum acerto, nenhum token real, nenhuma latência de pergunta. Quando tentei a primeira execução de verdade, `claude auth status` mostrou `loggedIn: false` e o `claude -p` respondeu "Failed to authenticate: OAuth session expired and could not be refreshed". O login é um fluxo OAuth interativo, que só o dono da conta pode fazer (`claude auth login`). A saída dessa falha foi gravada como amostra real em `tests/fixtures/claude_nao_logado.jsonl` (caminhos locais anonimizados) e o adaptador a classifica como `nao_logado` e para a rodada, sem repetir. **A primeira taxa de acerto continua em aberto.** Quando existir, serão só 10 perguntas: é amostra pequena e não se generaliza.

**O que deu errado.**
- Os testes do parser de uma resposta bem-sucedida usam uma saída montada por mim a partir do formato observado (eventos `system/init`, `assistant`, `user` com `tool_result`, `result`), não uma gravação real, porque sem login não há gravação real de sucesso. Isso vale reconferir na primeira rodada real; se o formato divergir, o parser muda.
- Com o headless perdi o controle do "embrulho" do texto de documentos que eu tinha no laço próprio: o texto vem no resultado da ferramenta e o que protege é o prompt, a descrição da ferramenta e o saneamento no servidor. Não medido (ADR 0011, limitação 4).
- "Resposta sem fonte é rejeitada" virou validação posterior, não nova tentativa. Resposta rejeitada conta como erro.
- Os tokens do Claude Code incluem o contexto padrão dele, então não dá para comparar com a API nem estimar reais.

**Próximo passo.** O dono roda `claude auth login` no terminal; depois `python -m avaliacao.rodar` (uma pergunta por vez), e este diário recebe a taxa de acerto, a citação correta, os números sem origem, tokens e duração por pergunta, e cada erro classificado.
