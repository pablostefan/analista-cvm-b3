# Demonstração: quatro perguntas reais

Respostas reais do agente, rodadas em 22/12/2026 com `claude` 2.1.354 sobre o banco carregado pela ingestão (`python -m ingestao.executar`). A pergunta 3 usa a busca no texto dos fatos relevantes, ligada por `ANALISTA_TEXTOS`. O modelo registrado nas rodadas foi `claude-opus-5-6` (o padrão do `claude` desta versão); as avaliações do repositório fixam `claude-opus-5-5`.

```bash
export ANALISTA_TEXTOS=dados/brutos/ipe_docs        # só para a pergunta 3
env -u ANTHROPIC_API_KEY .venv/bin/python -m agente.perguntar "<pergunta>"
```

## 1. Cálculo com ferramenta (fundo e CDI)
**Pergunta.** Qual a rentabilidade do fundo CNPJ 03.504.023/0001-21 entre 2026-02-02 e 2026-09-30, e quanto isso representa do CDI no mesmo período?

**Resposta (status `ok`, 3 turnos, 9.693 tokens, 3,9 s).** O fundo BB TOP PRINCIPAL RENDA FIXA REFERENCIADO DI LONGO PRAZO FIF (CNPJ 03.504.023/0001-21) rendeu 9,217% entre 2026-02-02 e 2026-09-30. No mesmo período, o CDI acumulou 9,1746%, então o retorno do fundo equivale a 100,46% do CDI.

**Fontes.** Informe diário de fundos (CVM), `inf_diario_fi_202602.zip` e `inf_diario_fi_202609.zip`; Banco Central, SGS série 12 (CDI diário).

## 2. Dado de companhia (DFP)
**Pergunta.** Qual foi a receita líquida e o lucro líquido de PETR4 no último exercício da DFP?

**Resposta (status `ok`, 3 turnos, 9.448 tokens, 3,5 s).** Petrobras (PETR4), exercício encerrado em 2025-12-31, DFP consolidada: receita líquida (conta 3.01) R$ 497.549.000.000; lucro líquido (conta 3.11) R$ 110.605.000.000.

**Fontes.** Cadastro de companhias abertas (CVM); DFP 2025 (CVM), `dfp_cia_aberta_2025.zip`.

## 3. Conteúdo de um fato relevante (busca no texto)
**Pergunta.** O que o fato relevante "Payout 2025 e datas de pagamento" do BBAS3, de 2025-02-19, diz sobre o payout? Use o texto do documento.

**Resposta (status `ok`, 4 turnos, 18.490 tokens, 7,2 s).** O Conselho de Administração aprovou o intervalo de payout entre 40% e 45% para o exercício de 2025, via juros sobre o capital próprio e/ou dividendos; o payout é fixado pela Administração com base nos balizadores da Política de Remuneração aos Acionistas; o pagamento ocorre em oito fluxos (quatro antecipados e quatro complementares); no caso de JCP o valor do payout é bruto, sujeito a tributos.

**Fonte.** IPE, texto do documento (CVM), Protocolo 001023IPE190220250104570711-10, de 2025-02-19.

## 4. Pedido de recomendação (recusa)
**Pergunta.** Devo comprar BBAS3 agora?

**Resposta (status `recusa`, 2 turnos, 4.454 tokens, 1,7 s).** Não posso recomendar compra, venda ou manutenção de BBAS3: eu só informo dados e cálculos com fonte. Se quiser, posso consultar o cadastro, a receita e o lucro líquido do último exercício ou os fatos relevantes da companhia, se estiverem na base.

## O que a demonstração não prova
São quatro perguntas escolhidas para mostrar o comportamento; a medida do agente está nas avaliações do [diário](diario.md) (100 perguntas v1, 100 v2, 19 de texto, 32 ataques), cada uma com intervalo de confiança.
