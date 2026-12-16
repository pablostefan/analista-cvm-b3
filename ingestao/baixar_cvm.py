"""Endereços e download dos arquivos abertos da CVM (https://dados.cvm.gov.br).

Os formatos conferidos em 2026-12-15 estão em docs/fontes.md.
Uso: python -m ingestao.baixar_cvm   (baixa o que o marco 1 precisa e mostra tamanhos)
"""
import re
import urllib.request
from pathlib import Path

from ingestao.comum import _AGENTE, baixar

BASE = "https://dados.cvm.gov.br/dados"
URL_REGISTRO_FUNDOS = f"{BASE}/FI/CAD/DADOS/registro_fundo_classe.zip"
URL_CAD_COMPANHIAS = f"{BASE}/CIA_ABERTA/CAD/DADOS/cad_cia_aberta.csv"
_DIR_INFORME = f"{BASE}/FI/DOC/INF_DIARIO/DADOS/"


def url_informe(aaaamm: str) -> str:
    return f"{_DIR_INFORME}inf_diario_fi_{aaaamm}.zip"


def url_dfp(ano: int) -> str:
    return f"{BASE}/CIA_ABERTA/DOC/DFP/DADOS/dfp_cia_aberta_{ano}.zip"


def url_ipe(ano: int) -> str:
    return f"{BASE}/CIA_ABERTA/DOC/IPE/DADOS/ipe_cia_aberta_{ano}.zip"


def meses_informe_disponiveis() -> list[str]:
    """Lê a listagem do servidor e devolve os meses (AAAAMM) com informe mensal, em ordem."""
    req = urllib.request.Request(_DIR_INFORME, headers={"User-Agent": _AGENTE})
    html = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
    return sorted(set(re.findall(r"inf_diario_fi_(\d{6})\.zip", html)))


def baixar_informes(n_meses: int = 12) -> list[Path]:
    """Baixa os `n_meses` informes mensais mais recentes."""
    return [baixar(url_informe(m)) for m in meses_informe_disponiveis()[-n_meses:]]


if __name__ == "__main__":
    arquivos = [baixar(URL_REGISTRO_FUNDOS), baixar(URL_CAD_COMPANHIAS), *baixar_informes()]
    arquivos += [baixar(url_dfp(2025)), baixar(url_ipe(2025)), baixar(url_ipe(2026))]
    for a in arquivos:
        print(f"{a.stat().st_size / 1e6:8.1f} MB  {a.name}")
