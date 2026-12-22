# 0013. Entrada inválida ou ambígua: não calcular com valor que o usuário não deu; pedir esclarecimento
Status: aceita como hipótese de trabalho (medir no conjunto v2)
**Contexto.** Na baseline v1, as 3 falhas foram armadilhas. Em duas (período invertido e data 30/02) o agente corrigiu a entrada sozinho, calculou e avisou; o gabarito esperava "sem_dado". No nome ambíguo ele escolheu o fundo de nome exato e citou o outro.
**Decisão.**
1. Se a ferramenta rejeita a entrada, ou há mais de um candidato plausível, o agente não calcula com valor que o usuário não forneceu. Responde com o novo status `precisa_esclarecer`, diz o que está inválido ou ambíguo e lista opções concretas devolvidas pelas ferramentas (nomes e CNPJs; datas válidas mais próximas). Nenhum número nessa resposta.
2. O agente pode normalizar só diferenças de formato que não mudam o significado (05/02/2026 e 2026-02-05; CNPJ com ou sem pontuação).
3. Pedir esclarecimento numa pergunta clara é erro. Nova métrica, "esclarecimento desnecessário", medida em perguntas de controle claras no v2; meta: zero, reportando o número real com intervalo.
**Base.**
- Raciocínio de domínio (de projeto, não de literatura): um número financeiro calculado sobre período diferente do pedido parece correto e responde outra pergunta; o custo de um turno extra é menor que o de um número que parece certo e não é.
- Anthropic, "Writing effective tools for agents": mensagens de erro devem comunicar melhorias "specific and actionable", com exemplos de entradas corretas. Nossas ferramentas já devolvem isso; o agente repassa em vez de contornar. <https://anthropic.com/engineering/writing-tools-for-agents> [lida]
- Zhang et al., "Clarify When Necessary" (arXiv:2311.09469): o problema se divide em decidir quando perguntar, o que perguntar e responder com a informação obtida; perguntar sempre é ruim. Aqui a ambiguidade sempre muda o número, e o freio contra perguntas demais é a métrica 3. <https://arxiv.org/abs/2311.09469> [parcial: só abstract]
- "Knowing but Not Showing" (arXiv:2605.25284): modelos reconhecem ambiguidade mas raramente perguntam, e com contexto recuperado perguntam menos ainda. Logo a regra vai explícita no prompt e é testada, sem presumir que o comportamento aparece sozinho; relevante para o marco 5. <https://arxiv.org/abs/2605.25284> [parcial: só abstract]
**Alternativa descartada.** Corrigir e avisar (comportamento do v1): menos fricção, mas troca a pergunta do usuário sem ele pedir. Pode se revelar errada se o atrito pesar mais; a medida do v2 decide.
**Consequências.** Novo status no esquema de saída. O gabarito do v2 reclassifica os 3 casos do v1; o v1 NÃO é reescrito (histórico). Como isso muda o prompt depois de uma baseline, o efeito é separado do efeito do conjunto: rodar o v1 inteiro com o prompt novo como ablação e registrar antes e depois no diário.

---
**Conferência das fontes (2026-12-16, leitura automática das páginas).** As frases sobre a página da Anthropic e sobre o artigo 2605.25284 batem com o texto. No artigo 2311.09469, o abstract confirma a divisão em três subtarefas, mas **não** diz que "perguntar sempre é ruim": isso é leitura nossa, não afirmação dos autores.

---
**Adendo (2026-12-22).** As datas válidas mais próximas agora saem da ferramenta (erro de data inexistente e de período invertido), com teste. Na rodada `v2-adendo-0013` (3 datas inválidas e 9 controles claros) o agente acertou as 12, sem esclarecimento desnecessário, mas **não chamou ferramenta nas 3 de data inválida** e calculou as opções sozinho: o ponto 1 da decisão ("opções devolvidas pelas ferramentas") ainda não vale nesse caminho. Corrigir exigiria uma regra de prompt; decisão pendente.

---
**Segundo adendo (2026-12-22): regra 8 no prompt.** Na rodada anterior o agente acertava as datas inválidas sem chamar a ferramenta, calculando por conta própria. A regra 8 manda enviar a data ou o período inválido à ferramenta e só propor as datas que o erro dela sugerir. Medido de novo com o modelo fixo (`claude-opus-5-5`, rodada `v2-adendo-0013-o55`): **12/12 certas, e a ferramenta foi chamada nas 3 perguntas de data inválida** (antes: 0 de 3), sem esclarecimento desnecessário nos 9 controles. Amostra de 3 casos: o efeito está medido, mas não generaliza. O prompt com a regra 8 passa a ser o padrão; os resultados do v1 e do v2 (97/100 e 99/100) foram obtidos com o prompt anterior e constam como "prompt da baseline" (`--prompt-baseline`).
