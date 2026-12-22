"""Testes da ingestão com amostras sintéticas pequenas (nada de dado baixado entra aqui)."""
import io
import zipfile
from datetime import date
from pathlib import Path

import pytest

from ingestao import carregar_fundos as cf
from ingestao.baixar_cdi import blocos, parse_sgs
from ingestao.comum import formatar_cnpj, ler_csv
from ingestao.cotahist import carregar_cotacoes, ler_cotahist, parse_linha
from ingestao import carregar_companhias as cc
from ingestao import baixar_cdi

FIX = Path(__file__).parent / "fixtures"


def zip_de(destino: Path, membros: dict[str, Path]) -> Path:
    with zipfile.ZipFile(destino, "w") as z:
        for nome, origem in membros.items():
            z.write(origem, nome)
    return destino


def linha_cotahist(data="20261215", codneg="PETR4", tpmerc="010", fech=3904) -> str:
    """Monta uma linha de 245 caracteres no layout oficial (preços com 2 decimais implícitos)."""
    p = lambda v: f"{v:013d}"
    campos = ("01" + data + "02" + codneg.ljust(12) + tpmerc + "PETROBRAS".ljust(12) + "PN".ljust(10)
              + "   " + "R$  " + p(3937) + p(3960) + p(3886) + p(3914) + p(fech) + p(3904) + p(3905)
              + "00063" + f"{249336:018d}" + f"{97500000:018d}" + p(0) + "0" + "99991231"
              + "0000001" + p(0) + "BRPETRACNPR6" + "123")
    assert len(campos) == 245
    return campos


def test_formatar_cnpj():
    assert formatar_cnpj("00332266000131") == "00.332.266/0001-31"
    assert formatar_cnpj("00.332.266/0001-31") == "00.332.266/0001-31"
    assert formatar_cnpj("332266000131") == "00.332.266/0001-31"


def test_parse_sgs_converte_percentual_em_fracao():
    saida = parse_sgs([{"data": "02/12/2025", "valor": "0.055131"}])
    assert saida[0][0] == "2025-12-02"
    assert saida[0][1] == pytest.approx(0.00055131)


def test_blocos_respeitam_limite_de_dez_anos():
    partes = blocos(date(2005, 3, 10), date(2026, 12, 15))
    assert partes[0][0] == date(2005, 3, 10) and partes[-1][1] == date(2026, 12, 15)
    assert all((b - a).days < 365 * 10 for a, b in partes)
    # sem buracos nem sobreposição entre blocos
    assert all((p2[0] - p1[1]).days == 1 for p1, p2 in zip(partes, partes[1:]))


def test_parse_linha_cotahist():
    r = parse_linha(linha_cotahist())
    assert r["codneg"] == "PETR4" and r["data"] == "2026-12-15" and r["tpmerc"] == "010"
    assert r["abertura"] == 39.37 and r["fechamento"] == 39.04
    assert r["negocios"] == 63 and r["quantidade"] == 249336 and r["volume"] == 975000.0


def test_parse_linha_ignora_cabecalho_e_rodape():
    assert parse_linha("00COTAHIST.2026BOVESPA 20261215" + " " * 214) is None
    assert parse_linha("99COTAHIST.2026BOVESPA 20261215") is None


def test_carregar_cotacoes_filtra_ticker_e_mercado(tmp_path, monkeypatch, con):
    conteudo = "\r\n".join([
        "00COTAHIST.2026BOVESPA 20261215" + " " * 214,
        linha_cotahist(codneg="PETR4"),
        linha_cotahist(codneg="PETR4", tpmerc="020"),   # mercado fracionário: fora
        linha_cotahist(codneg="VALE3"),                 # ticker fora da amostra
        "99COTAHIST.2026BOVESPA 20261215",
    ])
    z = tmp_path / "COTAHIST_A2026.ZIP"
    with zipfile.ZipFile(z, "w") as arq:
        arq.writestr("COTAHIST_A2026.TXT", conteudo)
    monkeypatch.setattr("ingestao.cotahist.baixar", lambda url: z)
    stats = carregar_cotacoes(con, ["PETR4"], [2026])
    assert stats["cotacoes_linhas"] == 1 and stats["cotahist_linhas_lidas"] == 3
    assert con.execute("SELECT codneg, fechamento FROM cotacao").fetchall() == [("PETR4", 39.04)]
    assert len(list(ler_cotahist(z))) == 3


def test_ler_csv_latin1_dentro_do_zip(tmp_path):
    z = tmp_path / "a.zip"
    with zipfile.ZipFile(z, "w") as arq:
        arq.writestr("x.csv", "NOME;V\nAÇÃO;1\n".encode("latin-1"))
    assert list(ler_csv(z, "x.csv")) == [{"NOME": "AÇÃO", "V": "1"}]


@pytest.fixture
def registro_zip(tmp_path):
    return zip_de(tmp_path / "registro.zip", {
        "registro_classe.csv": FIX / "registro_classe.csv",
        "registro_fundo.csv": FIX / "registro_fundo.csv"})


def test_candidatos_filtra_e_ordena_por_pl(registro_zip):
    cands = cf.candidatos(registro_zip)
    # sai: exclusivo, FII, em liquidação. Fica: RF grande, MM, RF pequeno (por PL decrescente).
    assert [c["nome"] for c in cands] == ["FUNDO RF GRANDE", "FUNDO MM", "FUNDO RF PEQUENO"]
    assert cands[0]["cnpj"] == "11.111.111/0001-11" and cands[0]["gestor"] == "GESTORA ALFA"


def test_cnpjs_com_cota_ignora_subclasse(tmp_path):
    z = zip_de(tmp_path / "inf_diario_fi_202601.zip", {"inf_diario_fi_202601.csv": FIX / "informe_diario.csv"})
    assert cf.cnpjs_com_cota(z) == {"11.111.111/0001-11", "33.333.333/0001-33"}


def test_escolher_amostra_respeita_limite_por_classe(registro_zip):
    cands = cf.candidatos(registro_zip)
    elegiveis = {c["cnpj"] for c in cands}
    amostra = cf.escolher_amostra(cands, elegiveis, por_classe=1)
    assert [a["nome"] for a in amostra] == ["FUNDO RF GRANDE", "FUNDO MM"]


def test_carregar_fundos_ponta_a_ponta(tmp_path, registro_zip, monkeypatch, con):
    inf = zip_de(tmp_path / "inf_diario_fi_202601.zip", {"inf_diario_fi_202601.csv": FIX / "informe_diario.csv"})
    monkeypatch.setattr(cf, "baixar", lambda url: registro_zip)
    monkeypatch.setattr(cf, "baixar_informes", lambda n: [inf])
    monkeypatch.setattr(cf, "ARQUIVO_AMOSTRA", tmp_path / "sem_amostra_fixa.txt")   # a amostra versionada é do banco real
    stats = cf.carregar_fundos(con, por_classe=5, n_meses=1)
    assert stats["fundos_carregados"] == 2          # RF pequeno só tem cota de subclasse: inelegível
    assert stats["cotas_linhas"] == 3
    cotas = con.execute("SELECT data, valor_cota FROM cota WHERE cnpj='11.111.111/0001-11' ORDER BY data").fetchall()
    assert cotas == [("2026-01-02", 10.0), ("2026-01-05", 10.1)]


def test_carregar_cdi_grava_fracao_diaria(con, monkeypatch):
    monkeypatch.setattr(baixar_cdi, "buscar_cdi", lambda ini, fim: [("2026-01-02", 0.00055), ("2026-01-05", 0.00056)])
    stats = baixar_cdi.carregar_cdi(con, date(2026, 1, 1), date(2026, 1, 31))
    assert stats["cdi_linhas"] == 2 and stats["cdi_ultima"] == "2026-01-05"
    assert con.execute("SELECT taxa_diaria FROM cdi WHERE data='2026-01-02'").fetchone() == (0.00055,)


def _zip_texto(destino: Path, membros: dict[str, str]) -> Path:
    with zipfile.ZipFile(destino, "w") as z:
        for nome, texto in membros.items():
            z.writestr(nome, texto.encode("latin-1"))
    return destino


CAB_DFP = "CNPJ_CIA;DT_REFER;VERSAO;DENOM_CIA;CD_CVM;GRUPO_DFP;MOEDA;ESCALA_MOEDA;ORDEM_EXERC;DT_INI_EXERC;DT_FIM_EXERC;CD_CONTA;DS_CONTA;VL_CONTA;ST_CONTA_FIXA\n"


def test_carregar_dfp_aplica_escala_e_fica_com_a_versao_mais_recente(con, tmp_path, monkeypatch):
    linhas = (CAB_DFP
              + "33.000.167/0001-01;2025-12-31;1;PETROBRAS;009512;DF;REAL;MIL;ÚLTIMO;2025-01-01;2025-12-31;3.01;Receita;100;S\n"
              + "33.000.167/0001-01;2025-12-31;2;PETROBRAS;009512;DF;REAL;MIL;ÚLTIMO;2025-01-01;2025-12-31;3.01;Receita;120;S\n"
              + "99.999.999/0001-99;2025-12-31;1;FORA DA AMOSTRA;000001;DF;REAL;MIL;ÚLTIMO;2025-01-01;2025-12-31;3.01;Receita;5;S\n")
    z = _zip_texto(tmp_path / "dfp.zip", {f"dfp_cia_aberta_{d}_con_2025.csv": linhas if d == "DRE" else CAB_DFP
                                          for d in cc.DEMONSTRACOES})
    monkeypatch.setattr(cc, "baixar", lambda url: z)
    assert cc.carregar_dfp(con, 2025) == 1
    assert con.execute("SELECT valor, demonstracao FROM demonstracao").fetchall() == [(120_000.0, "DRE")]


def test_carregar_cadastro_deduplica_companhia(con, tmp_path, monkeypatch):
    csv_cad = tmp_path / "cad.csv"
    csv_cad.write_bytes(("CNPJ_CIA;DENOM_SOCIAL;SETOR_ATIV;SIT;CD_CVM\n"
                         "33000167000101;PETROBRAS;Petróleo e Gás;ATIVO;9512\n"
                         "33.000.167/0001-01;PETROBRAS;Petróleo e Gás;ATIVO;9512\n").encode("latin-1"))
    monkeypatch.setattr(cc, "baixar", lambda url: csv_cad)
    assert cc.carregar_cadastro(con) == 1
    assert con.execute("SELECT cnpj FROM companhia").fetchall() == [("33.000.167/0001-01",)]
    assert con.execute("SELECT COUNT(*) FROM ticker").fetchone() == (len(cc.AMOSTRA),)


def test_carregar_ipe_filtra_amostra_e_junta_protocolo_repetido(con, tmp_path, monkeypatch):
    cab = "Codigo_CVM;Categoria;Tipo;Assunto;Data_Referencia;Data_Entrega;Protocolo_Entrega;Link_Download\n"
    linhas = (cab + "9512;Fato Relevante;;Dividendos;2026-12-10;2026-12-10;P1;http://x/1\n"
              + "9512;Fato Relevante;;Dividendos;2026-12-10;2026-12-11;P1;http://x/1\n"
              + "1;Fato Relevante;;Outra empresa;2026-12-10;2026-12-10;P2;http://x/2\n")
    z = _zip_texto(tmp_path / "ipe.zip", {"ipe_cia_aberta_2026.csv": linhas})
    monkeypatch.setattr(cc, "baixar", lambda url: z)
    assert cc.carregar_ipe(con, 2026) == 1


def test_excluidos_usa_lista_local_e_sem_lista_nao_exclui(tmp_path):
    cands = [{"cnpj": "1", "partes": "FUNDO A | Gestora Beta"}, {"cnpj": "2", "partes": "FUNDO B | Outra Gestora"}]
    assert cf.excluidos(cands, tmp_path / "nao_existe.txt") == set()
    lista = tmp_path / "v.txt"
    lista.write_text("\\bbeta\\b\n\n")
    assert cf.excluidos(cands, lista) == {"1"}


def test_amostra_com_exclusoes_pega_os_proximos_elegiveis_e_fixa_reproduz(tmp_path):
    cands = [{"cnpj": str(i), "classe": "Renda Fixa", "partes": ""} for i in range(1, 5)] + [{"cnpj": "9", "classe": "Multimercado", "partes": ""}]
    elegiveis = {"1", "2", "3", "4", "9"}
    assert [c["cnpj"] for c in cf.escolher_amostra(cands, elegiveis, 2, excluir={"1"})] == ["2", "3", "9"]
    fixa = tmp_path / "a.txt"
    fixa.write_text("2\n3\n9\n")
    assert [c["cnpj"] for c in cf.amostra_fixa(cands, fixa)] == ["2", "3", "9"]
