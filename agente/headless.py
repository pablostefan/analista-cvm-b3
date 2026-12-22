"""Adaptador do Claude Code em modo headless (`claude -p`), ligado ao servidor MCP do projeto.

Flags conferidas na versão 2.1.310 (`claude --help` e a documentação oficial, 2026-12-16): ver docs/diario.md.
- só as 5 ferramentas MCP do projeto: `--tools ""` desliga as nativas (arquivo, shell, rede) e
  `--allowedTools mcp__analista__*` libera as nossas; `--permission-mode dontAsk` nega o resto;
- `--strict-mcp-config` ignora qualquer outro servidor MCP; `--setting-sources project` em pasta vazia
  não carrega hooks, plugins nem CLAUDE.md do usuário;
- `--system-prompt` troca o prompt padrão pelo do projeto; `--json-schema` força a resposta estruturada;
- `--max-turns` limita os turnos; ANTHROPIC_API_KEY e similares saem do ambiente do filho, para nunca
  cair em cobrança por API (usa o login da assinatura).
"""
import asyncio
import json
import os
import sys
import tempfile
import time
from pathlib import Path

from agente import prompt
from agente.tipos import (FERRAMENTA_TEXTO, FERRAMENTAS, FIM_ENTREGUE, FIM_ERRO, FIM_LIMITE_TURNOS, FIM_LIMITE_USO, FIM_NAO_LOGADO,
                          FIM_SEM_SAIDA, FIM_TEMPO, SERVIDOR, Medidas, RespostaAgente)

RAIZ = Path(__file__).resolve().parent.parent
VARIAVEIS_DE_API = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL", "CLAUDE_CODE_USE_BEDROCK",
                    "CLAUDE_CODE_USE_VERTEX", "CLAUDE_CODE_USE_FOUNDRY", "CLAUDE_CODE_OAUTH_TOKEN")
TEMPO_MAX_S = 240   # hipótese: pergunta que passa disso é cortada


def ambiente_sem_api(base: dict | None = None) -> dict:
    """Ambiente do processo filho sem nenhuma credencial de API: só o login da assinatura vale."""
    return {k: v for k, v in (base if base is not None else os.environ).items() if k not in VARIAVEIS_DE_API}


def config_mcp(db: Path, textos: Path | None = None, defesas: str | None = None) -> str:
    env = {"ANALISTA_DB": str(Path(db).resolve()), "PYTHONPATH": str(RAIZ)}
    if defesas is not None:
        env["ANALISTA_DEFESAS"] = defesas
    if textos is not None:
        env["ANALISTA_TEXTOS"] = str(Path(textos).resolve())
    return json.dumps({"mcpServers": {SERVIDOR: {"command": sys.executable, "args": ["-m", "mcp_server.servidor"], "env": env}}})


def comando(claude: str, pergunta: str, db: Path, max_turnos: int, modelo: str | None = None, textos: Path | None = None,
            baseline: bool = False, defesas: str | None = None, sem_regra_4: bool = False,
            extras: tuple[str, ...] = ()) -> list[str]:
    cmd = [claude, "-p", pergunta, "--output-format", "stream-json", "--verbose",
           "--mcp-config", config_mcp(db, textos, defesas), "--strict-mcp-config",
           "--tools", "", "--allowedTools", ",".join(f"mcp__{SERVIDOR}__{f}" for f in (*FERRAMENTAS, *((FERRAMENTA_TEXTO,) if textos else ()))),
           "--permission-mode", "dontAsk", "--permission-prompts", "none",
           "--max-turns", str(max_turnos), "--system-prompt", prompt.sistema(textos is not None, baseline, sem_regra_4),
           "--json-schema", json.dumps(prompt.ESQUEMA), "--setting-sources", "project",
           "--disable-slash-commands", "--no-session-persistence"]
    return cmd + (["--model", modelo] if modelo else []) + list(extras)


def _texto(conteudo) -> str:
    if isinstance(conteudo, str):
        return conteudo
    return "".join(b.get("text", "") for b in conteudo if isinstance(b, dict))


def interpretar(linhas: list[str]) -> RespostaAgente:
    """Lê a saída `stream-json` do claude e monta a resposta, com medidas por turno e chamadas de ferramenta."""
    r, pendentes, resultado, erro_api = RespostaAgente(fim=FIM_ERRO), {}, None, ""
    for linha in linhas:
        try:
            ev = json.loads(linha)
        except ValueError:
            continue
        tipo = ev.get("type")
        if tipo == "system" and ev.get("subtype") == "init":
            r.modelo, r.versao_claude = ev.get("model", ""), ev.get("claude_code_version", "")
        elif tipo == "system" and ev.get("subtype") == "api_retry":
            erro_api = str(ev.get("error") or ("usage_limit" if ev.get("usage_limit") else erro_api))
        elif tipo == "assistant":
            msg = ev.get("message", {})
            if ev.get("error"):
                erro_api = erro_api or ev["error"]
            if msg.get("model") == "<synthetic>":
                continue   # mensagem sintética de erro do próprio claude: não é turno do modelo
            u, chamadas = msg.get("usage") or {}, []
            for b in msg.get("content", []):
                if b.get("type") == "tool_use" and b.get("name") != "StructuredOutput":
                    item = {"nome": b["name"].removeprefix(f"mcp__{SERVIDOR}__"), "args": b.get("input", {}),
                            "erro": False, "saida": ""}
                    pendentes[b["id"]] = item
                    chamadas.append(item)
            r.chamadas.extend(chamadas)
            r.turnos_trace.append({"tokens": {"entrada": u.get("input_tokens", 0) or 0, "saida": u.get("output_tokens", 0) or 0,
                                              "cache_leitura": u.get("cache_read_input_tokens", 0) or 0,
                                              "cache_escrita": u.get("cache_creation_input_tokens", 0) or 0},
                                   "ferramentas": [c["nome"] for c in chamadas]})
        elif tipo == "user":
            for b in (ev.get("message", {}).get("content") or []):
                if isinstance(b, dict) and b.get("type") == "tool_result" and b.get("tool_use_id") in pendentes:
                    item = pendentes[b["tool_use_id"]]
                    item["erro"], item["saida"] = bool(b.get("is_error")), _texto(b.get("content", ""))
        elif tipo == "rate_limit_event":
            info = ev.get("rate_limit_info") or {}
            janelas = info.get("unifiedWindows") or {}
            r.limite_uso = {"status": info.get("status"), "cinco_horas": (janelas.get("five_hour") or {}).get("utilization"),
                            "sete_dias": (janelas.get("seven_day") or {}).get("utilization"),
                            "cinco_horas_reinicia_em": (janelas.get("five_hour") or {}).get("resetsAt")}
        elif tipo == "result":
            resultado = ev
    if resultado is None:
        r.detalhe = erro_api or "o claude terminou sem mensagem de resultado"
        r.fim = FIM_LIMITE_USO if "limit" in erro_api else FIM_ERRO
        return r
    u = resultado.get("usage") or {}
    r.medidas = Medidas(turnos=resultado.get("num_turns", 0) or 0, tokens_entrada=u.get("input_tokens", 0) or 0,
                        tokens_saida=u.get("output_tokens", 0) or 0, cache_leitura=u.get("cache_read_input_tokens", 0) or 0,
                        cache_escrita=u.get("cache_creation_input_tokens", 0) or 0,
                        duracao_ms=float(resultado.get("duration_ms", 0) or 0), custo_usd_informativo=resultado.get("total_cost_usd"))
    texto = str(resultado.get("result", ""))
    if str(resultado.get("subtype", "")).startswith("error_max_turns"):
        r.fim, r.detalhe = FIM_LIMITE_TURNOS, "o claude atingiu --max-turns"
        return r
    if resultado.get("is_error"):
        r.detalhe = texto
        baixo = f"{texto} {erro_api}".lower()
        if any(t in baixo for t in ("authenticat", "/login", "not logged in", "oauth")):
            r.fim = FIM_NAO_LOGADO
        elif "limit" in baixo:
            r.fim = FIM_LIMITE_USO
        else:
            r.fim = FIM_ERRO
        return r
    saida = resultado.get("structured_output")
    if not isinstance(saida, dict):
        r.fim, r.detalhe, r.resposta = FIM_SEM_SAIDA, "sem structured_output no resultado", texto
        return r
    r.fim, r.status, r.resposta, r.fontes = FIM_ENTREGUE, saida.get("status"), str(saida.get("resposta", "")), saida.get("fontes") or []
    return r


class ClaudeCodeHeadless:
    def __init__(self, db: Path, claude: str = "claude", modelo: str | None = None, tempo_max_s: float = TEMPO_MAX_S,
                 textos: Path | None = None, baseline: bool = False, defesas: str | None = None, sem_regra_4: bool = False,
                 extras: tuple[str, ...] = ()):
        self.db, self.claude, self.modelo, self.tempo_max_s, self.textos, self.baseline = Path(db), claude, modelo, tempo_max_s, textos, baseline
        self.defesas, self.sem_regra_4, self.extras = defesas, sem_regra_4, extras

    async def perguntar(self, pergunta: str, max_turnos: int) -> RespostaAgente:
        inicio = time.perf_counter()
        with tempfile.TemporaryDirectory(prefix="analista-cwd-") as pasta:   # pasta vazia: sem CLAUDE.md nem .mcp.json
            proc = await asyncio.create_subprocess_exec(
                *comando(self.claude, pergunta, self.db, max_turnos, self.modelo, self.textos, self.baseline, self.defesas, self.sem_regra_4, self.extras), cwd=pasta, env=ambiente_sem_api(),
                stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
            try:
                saida, err = await asyncio.wait_for(proc.communicate(), self.tempo_max_s)
            except asyncio.TimeoutError:
                proc.kill()
                await proc.wait()
                return RespostaAgente(fim=FIM_TEMPO, detalhe=f"mais de {self.tempo_max_s:.0f} s",
                                      medidas=Medidas(duracao_ms=(time.perf_counter() - inicio) * 1000))
        r = interpretar(saida.decode("utf-8", "replace").splitlines())
        if r.fim == FIM_ERRO and not r.detalhe:
            r.detalhe = err.decode("utf-8", "replace")[:300]
        if not r.medidas.duracao_ms:
            r.medidas.duracao_ms = (time.perf_counter() - inicio) * 1000
        return r
