# 0003. Começar pelo laço simples com ferramentas, não por multiagente
Status: aceita
**Decisão.** Uma chamada de modelo com ferramentas e laço limitado em passos e custo (marco 3). Roteamento ou orquestração só entram se a avaliação mostrar ganho medido.
**Base.** Anthropic, "Building effective agents": "finding the simplest solution possible, and only increasing complexity when needed"; usar APIs diretamente antes de frameworks, que podem esconder prompts e respostas. <https://www.anthropic.com/engineering/building-effective-agents> (lida).
**Consequências.** Menos código para depurar e para explicar; cada aumento de complexidade vira ADR com número antes e depois.
