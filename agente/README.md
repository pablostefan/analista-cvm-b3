# agente/

Agente de perguntas e respostas sobre fundos e companhias. Usa o Claude Code em modo headless (`claude -p`) com a assinatura do usuário: **sem chave de API** (ADR 0011). O número vem sempre de ferramenta; o agente nunca recomenda compra ou venda.

| Arquivo | Papel |
|---|---|
| `headless.py` | adaptador do `claude -p`: monta o comando, lê o stream-json, mede tokens, tempo e uso do plano |
| `prompt.py` | prompt de sistema e esquema da resposta (status `ok`, `sem_dado`, `recusa`, `precisa_esclarecer`) |
| `avaliar.py`, `verificar.py` | validação da fonte citada e conferência de números contra as saídas das ferramentas |
| `orcamento.py` | teto de tokens e de minutos por rodada |
| `falso.py` | cliente falso para testes sem custo |
| `perguntar.py` | linha de comando de uma pergunta |

```bash
claude auth login                       # uma vez, com a assinatura
.venv/bin/python -m agente.perguntar "Qual a rentabilidade do fundo ... entre 2026-03-02 e 2026-06-30?"
```
Os testes não precisam do `claude`: rodam com o cliente falso.
