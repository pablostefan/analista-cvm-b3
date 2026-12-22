# Plano do marco 5: busca no texto dos fatos relevantes

**Objetivo.** Dar ao agente uma ferramenta que encontra trechos no texto dos fatos relevantes, e escolher o chunking por medida (ADR 0015), sem gastar o plano de uso.
**Número que prova.** recall@1/3/5 e MRR por variante, no conjunto de teste, com IC de Wilson no recall; tamanho médio do trecho devolvido.
**Passos.**
1. Baixar e extrair o texto dos 177 fatos relevantes (`ingestao/documentos.py`, testes offline). Guardar em `dados/brutos/ipe_docs/` (fora do Git).
2. Montar o conjunto de recuperação (`avaliacao/recuperacao.jsonl`): cerca de 60 perguntas em cerca de 30 documentos, com citação literal verificada por código; divisão por documento; hash congelado. Rascunho das perguntas por subagente barato; eu confiro cada uma.
3. Recuperador (`mcp_server/busca.py`): chunking por tamanho e sobreposição, FTS5 com `bm25()`. Teste primeiro.
4. Medir (`avaliacao/medir_recuperacao.py`): grade de variantes no ajuste, melhor no teste. Registrar no diário.
5. Só depois: ferramenta MCP `buscar_no_texto` e comparação do agente com e sem ela (subconjunto endurecido congelado antes). Passo 5 não entra neste ciclo se o limite do plano apertar.
**Critérios de pronto do ciclo.** Passos 1 a 4 feitos, números reais no diário, testes passando.
**Riscos.** PDFs sem texto ou com tabela ilegível; perguntas que copiam o documento e inflam o recall; poucas perguntas, intervalos largos; busca semântica local pode não instalar.
