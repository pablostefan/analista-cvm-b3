# 0012. Teto por rodada em tokens e minutos, com corte no código
Status: aceita; os valores são **hipóteses** até medir

**Contexto.** Com a assinatura não há conta em dinheiro para vigiar (ADR 0011), mas há o limite de uso do plano e o risco de laço longo. A rodada precisa ser pequena, previsível e cortada pelo código, não por disciplina.

**Decisão.** `OrcamentoRodada` (`agente/orcamento.py`) soma, depois de cada pergunta, os tokens medidos (entrada, saída, cache de leitura e de escrita) e confere o relógio. Ao atingir o teto, as perguntas restantes não rodam e ficam como `orcamento_da_rodada`, sem contar como erro do agente. Valores iniciais (**hipóteses**, ajustar depois da primeira rodada real e registrar):
- 6 turnos por pergunta (`--max-turns`);
- 300.000 tokens por rodada;
- 30 minutos de relógio por rodada;
- 240 s por pergunta (processo morto se passar).

Uma pergunta por vez, sem paralelismo. Limite de uso do plano ou falta de login encerra a rodada sem repetir.

**Alternativas.** Teto em dólares (ADR 0010): sem sentido em assinatura. Sem teto: descartado, uma pergunta presa em laço consome o limite do plano.

**Consequências.** `custo_usd_informativo` entra no trace, mas não no teto nem em tabela de custo. Os tokens incluem o contexto padrão do Claude Code (ADR 0011, limitação 1). Como o teto de tokens vem da medição de uma rodada que ainda não aconteceu, ele é um palpite de ordem de grandeza.
