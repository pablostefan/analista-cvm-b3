# Fontes públicas

Todas conferidas em **2026-12-15**, baixando os arquivos de verdade (não só olhando a listagem). Nada aqui vem de base privada. Os arquivos baixados ficam em `dados/brutos/` e **nunca** entram no repositório.

Convenções: CSV da CVM é `;` como separador, codificação **latin-1 (ISO-8859-1)**, fim de linha CRLF, ponto como separador decimal, datas em ISO (`AAAA-MM-DD`).

## Resumo

| Dado | Endereço | Formato | Tamanho (2026-12-15) |
|---|---|---|---|
| Cadastro de fundos (atual) | `https://dados.cvm.gov.br/dados/FI/CAD/DADOS/registro_fundo_classe.zip` | zip com 3 CSV | 6,9 MB |
| Cadastro de fundos (legado) | `.../FI/CAD/DADOS/cad_fi.csv` | CSV | 17,9 MB, 46.799 linhas |
| Informe diário de fundos | `.../FI/DOC/INF_DIARIO/DADOS/inf_diario_fi_AAAAMM.zip` | zip com 1 CSV | 10,6 MB (2026-11), 486.725 linhas |
| Dicionário do informe | `.../FI/DOC/INF_DIARIO/META/meta_inf_diario_fi.txt` | texto latin-1 | 1,9 KB |
| Cadastro de companhias | `.../CIA_ABERTA/CAD/DADOS/cad_cia_aberta.csv` | CSV | 1,5 MB, 2.682 linhas |
| DFP (demonstrações anuais) | `.../CIA_ABERTA/DOC/DFP/DADOS/dfp_cia_aberta_AAAA.zip` | zip com 19 CSV | 12,9 MB (2025) |
| ITR (trimestrais) | `.../CIA_ABERTA/DOC/ITR/DADOS/itr_cia_aberta_AAAA.zip` | mesmo padrão da DFP (listagem conferida, arquivo não baixado) | não usado ainda |
| IPE (fatos relevantes e outros) | `.../CIA_ABERTA/DOC/IPE/DADOS/ipe_cia_aberta_AAAA.zip` | zip com 1 CSV | 49.276 linhas em 2025 |
| CDI diário | `https://api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados?formato=json&dataInicial=DD/MM/AAAA&dataFinal=DD/MM/AAAA` | JSON | 237 registros em 2026 |
| Cotações B3 (anual) | `https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_AAAA.ZIP` | zip com TXT largura fixa | 89 MB (2025) |
| Cotações B3 (diário) | `.../SerHist/COTAHIST_DDMMAAAA.ZIP` | idem | 0,4 MB |
| Layout do COTAHIST | PDF `SeriesHistoricas_Layout.pdf` na página de cotações históricas da B3 | PDF | — |

`...` abrevia `https://dados.cvm.gov.br/dados`.

## CVM: fundos

**Mudança importante.** Desde a RCVM 175 o cadastro é por **fundo e classe**. O arquivo antigo `cad_fi.csv` continua publicado, mas o informe diário já vem com a coluna `CNPJ_FUNDO_CLASSE`, e o cadastro que casa com ele é `registro_fundo_classe.zip`.

`registro_fundo_classe.zip` contém:
- `registro_classe.csv` (37.200 classes): `ID_Registro_Fundo`, `CNPJ_Classe` (**só dígitos**, sem pontuação), `Tipo_Classe`, `Denominacao_Social`, `Situacao`, `Classificacao` (Renda Fixa, Multimercado, Ações, Cambial...), `Classificacao_Anbima`, `Exclusivo`, `Patrimonio_Liquido`, `Data_Patrimonio_Liquido`, entre outras.
- `registro_fundo.csv`: `ID_Registro_Fundo`, `CNPJ_Fundo`, `Gestor`, `Administrador`, `Situacao`...
- `registro_subclasse.csv`: subclasses (cada uma com cota própria).

Distribuição observada em `registro_classe.csv`: situação "Em Funcionamento Normal" 33.979, "Fase Pré-Operacional" 2.338, "Em Liquidação" 842, "Cancelado" 41. Tipo "FIF" 26.787, FIDC 5.535, FIP 2.571, FII 1.588.

**Informe diário** (`inf_diario_fi_AAAAMM.zip`, CSV com o mesmo nome): `TP_FUNDO_CLASSE;CNPJ_FUNDO_CLASSE;ID_SUBCLASSE;DT_COMPTC;VL_TOTAL;VL_QUOTA;VL_PATRIM_LIQ;CAPTC_DIA;RESG_DIA;NR_COTST`. O CNPJ aqui vem **com pontuação** (`00.017.024/0001-53`). Quando há subclasse, há linha própria com `ID_SUBCLASSE` preenchido. Arquivos mensais disponíveis de 2021-01 a 2026-12 (o mês corrente é parcial: o último dia no arquivo de 2026-12 era 2026-12-11). Antes de 2021 só existem zips anuais em `.../INF_DIARIO/DADOS/HIST/` (não usados).

## CVM: companhias abertas

**Cadastro** (`cad_cia_aberta.csv`, 46 colunas): `CNPJ_CIA`, `DENOM_SOCIAL`, `CD_CVM`, `SETOR_ATIV`, `SIT`, `TP_ENDER`... O arquivo repete a companhia (2.682 linhas para 2.571 `CD_CVM` distintos): uma linha por endereço/responsável.

**DFP** (`dfp_cia_aberta_AAAA.zip`): 19 CSV, por demonstração e por visão consolidada (`_con_`) ou individual (`_ind_`): `BPA`, `BPP`, `DRE`, `DRA`, `DFC_MD`, `DFC_MI`, `DMPL`, `DVA`, mais `composicao_capital` e `parecer`. Colunas dos CSV de demonstração: `CNPJ_CIA;DT_REFER;VERSAO;DENOM_CIA;CD_CVM;GRUPO_DFP;MOEDA;ESCALA_MOEDA;ORDEM_EXERC;DT_INI_EXERC;DT_FIM_EXERC;CD_CONTA;DS_CONTA;VL_CONTA;ST_CONTA_FIXA`.
- `ESCALA_MOEDA` é `MIL` ou `UNIDADE`: o valor precisa ser multiplicado.
- `ORDEM_EXERC` é `ÚLTIMO` ou `PENÚLTIMO`, então um arquivo de 2025 traz também 2024.
- `CD_CVM` vem com zeros à esquerda (`009512`).
- `VERSAO` cresce a cada reapresentação; vale a maior.

**IPE** (`ipe_cia_aberta_AAAA.zip`, um CSV): `CNPJ_Companhia;Nome_Companhia;Codigo_CVM;Data_Referencia;Categoria;Tipo;Especie;Assunto;Data_Entrega;Tipo_Apresentacao;Protocolo_Entrega;Versao;Link_Download`. Em 2025 foram 49.276 linhas; categorias mais comuns: Valores Mobiliários negociados (9.281), Assembleia (8.157), Reunião da Administração (7.819), Comunicado ao Mercado (6.367), Dados Econômico-Financeiros (6.042), **Fato Relevante (2.773)**.
O IPE traz **só metadados**. `Link_Download` aponta para `rad.cvm.gov.br`; o link de um fato relevante recente respondeu 200 com um **PDF de texto extraível** (nome do arquivo no cabeçalho, `Content-Type` genérico `text/html`). Texto para busca entra no marco 5.

## Banco Central: CDI

SGS série 12, valor em **% ao dia** (`0.055131` = 0,055131% = fração `0.00055131`). Resposta: `[{"data":"DD/MM/AAAA","valor":"0.055131"}]`. Data só em dias úteis. Último ponto disponível em 2026-12-15: 2026-12-14.
**Limite:** uma janela de 16 anos devolveu **HTTP 406** com a mensagem de que a consulta deve ser de até 10 anos; por isso `baixar_cdi.py` divide em blocos de 9 anos.

## B3: COTAHIST

Arquivo de texto, latin-1, **245 caracteres por linha**, CRLF. Registro `00` (cabeçalho), `01` (cotação), `99` (rodapé). Campos usados (posição inicial-final, 1-based): data do pregão 3-10, `CODBDI` 11-12, `CODNEG` 13-24, `TPMERC` 25-27 (`010` = mercado à vista), `NOMRES` 28-39, `ESPECI` 40-49, abertura 57-69, máxima 70-82, mínima 83-95, último preço 109-121, negócios 148-152, quantidade 153-170, volume 171-188, `CODISI` 231-242. Preços e volume são inteiros com **2 casas decimais implícitas**. Conferido contra o PDF oficial de layout e contra uma linha real de PETR4.
A B3 não publica a ligação entre ticker e CNPJ nesse arquivo, e a CVM não publica a ligação entre CNPJ e ticker; a amostra de companhias usa uma tabela escrita à mão em `ingestao/carregar_companhias.py`, com o `CD_CVM` conferido no cadastro.

## Licença e uso

Dados abertos da CVM e série pública do Banco Central. A B3 disponibiliza o COTAHIST para consulta pública; **não foi lida nem avaliada a licença de redistribuição**. Por isso o repositório não contém nenhum arquivo baixado, só código e amostras sintéticas.
