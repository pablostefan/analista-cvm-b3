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

## Atualização no marco 4 (2026-12-16): orçamento das rodadas de 100 perguntas

**Estimativa ANTES de rodar**, a partir da medição do marco 3 (10 perguntas: 80.119 tokens, média 8.012 por pergunta, de 3.555 a 14.592; 4,9 s por pergunta, 3 turnos em média):
- Rodada 1 (baseline), 100 perguntas: cerca de 0,8 milhão de tokens (faixa de 0,4 a 1,0 milhão, porque armadilhas sem ferramenta custam menos e listas de documentos custam mais) e cerca de 8 a 10 minutos de relógio.
- Consistência, 2 execuções extras de 30 perguntas: cerca de 0,5 milhão de tokens e 5 minutos.
- Tetos configurados por rodada (`--max-tokens`, `--max-minutos`): 1,2 milhão de tokens e 45 minutos para o baseline; 0,8 milhão e 30 minutos para cada rodada de consistência. Os 300 mil do marco 3 não servem mais: foram escolhidos para 10 perguntas.
- Novidade: o `claude` informa, a cada resposta, a utilização das janelas de 5 horas e de 7 dias do plano (`rate_limit_event`). O runner grava isso por pergunta e **para sozinho** quando a janela de 5 horas passa de 90% (**hipótese** de folga; o plano é compartilhado com o uso interativo) ou a de 7 dias passa de 97%. Retoma com o mesmo nome de rodada, sem repetir o que já rodou.
- Leitura de partida: 5 horas em 85%, 7 dias em 46% (2026-12-16, 03:41 UTC), a janela de 5 horas reinicia às 05:30 UTC.

**Depois de rodar (medido).** Baseline: 861.733 tokens (estimado 0,8 milhão), 504 s de modelo. Consistência: 484.794 tokens (estimado 0,5 milhão). Nenhum teto de tokens ou minutos foi atingido. O corte de 90% da janela de 5 horas disparou uma vez, com 57 perguntas feitas, porque a janela já começava em 85% pelo uso interativo; com a janela nova, 43 perguntas levaram a utilização a 4% (cerca de 0,1 ponto por pergunta). As rodadas seguintes usaram 8%. A janela de 7 dias foi de 46% a 49%, incluindo o uso interativo. A hipótese de 90% se mostrou razoável; a retomada por nome de rodada funcionou sem repetir pergunta.
