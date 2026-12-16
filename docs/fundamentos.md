# Fundamentos: por que o projeto é desenhado assim

Cada decisão de arquitetura aponta para uma fonte. Marcas de leitura: **[lida]** significa que o texto da página ou o resumo oficial (abstract) foi aberto e conferido em 2026-12-16; **[parcial]** significa que só o abstract foi lido, então nada além dele é afirmado. Nenhum artigo foi lido por inteiro: quem for citar um número de um artigo deve abrir o PDF antes.

## 1. Linha de raciocínio

1. **Todo número vem de ferramenta determinística.** O modelo escolhe a ferramenta e redige a resposta. Justificativa de projeto, não de literatura: aritmética e dados financeiros exatos são o ponto em que um erro é mais caro e mais fácil de testar por código.
2. **Começar pelo mais simples.** A Anthropic separa *workflows* ("LLMs and tools are orchestrated through predefined code paths") de *agentes* ("LLMs dynamically direct their own processes and tool usage") e recomenda "finding the simplest solution possible, and only increasing complexity when needed", acrescentando complexidade só quando ela "demonstrably improves outcomes". Também recomenda cuidar do desenho das ferramentas (a "agent-computer interface") com documentação e testes, e usar as APIs diretamente antes de frameworks, que podem esconder prompts e respostas. [lida] <https://www.anthropic.com/engineering/building-effective-agents>
   **Consequência aqui:** começamos com uma chamada de modelo com ferramentas e laço limitado (passos e custo). Só evoluímos para roteamento ou orquestração se a avaliação mostrar ganho medido.
3. **Ferramentas via MCP.** Na especificação (versão 2026-07-28), ferramentas são "model-controlled", têm `inputSchema` e `outputSchema` opcional, devolvem `structuredContent`, e separam erro de protocolo de erro de execução (`isError: true`), este último pensado para o modelo se corrigir. A seção de segurança exige que servidores validem todas as entradas, apliquem controle de acesso, limitem a taxa e sanitizem saídas, e recomenda que clientes registrem o uso das ferramentas. [lida] <https://modelcontextprotocol.io/specification/latest/server/tools>
   **Consequência aqui:** cada ferramenta terá `outputSchema` com campo de fonte obrigatório, validação de entrada (datas, CNPJ) e erros de execução claros, como "sem dado para o período".
4. **Texto longo entra por RAG; dado numérico não.** O RAG original combina um gerador pré-treinado com um índice denso de passagens para tarefas que exigem conhecimento (Lewis et al., 2020). [parcial] <https://arxiv.org/abs/2005.11401> Além disso, Liu et al. (2023) mostram que o desempenho dos modelos cai quando a informação relevante está no meio de contextos longos, mesmo em modelos feitos para contexto longo. [parcial] <https://arxiv.org/abs/2307.03172>
   **Consequência aqui:** recuperar poucos trechos curtos, em vez de despejar o documento inteiro no contexto. A escolha de chunking é **hipótese**, medida no marco 5 por recall da recuperação.
5. **Avaliação antes de otimização.** Nenhuma mudança de prompt, chunking ou modelo entra sem rodar o conjunto de avaliação e registrar a diferença (alinhado ao ponto 2).

## 2. Limite regulatório e de produto

Lido na Resolução CVM 20/2021 (consolidada com as alterações das Resoluções 179/2023 e 216/2024): [lida pelo resumo, conferir o texto antes de citar artigo] <https://conteudo.cvm.gov.br/export/sites/cvm/legislacao/resolucoes/anexos/001/resol020consolid.pdf>

- "Analista de valores mobiliários" é quem, profissionalmente, produz relatórios de análise para divulgação a terceiros; "relatório de análise" inclui textos e estudos sobre valores mobiliários específicos ou emissores determinados que possam influenciar decisões de investimento (art. 1º). A atividade exige credenciamento (art. 3º).
- A norma **não define "recomendação"**; trata dela dentro do relatório, exigindo separar fatos de opiniões e projeções (art. 19) e declarar conflitos de interesse (art. 21). Comunicação não pode prometer rentabilidade futura (art. 14).

**O que isso muda no projeto.** O agente é uma ferramenta educacional que responde perguntas factuais e calculadas com fonte, e não produz relatório de análise nem opinião. Por isso a regra "nunca recomendar compra ou venda" é requisito de produto, e o teste de recusa (marco 6) mede esse limite. Também fica proibido o agente emitir projeção ou prometer retorno. **Aviso:** isto é leitura de engenharia, não parecer jurídico. Antes de qualquer divulgação pública do agente funcionando com perguntas livres sobre emissores específicos, vale conferir o enquadramento com quem entende da norma; o repositório e os posts descrevem um projeto educacional e trazem o aviso.

## 3. Segurança

Documentos públicos podem carregar instruções escondidas (injeção indireta de prompt). A página OWASP LLM01 define injeção indireta como conteúdo externo controlado por atacante, com instruções que podem nem ser visíveis a um humano, e lista mitigações: privilégio mínimo, humano no circuito para operações privilegiadas, segregação de conteúdo não confiável, tratar o LLM como usuário não confiável, e revisão periódica de entradas e saídas. Ressalta que não existe prevenção infalível dentro do próprio modelo. [lida] <https://genai.owasp.org/llm01/>

**Consequências aqui:** ferramentas somente leitura, sem rede aberta nem escrita; texto recuperado marcado como dado e nunca como instrução; fonte obrigatória na saída; log de cada chamada de ferramenta; e uma meta honesta no marco 6: reportar a taxa de ataques bloqueados num conjunto fixo, sem afirmar imunidade.

## 4. Avaliação

- **Confiabilidade, não só média.** O τ-bench avalia agentes com ferramentas e regras de domínio em conversas simuladas, compara o estado final do banco ao estado-objetivo e propõe a métrica pass^k para consistência em tentativas repetidas. Resultado citado no abstract: mesmo modelos de ponta acertam menos de 50% das tarefas e têm pass^8 abaixo de 25% no domínio de varejo. [lida em 2026-12-16 (texto do PDF, seções 1, 3 e 5): na seção 3, "Pass^k metric", pass^k é "a chance de que todas as k tentativas independentes da tarefa deem certo, na média das tarefas"; para uma tarefa rodada n vezes com c sucessos, o estimador não viesado é C(c,k)/C(n,k), média sobre as tarefas (e pass@k = 1 − média de C(n−c,k)/C(n,k)); pass^1 = pass@1 = média de c/n; implementado em `avaliacao/relatorio.py`] <https://arxiv.org/abs/2406.12045>
  **Consequência aqui:** rodar cada pergunta k vezes e reportar a fração de perguntas acertadas em todas as k. Avaliar pelo **estado/saída verificável** (número e fonte), como o τ-bench faz com o banco.
- **RAG em três dimensões.** O RAGAS aponta que a avaliação precisa separar a recuperação, o uso fiel do contexto e a qualidade da geração, e propõe métricas que dispensam anotação humana de referência. [parcial; nomes e fórmulas das métricas ficam por ler] <https://arxiv.org/abs/2309.15217>
  **Consequência aqui:** medir recall da recuperação separado da qualidade da resposta.
- Gabarito gerado por código sempre que possível. Juiz-LLM apenas para perguntas de texto, validado contra amostra rotulada à mão. Detalhes em `docs/avaliacao.md`.

## 5. O que ainda não sabemos

- Se RAG supera busca por palavra-chave neste corpus (marco 5).
- Custo e latência por pergunta (a partir do marco 3).
- Cobertura real dos dados da CVM na amostra (marco 1).
- Métricas do RAGAS (ler o artigo). A definição de pass^k já foi conferida (ver acima).
