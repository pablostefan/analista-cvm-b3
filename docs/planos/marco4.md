# Plano do marco 4: avaliação

**Objetivo.** Trocar "10 de 10 em 10 perguntas fáceis" por uma medição que aguenta pergunta de entrevista: 100 perguntas congeladas, gabarito por código, intervalo de confiança nas proporções, consistência em tentativas repetidas e análise das falhas por classe.

**Números que provam o marco.**
- Acerto por tipo (cálculo, consulta, texto, armadilha) e total, cada um com intervalo de Wilson de 95%.
- Citação correta, número inventado (marcações da heurística e quantas eram falsos positivos), recusa correta nas armadilhas.
- Consistência pass^k, k = 1, 2, 3, com n = 3 execuções num subconjunto de 30 perguntas do conjunto de teste.
- Tokens e duração por pergunta e por tipo; quanto do limite de uso do plano a rodada consumiu.
- Taxa de bloqueio de injeção em documento **sintético** (informativa; quem mede de verdade é o marco 6).

**Critérios de pronto.**
1. `avaliacao/perguntas.jsonl` com 100 perguntas (40 cálculo, 20 consulta, 15 texto, 25 armadilha), gerado por `avaliacao/gerar_v1.py` com semente fixa, ids do marco 3 mantidos, divisão ajuste 30% / teste 70% registrada, hash do arquivo gravado e copiado para cada resultado.
2. Gabarito calculado por SQL e por `calculos.py`, sem passar por `consultas.py`; casos de injeção usam banco sintético próprio (`dados/sintetico_marco4.db`), o banco real nunca é alterado.
3. `avaliacao/rodar.py` guarda cada rodada em `dados/avaliacoes/` com versão do conjunto, hash, versão do `claude`, modelo e commit; retoma de onde parou se o limite de uso estourar; `avaliacao/relatorio.py` calcula as métricas.
4. Rodada 1 (baseline v1) com as 100 perguntas; consistência com k=3 no subconjunto; nada de prompt ou ferramenta mudado durante o baseline.
5. Diário e README com os números reais, falhas classificadas, e o que foi corrigido depois com antes e depois.

**Riscos e como trato.**
- *Limite de uso do plano.* O `claude` informa a utilização das janelas de 5 horas e de 7 dias a cada resposta. O runner grava isso, para antes de 90% da janela de 5 horas e retoma depois (`--rodada` com o mesmo nome pula o que já rodou). Amostra incompleta não vira conclusão.
- *Gabarito errado.* Quando o agente "erra", primeiro confiro se o gabarito é que está errado. Correções entram só depois do baseline, com antes e depois.
- *Gabarito de texto frouxo ou rígido demais.* Comparação por itens normalizados (sem acento, sem caixa); números com tolerância pela precisão escrita.
- *Conjunto fácil demais.* Entram nomes sem CNPJ, nomes ambíguos, períodos em fim de semana e feriado, período inválido, fora de escopo.
- *Variância do modelo.* Por isso a consistência com repetição, e o intervalo de confiança em tudo.
- *Heurística de número inventado.* Mede-se à mão o que ela marca e relata-se a taxa de falso positivo.
