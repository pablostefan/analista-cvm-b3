"""Carrega cadastro de companhias abertas, DFP (demonstrações anuais) e lista de documentos (IPE).

O cadastro inteiro (~2,6 mil companhias) vai para o banco. DFP e IPE vão só para a amostra
de 10 companhias abaixo. O CD_CVM de cada uma foi conferido no cadastro da CVM; o ticker
vem da B3 e a CVM não publica essa ligação, por isso ela é escrita aqui à mão.

DFP: o arquivo traz reapresentações (VERSAO); fica a versão mais recente de cada conta.
IPE: só metadados e link do documento; o texto dos fatos relevantes entra no marco 5.
Uso: python -m ingestao.carregar_companhias
"""
import time
from datetime import date

from ingestao.baixar_cvm import URL_CAD_COMPANHIAS, url_dfp, url_ipe
from ingestao.comum import baixar, formatar_cnpj, ler_csv
from ingestao.db import abrir

# (ticker, CD_CVM, nome curto)
AMOSTRA = [
    ("PETR4", 9512, "Petrobras"), ("VALE3", 4170, "Vale"), ("ITUB4", 19348, "Itaú Unibanco"),
    ("BBAS3", 1023, "Banco do Brasil"), ("ABEV3", 23264, "Ambev"), ("WEGE3", 5410, "WEG"),
    ("RENT3", 19739, "Localiza"), ("SUZB3", 13986, "Suzano"), ("LREN3", 8133, "Lojas Renner"),
    ("RADL3", 5258, "Raia Drogasil"),
]
DEMONSTRACOES = ("DRE", "BPA", "BPP")  # consolidadas
ESCALA = {"UNIDADE": 1, "MIL": 1_000, "MILHAO": 1_000_000}


def carregar_cadastro(con) -> int:
    arquivo = baixar(URL_CAD_COMPANHIAS)
    # O arquivo repete a companhia (uma linha por responsável); a última linha vence.
    linhas = {
        int(r["CD_CVM"]): (int(r["CD_CVM"]), formatar_cnpj(r["CNPJ_CIA"]), r["DENOM_SOCIAL"],
                           r["SETOR_ATIV"] or None, r["SIT"], f"CVM, {arquivo.name}")
        for r in ler_csv(arquivo)
    }
    con.executemany("INSERT OR REPLACE INTO companhia VALUES (?,?,?,?,?,?)", linhas.values())
    con.executemany("INSERT OR REPLACE INTO ticker VALUES (?,?)", [(t, c) for t, c, _ in AMOSTRA])
    return len(linhas)


def carregar_dfp(con, ano: int) -> int:
    arquivo = baixar(url_dfp(ano))
    cds = {c for _, c, _ in AMOSTRA}
    melhores: dict[tuple, tuple[int, tuple]] = {}
    for dem in DEMONSTRACOES:
        for r in ler_csv(arquivo, f"dfp_cia_aberta_{dem}_con_{ano}.csv"):
            cd = int(r["CD_CVM"])
            if cd not in cds:
                continue
            chave = (cd, r["DT_REFER"], dem, r["ORDEM_EXERC"], r["CD_CONTA"])
            versao = int(r["VERSAO"])
            if chave not in melhores or versao > melhores[chave][0]:
                valor = float(r["VL_CONTA"]) * ESCALA[r["ESCALA_MOEDA"]] if r["VL_CONTA"] else None
                melhores[chave] = (versao, (*chave[:4], r["DT_FIM_EXERC"], chave[4],
                                            r["DS_CONTA"], valor, f"CVM, {arquivo.name}"))
    con.executemany("INSERT OR REPLACE INTO demonstracao VALUES (?,?,?,?,?,?,?,?,?)",
                    [linha for _, linha in melhores.values()])
    return len(melhores)


def carregar_ipe(con, ano: int) -> int:
    arquivo = baixar(url_ipe(ano))
    cds = {c for _, c, _ in AMOSTRA}
    # O mesmo protocolo pode aparecer em mais de uma linha (reentrega): a última vence.
    linhas = {
        r["Protocolo_Entrega"]: (r["Protocolo_Entrega"], int(r["Codigo_CVM"]), r["Categoria"], r["Tipo"],
                                 r["Assunto"], r["Data_Referencia"], r["Data_Entrega"], r["Link_Download"],
                                 f"CVM, {arquivo.name}")
        for r in ler_csv(arquivo, f"ipe_cia_aberta_{ano}.csv") if int(r["Codigo_CVM"]) in cds
    }
    con.executemany("INSERT OR REPLACE INTO documento VALUES (?,?,?,?,?,?,?,?,?)", linhas.values())
    return len(linhas)


def carregar_companhias(con, ano_dfp: int = 2025, anos_ipe: tuple[int, ...] = (2025, 2026)) -> dict:
    t0 = time.perf_counter()
    stats = {"companhias_cadastro": carregar_cadastro(con),
             "dfp_linhas": carregar_dfp(con, ano_dfp),
             "ipe_documentos": sum(carregar_ipe(con, a) for a in anos_ipe)}
    con.commit()
    stats["companhias_com_dfp"] = con.execute("SELECT COUNT(DISTINCT cd_cvm) FROM demonstracao").fetchone()[0]
    stats["companhias_segundos"] = round(time.perf_counter() - t0, 1)
    return stats


if __name__ == "__main__":
    print(carregar_companhias(abrir()))
