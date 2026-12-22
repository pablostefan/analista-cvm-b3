"""Tipos e interface do agente. O ponto de troca é `ClienteAgente`.

Hoje há duas implementações: `ClaudeCodeHeadless` (subprocesso `claude -p`, usa a assinatura do Claude Code,
sem chave de API: ADR 0011) e `ClienteFalso` (respostas roteirizadas, para testes sem custo).
Uma implementação futura via API da Anthropic entra aqui, devolvendo a mesma `RespostaAgente`; o laço, a
validação, o orçamento e o trace não mudam. Ela não existe de propósito (ADR 0011).
"""
from dataclasses import dataclass, field
from typing import Protocol

STATUS = ("ok", "sem_dado", "recusa", "precisa_esclarecer")
SERVIDOR = "analista"
FERRAMENTAS = ("buscar_fundo", "rentabilidade_periodo", "comparar_com_cdi", "dados_companhia", "buscar_documento")
FERRAMENTA_TEXTO = "buscar_no_texto"   # marco 5: só existe no braço com busca no texto

# Como a execução terminou (campo `fim`)
FIM_ENTREGUE = "entregue"
FIM_LIMITE_TURNOS = "limite_de_turnos"
FIM_SEM_SAIDA = "sem_saida_estruturada"
FIM_ERRO = "erro"
FIM_NAO_LOGADO = "nao_logado"
FIM_LIMITE_USO = "limite_de_uso"
FIM_TEMPO = "tempo_esgotado"
FIM_ORCAMENTO = "orcamento_da_rodada"
FIM_PARADA = ("nao_logado", "limite_de_uso")   # erros que encerram a rodada inteira: não insistir


@dataclass
class Medidas:
    turnos: int = 0
    tokens_entrada: int = 0
    tokens_saida: int = 0
    cache_leitura: int = 0
    cache_escrita: int = 0
    duracao_ms: float = 0.0
    custo_usd_informativo: float | None = None   # total_cost_usd do claude: estimativa de lista, NÃO é cobrança (assinatura)

    @property
    def tokens_total(self) -> int:
        return self.tokens_entrada + self.tokens_saida + self.cache_leitura + self.cache_escrita


@dataclass
class RespostaAgente:
    fim: str
    status: str | None = None
    resposta: str = ""
    fontes: list[dict] = field(default_factory=list)
    chamadas: list[dict] = field(default_factory=list)       # {nome, args, erro, saida}
    medidas: Medidas = field(default_factory=Medidas)
    modelo: str = ""
    versao_claude: str = ""
    detalhe: str = ""                                         # mensagem de erro, se houver
    turnos_trace: list[dict] = field(default_factory=list)   # um item por turno do modelo
    limite_uso: dict = field(default_factory=dict)           # último rate_limit_event: status e utilização das janelas


class ClienteAgente(Protocol):
    async def perguntar(self, pergunta: str, max_turnos: int) -> RespostaAgente: ...
