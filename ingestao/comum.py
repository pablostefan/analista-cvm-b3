"""Utilitários compartilhados da ingestão: download com cache, CSV da CVM e CNPJ."""
import csv
import io
import re
import time
import urllib.request
import zipfile
from pathlib import Path
from typing import Iterator

BRUTOS = Path("dados/brutos")
_AGENTE = "analista-cvm-b3 (projeto educacional de portfolio)"


def baixar(url: str, pasta: Path = BRUTOS, forcar: bool = False) -> Path:
    """Baixa `url` para `pasta` e devolve o caminho. Se já existe em cache, não baixa de novo.

    Escreve em arquivo .part e renomeia no fim, para nunca deixar um arquivo pela metade.
    Tenta 3 vezes com espera crescente.
    """
    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / url.rstrip("/").rsplit("/", 1)[-1].split("?")[0]
    if destino.exists() and not forcar:
        return destino
    parcial = destino.with_suffix(destino.suffix + ".part")
    for tentativa in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": _AGENTE})
            with urllib.request.urlopen(req, timeout=120) as r, open(parcial, "wb") as f:
                while bloco := r.read(1 << 20):
                    f.write(bloco)
            parcial.rename(destino)
            return destino
        except OSError:
            if tentativa == 2:
                raise
            time.sleep(2 * (tentativa + 1))
    raise AssertionError("inalcançável")


def ler_csv(origem: Path, membro: str | None = None, codificacao: str = "latin-1") -> Iterator[dict]:
    """Itera as linhas de um CSV da CVM (separador ';', latin-1), solto ou dentro de um .zip."""
    if membro is None:
        with open(origem, encoding=codificacao, newline="") as f:
            yield from csv.DictReader(f, delimiter=";")
        return
    with zipfile.ZipFile(origem) as z, z.open(membro) as bruto:
        yield from csv.DictReader(io.TextIOWrapper(bruto, encoding=codificacao, newline=""), delimiter=";")


def formatar_cnpj(valor: str) -> str:
    """Normaliza qualquer CNPJ para 00.000.000/0000-00 (o cadastro novo vem só com dígitos)."""
    d = re.sub(r"\D", "", valor).zfill(14)
    return f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}"
