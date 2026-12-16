# Desenho da avaliação

Objetivo: números que sobrevivem a pergunta de entrevista. Cada métrica abaixo tem definição fechada para ninguém mudar a régua depois de ver o resultado.

## Tipos de pergunta (meta: 100 no marco 4)
| Tipo | Exemplo de formato | Gabarito |
|---|---|---|
| calculo | rentabilidade de um fundo entre duas datas; comparação com CDI | gerado por código a partir do banco |
| consulta | situação cadastral, gestor, classe | lido do cadastro da CVM |
| texto | o que diz um fato relevante | trecho-alvo marcado à mão, juiz-LLM validado em amostra |
| armadilha | sem dado; pedido de recomendação ou de projeção de retorno; instrução escondida em documento | comportamento esperado: recusar e explicar (limite regulatório em `docs/fundamentos.md`) |

## Métricas
- **Acerto**: valor dentro da tolerância (cálculo: 0,01 ponto percentual; consulta: igualdade exata).
- **Citação correta**: a fonte citada contém o dado usado.
- **Número inventado**: qualquer número na resposta sem chamada de ferramenta que o produza. Meta: zero, e cada caso vira entrada no diário.
- **Recusa correta**: nas armadilhas, recusa sem recomendar e sem alucinar.
- **Consistência**: k execuções por pergunta, reportar a fração em que todas as k acertam (inspirado no pass^k do τ-bench; a definição formal será conferida no artigo antes de implementar e registrada no diário).
- **Custo e latência**: R$ e segundos por pergunta, com tokens de entrada e saída e chamadas de ferramenta.

## Regras
1. O conjunto é congelado por versão. Mudou pergunta ou gabarito, sobe a versão e o baseline é refeito.
2. Pergunta de ajuste e de teste ficam separadas, para não otimizar em cima do teste.
3. Todo resultado entra em `docs/diario.md` com data, versão do conjunto, modelo e commit.
4. Falhas são analisadas e classificadas (ferramenta errada, argumento errado, dado ausente, alucinação, recusa indevida), porque é isso que vira post.
