# analista-cvm-b3: regras do projeto

Projeto de portfólio: agente analista de fundos e ações brasileiros com dados públicos (CVM, B3, Banco Central). Responda sempre em português.

## Regras fixas
- **Só dados públicos.** Nenhuma chave de API no repositório, nada baixado no Git (`dados/` é ignorado).
- **O agente nunca recomenda compra ou venda.** Informa, calcula e cita a fonte. Todo número vem de ferramenta determinística (`mcp_server/calculos.py`), nunca do modelo.
- **Cada marco termina com avaliação rodada e registro em `docs/diario.md`:** o que foi feito, decisões, números medidos, o que deu errado. O diário é a matéria-prima dos posts: não inventar número nem história.
- **Nada é publicado** (repositório, post, qualquer coisa) sem pedido explícito do dono.
- Poucos itens bons em vez de muitos: um marco bem fechado vale mais que três pela metade.

## Módulos
- Todo plano ou especificação diz, antes do código, quais módulos muda, que decisão cada módulo novo esconde e que dependência nova cria.
- O plano também diz onde fica a regra de negócio, o que é detalhe externo (tela, rede, banco, arquivos) e por que cada interface nova existe.
- A regra de negócio não importa tela, rede, banco nem arquivos; eles é que dependem dela. Interface ou camada nova só para fronteira externa, segunda implementação real ou teste que precise dela.
- Antes de criar módulo ou funcionalidade, diga em uma linha que decisão ele esconde dos outros. Organize por funcionalidade: o que muda junto fica junto.
- Um módulo usa outro só pela entrada pública, sem ciclo. Entre partes distantes (pacote, serviço, sistema externo), use contrato. Não abstraia o que quase nunca muda.
- Se o projeto tem `modulos.json`, siga-o. Dependência nova entre módulos exige mudar o mapa com o motivo; me mostre antes de terminar.

## Comandos
- Ambiente: `uv venv --python 3.13 && uv pip install -e '.[dev,mcp]'`
- Testes: `.venv/bin/pytest -q` (com cobertura: `--cov=ingestao --cov=mcp_server`; o teste de ponta a ponta usa o banco real e é pulado se ele não existir)
- Lint (o mesmo da CI): `uvx ruff@0.17.8 check --select E9,F63,F7,F82 .`
- Ingestão completa: `.venv/bin/python -m ingestao.executar --limpo` (mede e grava `dados/medicao_marco1.json`)

## Onde está cada coisa
- `ESTADO.md`: onde paramos (local, fora do Git); leia para continuar um trabalho e atualize ao fim de cada etapa.
- `docs/parceria.md`: siga em mudança de várias etapas ou troca de ferramenta. Planos em `docs/planos/`.
- `docs/fundamentos.md`: base teórica e limite regulatório (seguir antes de decidir arquitetura). `docs/avaliacao.md`: métricas e regras da avaliação (não mudar a régua depois de ver o resultado).
- `docs/decisoes/README.md`: registro de decisões (ADR); decisão nova ou que muda uma antiga vira ADR novo. `docs/processo.md`: processo de trabalho com IA.
- `docs/fontes.md`: formato real de cada fonte, conferido baixando. `docs/diario.md`: diário dos marcos, longo; leia só a última seção (`tail -40`) ou busque com `rg`.
- Código: `ingestao/`, `mcp_server/`, `agente/` e `avaliacao/`. O que cada arquivo faz: `docs/mapa-do-codigo.md`.
- Cuidados que já mordemos: CSV da CVM é latin-1 e `;`; CNPJ vem com e sem pontuação (normalizar com `formatar_cnpj`); DFP tem escala (`MIL`) e versões; subclasses de fundo têm cota própria; SDK `mcp` é a 2.x (`MCPServer`, não `FastMCP`); o lucro líquido da DRE não é sempre a conta 3.11 (ver diário, marco 2); o gabarito de rentabilidade tem de usar a regra de datas efetivas de `consultas.py`.
- Textos para LinkedIn: usar as skills `linkedin-voz-do-pablo`, `linkedin-posts` e `linkedin-escrita-humana` (sem elas, veja `ESTADO.md`), e só com os números do diário.
