"""Busca por palavra-chave no texto dos fatos relevantes (marco 5, ADR 0015).

Cada documento é normalizado (espaços juntos), fatiado em trechos de tamanho e sobreposição configuráveis e indexado em
SQLite FTS5 na memória, com ordenação por `bm25()`. A consulta vira um OU de palavras (sem palavras vazias e sem a sintaxe
do FTS5), para que o bm25 ordene por relevância em vez de exigir todas as palavras.
"""
import re
import sqlite3
import unicodedata

PALAVRAS_VAZIAS = frozenset("""a o as os um uma uns umas de do da dos das em no na nos nas por para com sem sob sobre ao aos à às e ou
que se qual quais quanto quantos quantas como foi foram é são ser sua seu suas seus este esta isso essa esse mais menos já não nao""".split())


def normalizar(texto: str) -> str:
    return " ".join(texto.split())


def fatiar(texto: str, tamanho: int, sobreposicao: int) -> list[tuple[int, int]]:
    """Intervalos [início, fim) de `texto`, sempre começando e terminando em palavra inteira."""
    if sobreposicao >= tamanho:
        raise ValueError("a sobreposição precisa ser menor que o tamanho")
    n = len(texto)
    if n <= tamanho:
        return [(0, n)]
    spans, ini = [], 0
    while ini < n:
        fim = min(ini + tamanho, n)
        if fim < n:
            corte = texto.rfind(" ", ini + 1, fim)
            fim = corte if corte > ini else fim
        spans.append((ini, fim))
        if fim >= n:
            break
        prox = max(fim - sobreposicao, ini + 1)
        if sobreposicao:
            espaco = texto.find(" ", prox, fim)
            prox = espaco + 1 if espaco != -1 else fim
        ini = prox
        while ini < n and texto[ini] == " ":
            ini += 1
    return spans


def _sem_acento(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def _termos(consulta: str) -> list[str]:
    palavras = re.findall(r"\w+", _sem_acento(consulta))
    return [p for p in dict.fromkeys(palavras) if p not in PALAVRAS_VAZIAS and len(p) > 1]


class Indice:
    def __init__(self, documentos: dict[str, str], tamanho: int, sobreposicao: int):
        self.textos = {p: normalizar(t) for p, t in documentos.items()}
        self.tamanho, self.sobreposicao = tamanho, sobreposicao
        self.con = sqlite3.connect(":memory:")
        self.con.execute("CREATE VIRTUAL TABLE trecho USING fts5(conteudo, protocolo UNINDEXED, inicio UNINDEXED, fim UNINDEXED, "
                         "tokenize='unicode61 remove_diacritics 2')")
        for p, t in self.textos.items():
            self.con.executemany("INSERT INTO trecho VALUES (?,?,?,?)", [(t[a:b], p, a, b) for a, b in fatiar(t, tamanho, sobreposicao)])
        self.n_trechos = self.con.execute("SELECT COUNT(*) FROM trecho").fetchone()[0]

    def buscar(self, consulta: str, k: int = 5, protocolos: set[str] | None = None) -> list[dict]:
        """`protocolos` restringe a busca a esses documentos (filtro por empresa ou data, vindo dos metadados)."""
        termos = _termos(consulta)
        if not termos or protocolos is not None and not protocolos:
            return []
        consulta_fts = " OR ".join(f'"{t}"' for t in termos)
        filtro, args = "", [consulta_fts]
        if protocolos is not None:
            filtro = f" AND protocolo IN ({','.join('?' * len(protocolos))})"
            args += sorted(protocolos)
        linhas = self.con.execute(f"SELECT conteudo, protocolo, inicio, fim, bm25(trecho) FROM trecho WHERE trecho MATCH ?{filtro} "
                                  "ORDER BY bm25(trecho), protocolo, inicio LIMIT ?", (*args, k)).fetchall()
        return [{"texto": c, "protocolo": p, "inicio": i, "fim": f, "bm25": s} for c, p, i, f, s in linhas]


def acerta(trecho: dict, ouro: dict) -> bool:
    """O trecho acerta se é do mesmo documento e cobre ao menos metade da passagem-gabarito."""
    if trecho["protocolo"] != ouro["protocolo"]:
        return False
    sobra = min(trecho["fim"], ouro["fim"]) - max(trecho["inicio"], ouro["inicio"])
    return sobra >= 0.5 * (ouro["fim"] - ouro["inicio"])
