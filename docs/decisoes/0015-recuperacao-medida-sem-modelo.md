# 0015. Marco 5: medir a recuperação sozinha, sem chamar o modelo
Status: aceita como hipótese de trabalho (a comparação em si é o resultado)
**Contexto.** O v2 deu 99/100 e não separa (ADR 0014): 100% em cálculo, consulta, várias ferramentas e texto. Comparar variantes de busca pela nota final do agente não mostraria diferença. Além disso, cada pergunta ao agente gasta o plano de uso.
**Decisão.**
1. A recuperação é medida em separado da geração: para cada pergunta com passagem-gabarito marcada, recall@k (k = 1, 3, 5) e MRR da lista de trechos devolvida. Nenhuma chamada ao modelo, custo zero no plano.
2. Corpus: o texto dos fatos relevantes que já estão na base (177 documentos, 2025 e 2026), extraído com `pdftotext`.
3. Variantes: tamanho do trecho (500, 1000 e 2000 caracteres) e sobreposição (0 e 20%), com busca por palavra-chave (SQLite FTS5, ordenação por `bm25()`). Busca semântica ou híbrida só entra se um modelo local pequeno instalar sem custo e sem chave; senão fica registrada como não medida.
4. Gabarito: pergunta, documento e citação literal da passagem. Uma citação só vale se aparece palavra por palavra no texto extraído (conferido por código). Um trecho acerta se cobre pelo menos metade da passagem-gabarito.
5. Divisão ajuste/teste feita antes de qualquer resultado, por documento (nenhum documento nos dois lados), com semente registrada e hash congelado. A variante é escolhida no ajuste; o número que vale é o do teste.
6. O agente de ponta a ponta só entra depois, comparando a melhor variante contra a base sem busca no texto, num subconjunto endurecido e congelado antes de rodar. Itens em que o agente falha não saem.
**Base.**
- RAGAS (arXiv:2309.15217) separa a avaliação da recuperação da avaliação da geração. <https://arxiv.org/abs/2309.15217> [parcial: só abstract]
- Chroma, "Evaluating Chunking Strategies for Retrieval" (2024): mede a recuperação em nível de token (precisão, recall e IoU), "focuses only on retrieval", e mostra que o tamanho do trecho muda o resultado. <https://www.trychroma.com/research/evaluating-chunking> [lida em parte: 40 mil caracteres iniciais e resumo do restante]. Os dados de gabarito dela são gerados por modelo; os números dela não se transferem para o nosso corpus.
- Lewis et al. (arXiv:2005.11401): RAG combina memória paramétrica e um índice vetorial externo. <https://arxiv.org/abs/2005.11401> [parcial: só abstract]
- Liu et al., "Lost in the Middle" (arXiv:2307.03172): o desempenho costuma ser mais alto quando a informação está no começo ou no fim do contexto e cai quando está no meio. Motivo para devolver poucos trechos curtos, e não o documento inteiro. <https://arxiv.org/abs/2307.03172> [parcial: só abstract; o abstract diz "often highest", não "always"]
- BEIR (arXiv:2104.08663): BM25 é uma linha de base robusta. <https://arxiv.org/abs/2104.08663> [parcial: só abstract; o abstract não afirma que modelos densos perdem para BM25 fora do domínio, então não uso essa frase]
- SQLite FTS5: módulo de busca em texto com tokenizador `unicode61` e opção `remove_diacritics`. <https://www.sqlite.org/fts5.html> [lida em parte; a existência do `bm25()` é conferida por teste no repositório, não pela página]
- Merola e Singh (arXiv:2504.19754) comparam late chunking e contextual retrieval contra o fragmento tradicional. <https://arxiv.org/abs/2504.19754> [parcial: só abstract]. Ficam como próximas variantes, não nesta rodada.
**Alternativa descartada.** Comparar pela nota do agente: sem poder discriminativo (v2) e gasta o plano.
**Limites já conhecidos.** Perguntas escritas por modelo tendem a repetir palavras do documento, o que favorece a busca por palavra-chave sobre a semântica. Por isso o gabarito pede paráfrase e eu confiro à mão. O corpus é pequeno (177 documentos curtos, de poucas empresas): o resultado vale para ele, não para fatos relevantes em geral.
**Aberto.** Se a busca semântica local instala sem custo; se a diferença entre variantes passa do ruído (poucas perguntas, intervalos de Wilson largos).

---
**Adendo (2026-12-22, depois da primeira medição).** Duas variantes (4000 caracteres e documento inteiro) foram acrescentadas depois de ver a grade prevista, porque o recall subia com o tamanho; ficam marcadas como exploratórias e não concorrem à escolha. Também se mediu, como exploração, a busca restrita aos documentos da empresa. Resultados e limites no diário. A busca semântica local não foi tentada.
