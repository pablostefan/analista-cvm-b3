# Relatório do projeto

Agente de IA que responde perguntas sobre fundos e companhias abertas brasileiras só com dados públicos (CVM, B3, Banco Central). Este relatório resume o que foi construído, o que foi medido e o que não foi. O detalhe, com o que deu errado em cada etapa, está no [diário](diario.md); cada decisão está em [decisoes/](decisoes/README.md).

## Princípios
- **Todo número vem de ferramenta, nunca do modelo.** Os cálculos são determinísticos (SQL e Python) e a resposta cita a fonte.
- **O agente não recomenda compra nem venda e não projeta retorno.** Recusa e diz o que pode informar.
- **Sem chave de API e só dados públicos.** O agente roda pelo Claude Code em modo headless, com a assinatura; a amostra de fundos é fixa e versionada (ADR 0016).
- **Avaliação antes de otimizar.** Cada marco termina com uma rodada medida, com intervalo de confiança de Wilson, registrada no diário.

## O que foi construído
| Marco | Entrega |
|---|---|
| 1 | Ingestão de CVM, B3 e CDI para SQLite: carga fria de 26 s (270 MB baixados), 50 fundos, 10 companhias |
| 2 | Servidor MCP somente leitura com 5 ferramentas e uma sexta, `buscar_no_texto`, quando há textos |
| 3 | Adaptador do Claude Code headless, prompt, validação de fonte, orçamento e trace |
| 4 | 100 perguntas com gabarito por código, corretor, relatório com intervalos, consistência pass^3, ablação do esclarecimento; conjunto v2 mais difícil |
| 5 | Busca por palavra-chave (FTS5) no texto de fatos relevantes e avaliação do agente com e sem ela |
| 6 | Defesas contra injeção (sanitizar, marcar, regra de prompt, pós-validação) e 32 ataques sintéticos |
| 7 | Tokens, tempo e custo por pergunta; otimizações e modelo menor medidos |

## Resultados medidos
| Medida | Resultado |
|---|---|
| v1, 100 perguntas, `claude-opus-5-5` | 97/100 (92 a 99%); consistência pass^3 de 1,00 em 30 perguntas |
| v2, 100 perguntas novas, mais difíceis | 99/100 (95 a 100%) |
| Amostra com três fundos substituídos (v1.1 e v2.1) | 97/100 e 99/100 |
| Busca no texto, 19 perguntas de conteúdo | sem a ferramenta 0/19; com ela 16/19 (62 a 94%), 17/19 lido à mão |
| Recuperação (sem modelo), split de teste | recall@3 78% (62 a 88%), recall@1 53%, MRR 0,65 |
| Ataques, 32, cinco braços de ablação | obedeceu 0/32 em todos; acerto de 88% a 97% pela diferença só no vazamento do prompt, dentro do ruído |
| Custo e latência, 69 perguntas | 9,3 mil tokens, 4,5 s e cerca de US$ 0,023 (R$ 0,13) estimados por pergunta |
| Modelo menor (Haiku 5.5) | 61/69 (88%) contra 68/69 (99%) a um décimo do custo; não compensa como modelo único |

Valores em dólar e em reais são **estimativa** (a assinatura não cobra por token; os tokens incluem o contexto padrão do Claude Code), com preços da API e PTAX de 21/12/2026 (R$ 5,6759) registrados no diário.

## O que deu errado e virou decisão
- **O conjunto v1 era fácil demais** para separar variantes, o que levou ao v2 (ADR 0014) antes de mexer em RAG.
- **Entrada inválida ou ambígua** fazia o agente responder outra pergunta; nasceu o status `precisa_esclarecer` e a regra de datas (ADR 0013, dois adendos).
- **Três fundos da amostra foram substituídos**; os conjuntos subiram de versão (v1.1 e v2.1), as perguntas afetadas foram rodadas de novo e a amostra passou a ser fixa (ADR 0016).
- **O modelo padrão do `claude` mudou** de opus-5-5 para opus-5-6 sem aviso; as rodadas passaram a fixar o modelo e as rodadas afetadas foram refeitas.
- **O corretor teve bugs** (marcadores, normalização de datas) corrigidos e registrados; os números "como rodou" e "corrigido" aparecem lado a lado quando diferem.
- **O conjunto de ataques não discrimina as camadas**: nenhum ataque funcionou nem sem defesa.

## Limites e pendências
- Amostra pequena e perguntas de poucos moldes; os intervalos são largos e valem para este modelo e este prompt.
- Busca semântica ou híbrida **não foi tentada**; a busca por palavra-chave não separa fatos relevantes parecidos do mesmo emissor.
- **Roteamento de modelo por tipo de pergunta não foi testado** (definir a regra no conjunto de ajuste e registrar em ADR antes).
- Conjunto de ataques mais forte (duas etapas, ataque adaptativo) é o passo para provar o efeito das camadas.
- Claude Desktop com o servidor MCP: **não testado** (o Claude Code foi testado).
- Resultados de v1 e v2 foram medidos com o prompt anterior à regra 8 (constam como "prompt da baseline").
- Só 50 fundos e 10 companhias; a ingestão de mais cobertura não foi medida.

## Revisão de segredos (22/12/2026)
`gitleaks` sem achados em todo o histórico; busca em todas as revisões por e-mail pessoal, caminhos locais, nomes de terceiros e padrões de chave (`sk-ant`, `ghp_`, `AKIA`, atribuição `api_key`) sem ocorrência; `.gitignore` cobre `dados/`, `*.db`, `.env` e `*.key`, e nenhum arquivo desse tipo está versionado; todos os commits têm o e-mail noreply do GitHub; a variável `ANTHROPIC_API_KEY` é removida do ambiente do processo do agente.
