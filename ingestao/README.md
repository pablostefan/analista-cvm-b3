# ingestao/

Baixa os arquivos públicos (CVM, Banco Central, B3), normaliza e carrega no SQLite local (`dados/analista.db`, fora do Git). Mede cobertura e tempo de cada carga.

| Arquivo | Papel |
|---|---|
| `comum.py` | download com cache, leitura dos CSV da CVM, normalização de CNPJ |
| `baixar_cvm.py`, `baixar_cdi.py` | endereços e download dos arquivos abertos |
| `carregar_fundos.py`, `carregar_companhias.py`, `cotahist.py` | carga de fundos e cotas, companhias, DFP, IPE e cotações |
| `documentos.py` | texto dos fatos relevantes (PDF para texto com `pdftotext`), marco 5 |
| `executar.py` | orquestra a carga completa e grava `dados/medicao_marco1.json` |

```bash
.venv/bin/python -m ingestao.executar --limpo   # carga completa (baixa cerca de 270 MB)
.venv/bin/python -m ingestao.documentos         # texto dos fatos relevantes (precisa de pdftotext)
```

Formatos e armadilhas de cada fonte: [docs/fontes.md](../docs/fontes.md). Nada baixado é versionado.
