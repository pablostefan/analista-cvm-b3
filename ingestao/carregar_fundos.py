"""Carrega uma amostra de fundos (Renda Fixa e Multimercado) e suas cotas dos últimos 12 meses.

Fluxo:
  1. Lê o cadastro novo da CVM (registro_classe.csv, vigente desde a RCVM 175) e monta a
     lista de candidatos: classes de FIF em funcionamento normal, não exclusivas, ordenadas
     por patrimônio líquido.
  2. Olha o primeiro e o último mês do informe diário e mantém só quem tem cota nos dois
     (histórico completo na janela). Linhas de subclasse são ignoradas: a chave do banco é
     (CNPJ, data), e uma subclasse tem cota própria.
  3. Escolhe `por_classe` fundos de cada classificação e carrega todas as cotas da janela.

Uso: python -m ingestao.carregar_fundos
"""
import re
import time
from pathlib import Path

from ingestao.baixar_cvm import URL_REGISTRO_FUNDOS, baixar_informes
from ingestao.comum import baixar, formatar_cnpj, ler_csv
from ingestao.db import abrir

CLASSIFICACOES = ("Renda Fixa", "Multimercado")
ARQUIVO_EXCLUSOES = Path("dados/exclusoes_locais.txt")   # lista local opcional, fora do Git
ARQUIVO_AMOSTRA = Path(__file__).resolve().parent / "amostra_fundos.txt"   # versionado: amostra final
FONTE_CADASTRO = "CVM, registro_fundo_classe.zip (registro_classe.csv e registro_fundo.csv)"


def candidatos(zip_registro: Path) -> list[dict]:
    """Classes de FIF ativas das classificações da amostra, com gestor, do maior PL para o menor.

    Cada candidato leva também `partes`: nome, gestor, administrador, custodiante e controlador, só para a lista local opcional de exclusão."""
    fundos = {r["ID_Registro_Fundo"]: r for r in ler_csv(zip_registro, "registro_fundo.csv")}
    gestores = {i: r["Gestor"] for i, r in fundos.items()}
    saida = []
    for r in ler_csv(zip_registro, "registro_classe.csv"):
        if (r["Tipo_Classe"] != "Classes de Cotas de Fundos FIF"
                or r["Situacao"] != "Em Funcionamento Normal"
                or r["Classificacao"] not in CLASSIFICACOES
                or r["Exclusivo"] == "S" or not r["Patrimonio_Liquido"]):
            continue
        saida.append({
            "cnpj": formatar_cnpj(r["CNPJ_Classe"]), "nome": r["Denominacao_Social"],
            "classe": r["Classificacao"], "situacao": r["Situacao"],
            "gestor": gestores.get(r["ID_Registro_Fundo"]) or None,
            "patrimonio_liquido": float(r["Patrimonio_Liquido"]),
            "data_patrimonio_liquido": r["Data_Patrimonio_Liquido"] or None,
            "partes": " | ".join([r["Denominacao_Social"], *(fundos.get(r["ID_Registro_Fundo"], {}).get(k) or "" for k in ("Gestor", "Administrador")),
                                  r.get("Custodiante") or "", r.get("Controlador") or ""]),
        })
    return sorted(saida, key=lambda f: f["patrimonio_liquido"], reverse=True)


def cnpjs_com_cota(zip_informe: Path) -> set[str]:
    """CNPJs que têm cota própria (sem subclasse) no mês do arquivo."""
    nome = zip_informe.stem + ".csv"
    return {r["CNPJ_FUNDO_CLASSE"] for r in ler_csv(zip_informe, nome) if not r["ID_SUBCLASSE"]}


def excluidos(cands: list[dict], arquivo: Path = ARQUIVO_EXCLUSOES) -> set[str]:
    """CNPJs de candidatos a excluir, por expressões de uma lista local opcional (fora do Git, uma por linha).

    Sem a lista, nada é excluído; a amostra final fica registrada em `amostra_fundos.txt` para reproduzir sem o filtro."""
    if not arquivo.exists():
        return set()
    padroes = [re.compile(l.strip(), re.I) for l in arquivo.read_text(encoding="utf-8").splitlines() if l.strip()]
    return {c["cnpj"] for c in cands if any(p.search(c["partes"]) for p in padroes)}


def amostra_fixa(cands: list[dict], arquivo: Path = ARQUIVO_AMOSTRA) -> list[dict]:
    """Amostra final versionada (um CNPJ por linha): reproduz a carga sem precisar de nenhum filtro."""
    fixa = set(arquivo.read_text().split())
    return [c for classe in CLASSIFICACOES for c in cands if c["classe"] == classe and c["cnpj"] in fixa]


def escolher_amostra(cands: list[dict], elegiveis: set[str], por_classe: int, excluir: set[str] | None = None) -> list[dict]:
    amostra = []
    for classe in CLASSIFICACOES:
        amostra += [c for c in cands if c["classe"] == classe and c["cnpj"] in elegiveis and c["cnpj"] not in (excluir or set())][:por_classe]
    return amostra


def carregar_fundos(con, por_classe: int = 25, n_meses: int = 12) -> dict:
    t0 = time.perf_counter()
    registro = baixar(URL_REGISTRO_FUNDOS)
    informes = baixar_informes(n_meses)
    t_download = time.perf_counter() - t0

    t1 = time.perf_counter()
    cands = candidatos(registro)
    elegiveis = cnpjs_com_cota(informes[0]) & cnpjs_com_cota(informes[-1])
    amostra = amostra_fixa(cands) if ARQUIVO_AMOSTRA.exists() else escolher_amostra(cands, elegiveis, por_classe, excluidos(cands))
    con.executemany(
        "INSERT OR REPLACE INTO fundo VALUES (:cnpj, :nome, :classe, :situacao, :gestor,"
        " :patrimonio_liquido, :data_patrimonio_liquido, :fonte)",
        [{**{k: v for k, v in f.items() if k != "partes"}, "fonte": FONTE_CADASTRO} for f in amostra],
    )

    cnpjs = {f["cnpj"] for f in amostra}
    n_cotas, lidas = 0, 0
    for zip_informe in informes:
        lote = []
        for r in ler_csv(zip_informe, zip_informe.stem + ".csv"):
            lidas += 1
            if r["CNPJ_FUNDO_CLASSE"] in cnpjs and not r["ID_SUBCLASSE"] and r["VL_QUOTA"]:
                lote.append((r["CNPJ_FUNDO_CLASSE"], r["DT_COMPTC"], float(r["VL_QUOTA"]),
                             float(r["VL_PATRIM_LIQ"]) if r["VL_PATRIM_LIQ"] else None,
                             f"CVM, {zip_informe.name}"))
        con.executemany("INSERT OR REPLACE INTO cota VALUES (?, ?, ?, ?, ?)", lote)
        n_cotas += len(lote)
    con.commit()

    datas = con.execute("SELECT MIN(data), MAX(data) FROM cota").fetchone()
    return {
        "fundos_candidatos": len(cands), "fundos_elegiveis": len(elegiveis & {c["cnpj"] for c in cands}),
        "fundos_carregados": len(amostra), "cotas_linhas": n_cotas, "informe_linhas_lidas": lidas,
        "janela": list(datas), "meses": [i.stem[-6:] for i in informes],
        "cotas_por_fundo_min_max": list(con.execute(
            "SELECT MIN(n), MAX(n) FROM (SELECT COUNT(*) n FROM cota GROUP BY cnpj)").fetchone()),
        "fundos_segundos_download": round(t_download, 1),
        "fundos_segundos_carga": round(time.perf_counter() - t1, 1),
    }


if __name__ == "__main__":
    print(carregar_fundos(abrir()))
