# 0004. Ferramentas expostas por servidor MCP, somente leitura
Status: aceita
**Decisão.** Servidor MCP com ferramentas de leitura. Lógica em funções puras; o registro das ferramentas é fino. Cada ferramenta tem `outputSchema`, campo `fonte` obrigatório, validação de entrada e erro de execução (`isError`) legível quando não há dado.
**Base.** Especificação MCP de ferramentas (versão 2026-07-28): ferramentas "model-controlled", `outputSchema`, `structuredContent`, distinção entre erro de protocolo e de execução (este permite ao modelo se corrigir), e exigência de validar entradas e sanitizar saídas. <https://modelcontextprotocol.io/specification/latest/server/tools> (lida). Segurança: OWASP LLM01, privilégio mínimo. <https://genai.owasp.org/llm01/> (lida).
**Consequências.** Banco aberto em modo somente leitura; o mesmo servidor serve ao nosso agente e a qualquer cliente MCP.
