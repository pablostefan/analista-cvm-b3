# 0009. Decisões do marco 2: versões, datas efetivas e lucro líquido
Status: aceita; itens marcados como **hipótese** seguem em teste

**Contexto.** O servidor MCP do marco 2 (ADR 0004) precisou de três escolhas que mudam o resultado das ferramentas e, portanto, o gabarito da avaliação. Os números e o que deu errado estão em `docs/diario.md`, marco 2.

## A. Python mínimo 3.12 e `mcp>=2.3,<3`
**Decisão.** `requires-python >= 3.12` e `mcp>=2.3,<3`; o servidor usa `MCPServer` (no SDK 2.x, `FastMCP` foi renomeado).
**Alternativas.** Manter Python 3.11 e `mcp>=1.0` (descartada: o esqueleto do marco 0 importava `FastMCP` e nunca rodou com o SDK instalado).
**Base.** O SDK instalado é o 2.x. Os `TypedDict` que geram o `outputSchema` exigem Python 3.12 por causa do pydantic. **Hipótese:** não testei no 3.11.
**Consequências.** Quem usar 3.11 precisa atualizar. Se o SDK 3.x mudar a API, novo ADR.

## B. Datas efetivas da rentabilidade
**Decisão.** Início = primeira cota em ou depois de `data_inicio`; fim = última cota em ou antes de `data_fim`. Se a cota efetiva estiver a mais de 7 dias da data pedida, a ferramenta responde "sem dado para o período". Datas pedidas e efetivas voltam na saída. O CDI acumulado vai do dia seguinte à data inicial efetiva até a data final efetiva (a cota inicial já embute o CDI do próprio dia; mesma convenção do marco 1).
**Alternativas.** Exigir cota exatamente na data pedida (descartada: datas em fim de semana e feriado são comuns nas perguntas); usar a cota em ou antes nas duas pontas (descartada: o período efetivo poderia começar antes do pedido).
**Base.** Escolha de projeto, sem fonte externa. **Hipótese:** o limite de 7 dias é arbitrário, não foi testado contra perguntas reais.
**Consequências.** **O gabarito do marco 4 deve usar a mesma regra**, senão o acerto mede diferença de convenção e não erro do agente. Mudar a regra sobe a versão do conjunto de avaliação (`docs/avaliacao.md`, regra 1).

## C. Lucro líquido e receita da DFP
**Decisão.** Receita = conta 3.01 da DRE consolidada do último exercício. Lucro líquido = conta de primeiro nível da DRE (3.NN) cujo nome contém "Consolidado do Período"; o código e o nome da conta vão na saída para conferência.
**Alternativas.** Fixar a conta 3.11 (descartada: no Itaú o lucro consolidado é a 3.09).
**Base.** Contas da DRE das 10 companhias da amostra conferidas no banco; as 10 devolveram receita e lucro sem aviso. **Hipótese:** a regra por nome vale para as outras companhias abertas, não verificado.
**Avisos.** Em bancos, a conta 3.01 é "receitas da intermediação financeira" e **não é comparável** à receita de uma empresa não financeira; o agente não deve compará-las sem avisar. O lucro dessa linha inclui participação de minoritários.
**Consequências.** Perguntas de comparação entre setores precisam de gabarito que respeite o aviso.
