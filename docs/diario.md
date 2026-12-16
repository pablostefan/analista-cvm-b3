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
