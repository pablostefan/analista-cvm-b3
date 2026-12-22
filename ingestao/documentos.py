"""Texto dos fatos relevantes (marco 5): baixa o PDF do `Link_Download` do IPE e extrai o texto com `pdftotext`.

Uso: python -m ingestao.documentos   (lê dados/analista.db, grava dados/brutos/ipe_docs/<protocolo>.txt)
O que já foi extraído não é baixado de novo. Falhas ficam em `falhas.json` na mesma pasta, sem parar a carga.
"""
import json
import re
import sqlite3
import subprocess
import time
import urllib.request
from pathlib import Path

from ingestao.comum import _AGENTE

PASTA = Path("dados/brutos/ipe_docs")
PAUSA_S = 0.5


class SemTexto(Exception):
    """O arquivo baixado não é um PDF com texto extraível."""


def nome_seguro(protocolo: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]", "_", protocolo)


def extrair_texto(pdf: bytes) -> str:
    if not pdf.startswith(b"%PDF"):
        raise SemTexto("o arquivo não é um PDF")
    r = subprocess.run(["pdftotext", "-layout", "-", "-"], input=pdf, capture_output=True, timeout=120)
    texto = r.stdout.decode("utf-8", "replace").strip()
    if r.returncode != 0 or len(texto) < 50:
        raise SemTexto(f"sem texto extraível (pdftotext saiu com {r.returncode}, {len(texto)} caracteres)")
    return texto


def _baixar(link: str) -> bytes:
    req = urllib.request.Request(link, headers={"User-Agent": _AGENTE})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def carregar(con: sqlite3.Connection, pasta: Path = PASTA, baixar=_baixar, pausa: float = PAUSA_S) -> dict:
    """Baixa e extrai todo fato relevante da base que ainda não tem texto. Devolve contagens."""
    pasta.mkdir(parents=True, exist_ok=True)
    falhas_arq = pasta / "falhas.json"
    falhas = json.loads(falhas_arq.read_text()) if falhas_arq.exists() else {}
    novos = 0
    for protocolo, link in con.execute("SELECT protocolo, link FROM documento WHERE categoria='Fato Relevante' ORDER BY data_entrega"):
        destino = pasta / f"{nome_seguro(protocolo)}.txt"
        if destino.exists():
            continue
        try:
            destino.write_text(extrair_texto(baixar(link)), encoding="utf-8")
            falhas.pop(protocolo, None)
            novos += 1
        except (SemTexto, OSError) as e:
            falhas[protocolo] = str(e)
        time.sleep(pausa)
    falhas_arq.write_text(json.dumps(falhas, ensure_ascii=False, indent=1), encoding="utf-8")
    total = con.execute("SELECT COUNT(*) FROM documento WHERE categoria='Fato Relevante'").fetchone()[0]
    return {"total": total, "novos": novos, "com_texto": len(list(pasta.glob("*.txt"))), "falhas": len(falhas)}


if __name__ == "__main__":
    con = sqlite3.connect("file:dados/analista.db?mode=ro", uri=True)
    print(carregar(con))
