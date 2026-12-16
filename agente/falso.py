"""Cliente de modelo com respostas roteirizadas: testa o laço sem rede e sem custo."""
from agente.modelo import RespostaModelo, Uso


def texto(t: str) -> dict:
    return {"type": "text", "text": t}


def chamada(nome: str, args: dict, id: str = "tu_1") -> dict:
    return {"type": "tool_use", "id": id, "name": nome, "input": args}


def passo(*blocos: dict, parada: str | None = None, entrada: int = 1000, saida: int = 100) -> RespostaModelo:
    """Uma resposta do modelo. A parada padrão é `tool_use` se houver chamada, senão `end_turn`."""
    if parada is None:
        parada = "tool_use" if any(b["type"] == "tool_use" for b in blocos) else "end_turn"
    return RespostaModelo(list(blocos), parada, Uso(entrada=entrada, saida=saida))


class ClienteFalso:
    def __init__(self, roteiro: list[RespostaModelo | Exception]):
        self.roteiro = list(roteiro)
        self.chamadas: list[dict] = []   # o que o agente enviou, para os testes inspecionarem

    async def responder(self, sistema, mensagens, ferramentas, max_tokens) -> RespostaModelo:
        self.chamadas.append({"sistema": sistema, "mensagens": [dict(m) for m in mensagens],
                              "ferramentas": ferramentas, "max_tokens": max_tokens})
        if not self.roteiro:
            raise AssertionError("o roteiro do cliente falso acabou")
        item = self.roteiro.pop(0)
        if isinstance(item, Exception):
            raise item
        return item
