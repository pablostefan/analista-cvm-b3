# analista-cvm-b3: regras do projeto

Projeto de portfólio: agente analista de fundos e ações brasileiros com dados públicos (CVM, B3, Banco Central). Responda sempre em português.

## Regras fixas
- **Só dados públicos.** Nenhuma chave de API no repositório, nada baixado no Git (`dados/` é ignorado).
- **O agente nunca recomenda compra ou venda.** Informa, calcula e cita a fonte. Todo número vem de ferramenta determinística (`mcp_server/calculos.py`), nunca do modelo.
- **Cada marco termina com avaliação rodada e registro em `docs/diario.md`:** o que foi feito, decisões, números medidos, o que deu errado. O diário é a matéria-prima dos posts: não inventar número nem história.
- **Nada é publicado** (repositório, post, qualquer coisa) sem pedido explícito do dono.
- Poucos itens bons em vez de muitos: um marco bem fechado vale mais que três pela metade.

## Comandos
- Ambiente: `uv venv --python 3.13 && uv pip install -e '.[dev,mcp]'`
- Testes: `.venv/bin/pytest -q` (com cobertura: `--cov=ingestao --cov=mcp_server`; o teste de ponta a ponta usa o banco real e é pulado se ele não existir)
- Ingestão completa: `.venv/bin/python -m ingestao.executar --limpo` (mede e grava `dados/medicao_marco1.json`)

## Onde está cada coisa
- `docs/fundamentos.md`: base teórica e limite regulatório (seguir antes de decidir arquitetura). `docs/avaliacao.md`: métricas e regras da avaliação (não mudar a régua depois de ver o resultado).
- `docs/decisoes/README.md`: registro de decisões (ADR); decisão nova ou que muda uma antiga vira ADR novo. `docs/processo.md`: processo de trabalho com IA.
- `docs/fontes.md`: formato real de cada fonte, conferido baixando. `docs/diario.md`: diário dos marcos.
- `ingestao/`: download, parsers e carga no SQLite. `mcp_server/`: `calculos.py` (números), `consultas.py` (lógica das ferramentas, sem SDK), `servidor.py` (registro fino), `medir.py` (latência). `agente/`: adaptador do `claude -p` (`headless.py`), interface `ClienteAgente` (`tipos.py`), prompt, validação e trace (`avaliar.py`), orçamento (`orcamento.py`), cliente falso para testes; sem chave de API (ADR 0011). `avaliacao/`: conjunto do marco 3 (`gerar_marco3.py`) e `rodar.py`.
- Cuidados que já mordemos: CSV da CVM é latin-1 e `;`; CNPJ vem com e sem pontuação (normalizar com `formatar_cnpj`); DFP tem escala (`MIL`) e versões; subclasses de fundo têm cota própria; SDK `mcp` é a 2.x (`MCPServer`, não `FastMCP`); o lucro líquido da DRE não é sempre a conta 3.11 (ver diário, marco 2); o gabarito de rentabilidade tem de usar a regra de datas efetivas de `consultas.py`.
- Textos para LinkedIn: usar as skills `linkedin-voz-do-pablo`, `linkedin-posts` e `linkedin-escrita-humana`, e só com os números do diário.
