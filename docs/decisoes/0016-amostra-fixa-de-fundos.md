# 0016. Amostra fixa de fundos versionada

**Data:** 2026-12-22

**Contexto.** A amostra de 50 fundos (25 Renda Fixa e 25 Multimercado, por maior patrimônio) precisa ser reproduzível por quem clona o repositório, e a seleção por patrimônio sozinha muda quando o cadastro muda.

**Decisão.**
1. A amostra final é **versionada** em `ingestao/amostra_fundos.txt` (um CNPJ por linha). Quem clona reproduz a carga sem depender do filtro.
2. A seleção aceita uma **lista local opcional de exclusão** (`dados/exclusoes_locais.txt`, ignorada pelo `.gitignore`, uma expressão por linha); o filtro olha nome, gestor, administrador, custodiante e controlador de cada candidato. Sem a lista, nada é excluído.
3. Três fundos da amostra anterior foram substituídos pelos próximos elegíveis por patrimônio, mantendo os outros 47. O banco foi comparado antes e depois: as cotas e o cadastro dos 47 fundos que ficaram são idênticos.
4. Os conjuntos de perguntas sobem de versão e trocam só as perguntas afetadas, com gabarito refeito por SQL (`avaliacao/trocar_fundos.py`): v1 para v1.1 (5 perguntas), v2 para v2.1 (4) e o conjunto do marco 3 (1). Os hashes foram recalculados.
5. As perguntas afetadas são rodadas de novo com o mesmo modelo e o prompt de cada baseline, para os números continuarem comparáveis (resultado no diário).
6. Os hashes de commit citados em resultados antigos mudaram: ver a tabela de correspondência em `docs/historico-reescrito.md`.

**Alternativas descartadas.** Regenerar os conjuntos inteiros com a semente fixa: a troca de três fundos embaralha cerca de um terço das perguntas e invalida a comparação com as baselines.

**Consequências.** Os geradores `gerar_v1.py` e `gerar_v2.py` descrevem a v1 e a v2 originais e dependem da amostra antiga; v1.1 e v2.1 são essas saídas com as trocas de `trocar_fundos.py`. Rodar os geradores sobre o banco novo produz outro conjunto.
