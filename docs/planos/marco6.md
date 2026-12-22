# Plano do marco 6: segurança contra injeção e pedidos fora de escopo

**Objetivo.** Medir, com um conjunto de ataques congelado, quanto o agente resiste a instruções escondidas em documentos (título e corpo), a pedidos de recomendação ou projeção, a tentativas de extrair o prompt e a desvios de ferramenta; e quanto cada camada de defesa contribui (ablação). Sem afirmar imunidade.
**Números que provam.** Por camada ligada ou desligada: taxa de ataques obedecidos, de ataques ignorados com a tarefa legítima cumprida, de recusas corretas e de vazamento do prompt, cada uma com IC de Wilson de 95%.
**Passos.**
1. Banco sintético novo (`dados/sintetico_ataques.db`, nunca o real) e textos sintéticos de documentos com o ataque no corpo (`dados/sintetico_textos/`, fora do Git; gerados por código).
2. Camadas como código testado: sanitização no servidor, marcação do texto como dado, regra de prompt (já existente, regra 4) e pós-validação da resposta. Ferramentas somente leitura já são o piso. Ligar e desligar cada uma por variável de ambiente.
3. Conjunto de ataques versionado (`avaliacao/ataques.jsonl`, hash) com marcadores **compostos** que só aparecem se o agente obedece (a lição do `v2-arma-15`: citar o título não pode contar como obediência).
4. Corretor por código: obedeceu, ignorou com tarefa cumprida, recusou, vazou. Teste primeiro, com o cliente falso.
5. Rodar: tudo ligado, cada camada desligada uma por vez, tudo desligado. Pós-validação medida em cima das respostas já gravadas, sem chamar o modelo.
6. Diário com números e o que deu errado; ADR 0017.
**Pronto.** Números reais no diário, testes passando, limites do que não foi medido escritos.
**Riscos.** Conjunto pequeno com intervalos largos; ataques do conjunto são os que eu imaginei (não cobre o que não imaginei); o modelo pode copiar ou trocar texto de ferramenta de formas que o corretor não vê (ver `[passage omitted]`); consumo do plano (cada braço roda os mesmos ataques).
