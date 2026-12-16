# 0002. Todo número vem de função determinística
Status: aceita
**Contexto.** Respostas financeiras erradas custam caro e são fáceis de verificar por código.
**Decisão.** O modelo escolhe ferramentas e redige; rentabilidade, CDI acumulado e percentual do CDI saem de `mcp_server/calculos.py`, testado sem rede e sem o SDK.
**Alternativas.** Deixar o modelo calcular a partir de cotas no contexto (descartada: sem garantia, e o "número inventado" vira métrica de falha).
**Base.** Princípio de projeto do projeto; a métrica "número inventado" em `docs/avaliacao.md` mede o descumprimento. Teste de ponta a ponta do marco 1: 13,29% do fundo contra 13,23% do CDI vieram do banco e do código.
**Consequências.** Cada ferramenta nova precisa de função pura com teste unitário.
