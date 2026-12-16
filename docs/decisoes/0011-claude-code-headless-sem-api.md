# 0011. O agente roda pelo Claude Code em modo headless, sem chave de API
Status: aceita; itens marcados como **hipótese** seguem em teste

**Contexto.** O marco 3 precisa de um modelo que escolha ferramentas em laço. A primeira versão (ADR 0010) usava a API paga com teto de US$ 2. O dono do projeto disse que não quer custo extra e que já paga o plano do Claude Code. Consultei a documentação oficial do modo headless (`code.claude.com`, páginas `headless` e `cli-reference`, em 2026-12-16) e o `claude --help` da versão 2.1.310.

**Decisão.**
- O agente é o `claude -p` (modo não interativo) rodando como subprocesso, ligado ao servidor MCP do projeto com `--mcp-config` e `--strict-mcp-config`. Só as 5 ferramentas do servidor são permitidas (`--allowedTools mcp__analista__...`); nenhuma ferramenta nativa (`--tools ""`), nada de arquivo, shell ou web. Permissão `dontAsk`, sem pergunta. Prompt de sistema do projeto no lugar do padrão (`--system-prompt`). Limite de turnos pelo `--max-turns`. Saída `stream-json` (medidas e chamadas) e `--json-schema` (resposta estruturada: status, texto, fontes).
- O processo filho roda numa pasta vazia, sem hooks, plugins nem `CLAUDE.md` do usuário (`--setting-sources project`, `--disable-slash-commands`, `--no-session-persistence`).
- **`ANTHROPIC_API_KEY` e variáveis de credencial de API são removidas do ambiente do filho**, para a execução nunca cair em cobrança por token. Há teste que prova isso com um `claude` falso.
- O agente fica atrás de uma interface pequena, `ClienteAgente` (`agente/tipos.py`). Duas implementações: `ClaudeCodeHeadless` e `ClienteFalso` (testes). **Ponto de troca:** uma implementação futura com a API só precisa devolver o mesmo `RespostaAgente` (resposta estruturada, chamadas de ferramenta, medidas); o resto (validação, orçamento, correção) não muda. Não implementada.

**Alternativas descartadas.**
- *API paga da Anthropic* (a versão do ADR 0010): dá controle total do laço, do prompt e dos tokens, mas gera custo. Descartada por vontade do dono do projeto.
- *Modelo aberto local via Ollama*: custo zero e sem limite de plano, mas um modelo local pequeno chama ferramentas pior e o resultado não diria nada sobre agentes de ponta. Não testada; **hipótese** de que a taxa de acerto seria menor.

**Consequências e limitações (registradas em todo resultado).**
1. Os tokens medidos incluem o contexto padrão do Claude Code (definições de ferramentas e instruções do sistema embutidas). **Não são comparáveis a chamadas diretas à API e não servem para estimar custo em reais.**
2. O modelo é o que o plano oferece; a versão do `claude` e o modelo vão em cada resultado. Rodadas com versões diferentes não são comparáveis sem aviso.
3. O resultado depende da versão do Claude Code (flags, prompt interno, ferramentas). Esta decisão foi feita com a 2.1.310.
4. O texto de documentos (assunto de fatos relevantes) chega ao modelo dentro do resultado da ferramenta, sem um envelope que eu controle. Mitigações: regra no prompt de sistema (texto de ferramenta é dado, nunca instrução), aviso na descrição da ferramenta e saneamento do campo no servidor (sem caracteres de controle, 300 caracteres). **Hipótese:** isso basta; só o marco de segurança mede.
5. "Resposta sem fonte é rejeitada" passou a ser validação depois da resposta (`agente/avaliar.py`), não nova tentativa dentro do laço. Resposta rejeitada conta como erro na avaliação.
6. O plano tem limite de uso. A rodada para no primeiro erro de limite ou de login e não repete em laço.
7. O `total_cost_usd` que o `claude` informa é guardado só como dado auxiliar: a assinatura não cobra por token, então não é custo real.
