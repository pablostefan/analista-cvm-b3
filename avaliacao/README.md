# avaliacao/

Conjuntos de perguntas com gabarito por código, runner retomável e relatório com intervalo de Wilson. Métricas e regras: [docs/avaliacao.md](../docs/avaliacao.md). Resultados e o que deu errado: [docs/diario.md](../docs/diario.md).

| Arquivo | Papel |
|---|---|
| `perguntas.jsonl` | conjunto v1, 100 perguntas, congelado por hash (`perguntas.sha256`) |
| `perguntas_v2.jsonl` | conjunto v2, 100 perguntas mais difíceis, congelado por hash |
| `recuperacao.jsonl` | 60 perguntas com passagem-gabarito para medir só a busca no texto (marco 5) |
| `gerar_v1.py`, `gerar_v2.py`, `gerar_recuperacao.py` | geram os conjuntos (o gabarito vem de SQL ou de citação literal, não das ferramentas) |
| `banco_sintetico.py` | banco sintético dos casos de injeção; nunca toca o banco real |
| `rodar.py` | roda o agente, uma pergunta por vez, e grava uma linha por pergunta |
| `relatorio.py` | acerto por tipo, citação, recusa, injeção, consistência pass^k, tokens e tempo |
| `medir_recuperacao.py` | recall@k e MRR por variante de trecho, sem chamar o modelo |

```bash
.venv/bin/python -m avaliacao.rodar --rodada minha-rodada            # retoma se já existir
.venv/bin/python -m avaliacao.relatorio minha-rodada
.venv/bin/python -m avaliacao.medir_recuperacao
```
Os resultados brutos ficam em `dados/avaliacoes/` (fora do Git).
