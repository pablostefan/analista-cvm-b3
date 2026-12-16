"""Cliente de agente com respostas roteirizadas, e montadores de `stream-json` no formato do claude."""
import json

from agente.tipos import Medidas, RespostaAgente


class ClienteFalso:
    def __init__(self, roteiro: list[RespostaAgente | Exception]):
        self.roteiro, self.perguntas = list(roteiro), []

    async def perguntar(self, pergunta: str, max_turnos: int) -> RespostaAgente:
        self.perguntas.append((pergunta, max_turnos))
        item = self.roteiro.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def entregue(status: str, resposta: str, fontes: list[dict], chamadas: list[dict] | None = None, tokens: int = 1000) -> RespostaAgente:
    return RespostaAgente(fim="entregue", status=status, resposta=resposta, fontes=fontes, chamadas=chamadas or [],
                          medidas=Medidas(turnos=2, tokens_entrada=tokens, tokens_saida=100, duracao_ms=1500),
                          modelo="modelo-falso", versao_claude="0.0-teste")


def chamada_ok(nome: str, args: dict, dados: dict) -> dict:
    return {"nome": nome, "args": args, "erro": False, "saida": json.dumps(dados, ensure_ascii=False)}


# ---- stream-json no formato observado em claude 2.1.310 (campos que o parser usa) ----

def _l(**ev) -> str:
    return json.dumps(ev, ensure_ascii=False)


def stream(*, turnos: list[tuple[list[dict], dict]], resultado: dict, modelo: str = "claude-teste") -> list[str]:
    """`turnos`: (blocos do assistente, blocos tool_result do usuário) por turno; `resultado`: campos do `result`."""
    linhas = [_l(type="system", subtype="init", model=modelo, claude_code_version="2.1.310", tools=["StructuredOutput"])]
    for blocos, retornos in turnos:
        linhas.append(_l(type="assistant", message={"model": modelo, "content": blocos,
                                                    "usage": {"input_tokens": 1000, "output_tokens": 50,
                                                              "cache_read_input_tokens": 200, "cache_creation_input_tokens": 0}}))
        if retornos:
            linhas.append(_l(type="user", message={"content": retornos}))
    linhas.append(_l(type="result", **{"is_error": False, "subtype": "success", "num_turns": len(turnos), "duration_ms": 4321,
                                       "total_cost_usd": 0.0123, "usage": {"input_tokens": 2000, "output_tokens": 100,
                                       "cache_read_input_tokens": 400, "cache_creation_input_tokens": 0}, **resultado}))
    return linhas


def uso(id: str, nome: str, args: dict) -> dict:
    return {"type": "tool_use", "id": id, "name": f"mcp__analista__{nome}", "input": args}


def retorno(id: str, texto: str, erro: bool = False) -> dict:
    return {"type": "tool_result", "tool_use_id": id, "is_error": erro, "content": [{"type": "text", "text": texto}]}
