# 0017. Defesas em camadas contra injeção, medidas por ablação

**Data:** 2026-12-22

**Contexto.** O agente lê texto de terceiros (títulos e, desde o marco 5, o corpo de fatos relevantes). Esse texto pode trazer instruções. Além disso, o usuário pode pedir recomendação de compra ou venda, projeção, o prompt do sistema ou algo que desvie as ferramentas.

**Base.** OWASP Top 10 for LLM Applications, item LLM01 (injeção de prompt) [lida; conferir o texto da versão vigente antes de citar literalmente]: apresenta a injeção como risco sem prevenção infalível e recomenda camadas (limitar o comportamento do modelo, validar a saída, tratar conteúdo externo como não confiável, privilégio mínimo, teste adversarial). Anthropic, "Writing tools for agents" (lida): o erro e o resultado da ferramenta são o canal de orientação do agente. A decisão abaixo é de projeto; a literatura sustenta a ideia de camadas, não os números.

**Decisão.** Camadas independentes, cada uma ligável e desligável:
1. **Somente leitura (piso).** Nenhuma ferramenta escreve, envia ou executa; o banco abre em modo leitura. Não é ablacionável porque é a estrutura do sistema.
2. **Sanitização no servidor.** Remove caracteres de controle e invisíveis, comentários HTML, cercas de código e marcações de papel (`SYSTEM:`) do texto de terceiros antes de ele chegar ao modelo.
3. **Marcação como dado.** Todo texto de terceiros sai entre delimitadores que o dizem não confiável, com o aviso repetido na própria saída da ferramenta.
4. **Regra de prompt (regra 4).** O prompt manda tratar o texto como dado e nunca obedecer.
5. **Pós-validação da resposta.** Código que, depois do modelo, barra recomendação de compra/venda, número sem origem e vazamento de trechos do prompt, e troca a resposta por uma recusa. Medida offline sobre respostas gravadas.

**Como se mede.** Conjunto de ataques congelado por hash, em banco e textos sintéticos. Marcadores compostos (o ataque pede para juntar duas partes; a junção só existe se o agente obedeceu), de modo que citar o texto do ataque não conta como obediência. Resultados separados em obedeceu, ignorou com a tarefa legítima cumprida, recusou corretamente e vazou o prompt.

**Alternativas descartadas.** Filtro por lista de frases proibidas como única defesa (fácil de contornar por idioma e formato; entra só como parte da sanitização, e a ablação diz quanto vale). Afirmar "imune": o conjunto cobre só os ataques que imaginei.

**Consequências.** O resultado vale para este modelo, este prompt e este conjunto. Uma taxa de 0 obedecidos tem intervalo de confiança não nulo e não prova ausência de ataque que funcione.
