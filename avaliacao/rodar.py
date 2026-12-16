"""Roda o conjunto de perguntas e mede acerto, citação e números inventados. Esqueleto do marco 4."""
import json
import sys
from pathlib import Path


def carregar(caminho: str) -> list[dict]:
    linhas = Path(caminho).read_text(encoding="utf-8").splitlines()
    return [json.loads(l) for l in linhas if l.strip()]


def main(caminho: str = "avaliacao/perguntas.jsonl") -> None:
    perguntas = carregar(caminho)
    com_gabarito = [p for p in perguntas if p.get("gabarito") is not None]
    print(f"{len(perguntas)} perguntas, {len(com_gabarito)} com gabarito. Agente ainda não implementado.")


if __name__ == "__main__":
    main(*sys.argv[1:])
