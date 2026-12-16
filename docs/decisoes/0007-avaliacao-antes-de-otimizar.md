# 0007. Avaliação com gabarito por código, antes de otimizar
Status: aceita
**Decisão.** Conjunto versionado e congelado, gabarito gerado por código sempre que possível, juiz-LLM só para perguntas de texto e validado contra amostra rotulada à mão. Consistência medida repetindo cada pergunta k vezes. Detalhes e métricas em `docs/avaliacao.md`.
**Base.** τ-bench propõe medir consistência por pass^k e avaliar pelo estado final verificável; no abstract, agentes de ponta ficam abaixo de 50% de acerto e abaixo de 25% em pass^8 no varejo. <https://arxiv.org/abs/2406.12045> (abstract e seções 1, 3 e 5 lidos; pass^k = média sobre as tarefas de C(c,k)/C(n,k), seção 3, implementado no marco 4). RAGAS: separar recuperação, uso do contexto e geração. <https://arxiv.org/abs/2309.15217> (abstract lido).
**Consequências.** Nenhuma mudança de prompt, chunking ou modelo entra sem rodar a avaliação e registrar a diferença no diário.
