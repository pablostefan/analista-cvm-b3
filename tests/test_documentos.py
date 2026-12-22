"""Texto dos fatos relevantes: extração e carga sem rede."""
import shutil
import sqlite3

import pytest

from ingestao import documentos

pdftotext = pytest.mark.skipif(shutil.which("pdftotext") is None, reason="pdftotext não instalado")


def test_arquivo_que_nao_e_pdf_e_recusado():
    with pytest.raises(documentos.SemTexto, match="não é um PDF"):
        documentos.extrair_texto(b"<html>erro</html>")


@pdftotext
def test_pdf_sem_texto_e_recusado():
    with pytest.raises(documentos.SemTexto):
        documentos.extrair_texto(b"%PDF-1.4\n%%EOF")


def test_nome_do_arquivo_nao_escapa_da_pasta():
    assert documentos.nome_seguro("../../x/009512IPE1-2") == ".._.._x_009512IPE1-2"


def test_carga_pula_o_que_ja_tem_texto_e_registra_falhas(tmp_path, monkeypatch):
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE documento (protocolo TEXT, categoria TEXT, link TEXT, data_entrega TEXT)")
    con.executemany("INSERT INTO documento VALUES (?,?,?,?)", [("P1", "Fato Relevante", "http://x/1", "2026-01-01"),
                    ("P2", "Fato Relevante", "http://x/2", "2026-01-02"), ("P3", "Comunicado", "http://x/3", "2026-01-03")])
    (tmp_path / "P1.txt").write_text("já extraído")
    monkeypatch.setattr(documentos, "extrair_texto", lambda b: (_ for _ in ()).throw(documentos.SemTexto("vazio")))
    chamadas = []
    r = documentos.carregar(con, tmp_path, baixar=lambda l: chamadas.append(l) or b"x", pausa=0)
    assert chamadas == ["http://x/2"] and r == {"total": 2, "novos": 0, "com_texto": 1, "falhas": 1}
    monkeypatch.setattr(documentos, "extrair_texto", lambda b: "texto novo " * 10)
    r = documentos.carregar(con, tmp_path, baixar=lambda l: b"x", pausa=0)
    assert r["novos"] == 1 and r["falhas"] == 0 and (tmp_path / "P2.txt").exists()
