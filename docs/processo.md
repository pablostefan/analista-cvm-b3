# Processo de trabalho e ferramentas

Como o projeto é construído com assistência de IA, o processo também é decisão registrada.

| Prática | Uso no projeto | Quando |
|---|---|---|
| Teste primeiro (TDD) | Funções de cálculo e validação nascem com teste; bug vira teste de regressão | Todo marco |
| Verificar antes de afirmar | Nenhum número entra no diário ou no README sem comando rodado e saída conferida | Fim de cada marco |
| Plano escrito por marco | Plano curto antes de codar: objetivo, número que prova, critérios | Início de cada marco |
| Documentação da API do modelo | Consultar a referência oficial (modelos, preços, uso de ferramentas, cache) antes de escrever o agente; preços e modelos mudam | Marcos 3 e 7 |
| Revisão de código e de segurança | Revisar o diff antes de fechar o marco; checar segredos antes de qualquer publicação | Fim de marco e antes de tornar público |
| Diário | Data, feito, decisão, número, erro | Todo marco |

Regra: o que a IA escreve é conferido por teste ou por medição, nunca aceito pela aparência.
