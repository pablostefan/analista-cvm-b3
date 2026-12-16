# 0005. Só dados públicos, baixados sob demanda e fora do Git
Status: aceita
**Decisão.** Fontes: CVM (cadastro e informe diário de fundos, DFP, IPE), Banco Central (CDI, SGS série 12) e B3 (COTAHIST). Arquivos baixados ficam em `dados/`, ignorado pelo Git; o repositório guarda código, fixtures sintéticas e documentação.
**Base.** Formatos medidos em `docs/fontes.md`. A licença de redistribuição do COTAHIST não foi avaliada, por isso nada baixado é publicado. Regra do projeto: só dados públicos, nenhuma chave no repositório.
**Consequências.** Quem clonar o repositório roda a ingestão para obter os dados.
