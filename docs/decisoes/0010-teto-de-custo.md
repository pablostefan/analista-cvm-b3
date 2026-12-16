# 0010. Teto de custo por rodada de avaliação, com corte no código
Status: **substituída** pelos ADRs 0011 (Claude Code headless, sem API) e 0012 (teto por rodada em tokens e minutos). Nunca foi executada contra a API: o dono do projeto não quis custo extra. Mantida como registro.

**Contexto.** O agente (marco 3) chama um modelo pago em laço. Sem limite no código, um erro de laço ou uma rodada longa gasta sem aviso. O dono do projeto pediu um teto baixo, só para teste.

**Decisão.**
- **Teto de US$ 2,00 por rodada de avaliação.** O agente soma `tokens × preço` depois de cada chamada e aborta a rodada ao atingir o teto; as perguntas que sobraram ficam registradas como "não rodadas", não como erro.
- **Máximo de 6 passos por pergunta** (um passo = uma chamada ao modelo) e **máximo de 2.048 tokens de saída por chamada.** Estourou o passo: a pergunta termina sem resposta válida e entra na classificação de falhas.
- **Preços em arquivo versionado** (`agente/precos.json`), com data e fonte da consulta. O código não tem preço embutido.
- **Modelo de teste: `claude-haiku-5-5`**, o mais barato da família atual.
- **Esforço `low`** (`output_config.effort`) para reduzir tokens de raciocínio, que contam como saída.

**Alternativas.** Só acompanhar o gasto no painel da Anthropic (descartada: depois do fato, e sem corte). Limite de gasto na conta (complementa, não substitui: o corte no código mostra o custo por pergunta).

**Base.** Preços e ID do modelo lidos em 2026-12-16 nas páginas oficiais de preços e de visão geral de modelos (links em `agente/precos.json`): Haiku 5.5 custa US$ 0,10 por milhão de tokens de entrada e US$ 0,50 de saída para prompts até 100 mil tokens, e US$ 0,50 e US$ 2,50 acima disso. Estimativa de ordem de grandeza (hipótese): uma pergunta de cerca de 6 mil tokens de entrada e 1 mil de saída custa menos de US$ 0,002, então 10 perguntas ficam muito abaixo do teto; o teto existe para proteger de erro, não porque se espere chegar nele.

**Limites assumidos (hipóteses).**
- O custo é **estimado** pelos tokens que a API informa, não é a fatura. Vale como ordem de grandeza e para comparar perguntas; a fatura manda.
- O corte olha o gasto **depois** de cada chamada, então a rodada pode passar do teto por no máximo uma chamada (centavos com este modelo).
- Não uso cache de prompt: o prompt de sistema e as definições das ferramentas são pequenos. Revisar no marco 7, com medição.
- 6 passos e 2.048 tokens são palpites; ajustar só com a avaliação rodada e registrada no diário.

**Consequências.** Toda rodada de avaliação grava custo por pergunta e total no diário. Trocar de modelo ou de preço é trocar o arquivo e registrar a data da nova consulta.
