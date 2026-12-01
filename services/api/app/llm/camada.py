"""Camada de LLM trocavel (issue #326, ADR 0013 item 3).

Provedor e modelo vem de `LLM_PROVIDER` e `LLM_MODEL` do `.env`; trocar e mudar o `.env`, sem tocar no codigo. So esta
camada chama o LiteLLM. Contrato:

- `Redator.redigir(sistema, pacote)` NUNCA levanta e devolve um `ResultadoLLM`: ou o `texto`, ou um `motivo` (codigo
  fechado, os mesmos do `CHECK` da tabela `feedback_treino`, ADR 0013 item 2).
- Tempo limite por chamada; SEM nova tentativa dentro da chamada (a proxima execucao do worker e a nova tentativa).
- Limite de chamadas por instancia (uma instancia por execucao do worker); a chamada acima do limite nem vai ao provedor.
- NADA do prompt, do pacote, do texto nem da mensagem de excecao do provedor vai para log, excecao ou saida: o erro e
  reduzido a um motivo pela CLASSE da excecao e a mensagem e descartada (ela pode repetir o corpo da requisicao).
  O LiteLLM tambem e configurado para nao registrar conteudo (`_configurar_litellm`).
- O pacote e o texto sao dado de saude: nada disso e gravado aqui.
"""

from __future__ import annotations

import json
import logging
import os
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol

from app.config import Settings

MOTIVO_NAO_CONFIGURADO = "provedor_nao_configurado"
MOTIVO_ERRO = "provedor_erro"
MOTIVO_TEMPO_LIMITE = "provedor_tempo_limite"
MOTIVO_LIMITE = "limite_de_chamadas"
MOTIVO_PROVEDOR_LIMITE = "provedor_limite"  # so no chat: o 429 do provedor (no feedback continua `limite_de_chamadas`, do CHECK da tabela)
MOTIVOS = (MOTIVO_NAO_CONFIGURADO, MOTIVO_ERRO, MOTIVO_TEMPO_LIMITE, MOTIVO_LIMITE)

PROVEDOR_FALSO = "falso"
# provedor -> campo de `Settings` com a chave. Provedor fora daqui e "nao configurado".
CHAVES = {"groq": "groq_api_key", "openai": "openai_api_key", "anthropic": "anthropic_api_key"}


class TempoLimite(Exception):
    """O provedor nao respondeu a tempo."""


class LimiteDoProvedor(Exception):
    """O provedor recusou por limite de requisicoes ou de tokens por minuto (HTTP 429). Sem a mensagem do provedor.

    `retry_apos_s`: o `retry-after` do provedor em segundos, se veio e e um numero (so o numero; nada do corpo da resposta)."""

    def __init__(self, retry_apos_s: float | None = None) -> None:
        super().__init__()
        self.retry_apos_s = retry_apos_s


def _retry_apos(e: BaseException) -> float | None:
    """O cabecalho `retry-after` da resposta 429, em segundos (0 a 3600), ou `None`. Le so o cabecalho; descarta o resto da excecao."""
    try:
        valor = float(e.response.headers.get("retry-after"))  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001
        return None
    return valor if 0 <= valor <= 3600 else None


class ErroProvedor(Exception):
    """Qualquer outra falha do provedor (rede, limite do plano, resposta vazia...). Sem texto da falha original."""


@dataclass(frozen=True)
class ResultadoLLM:
    texto: str | None
    motivo: str | None
    provedor: str | None  # valor de LLM_PROVIDER no momento (vai para `feedback_treino.provedor`)
    modelo: str | None  # valor de LLM_MODEL no momento


@dataclass(frozen=True)
class ChamadaFerramenta:
    """Uma chamada de ferramenta pedida pelo modelo. `argumentos` e `None` quando o JSON do provedor veio malformado."""

    id: str
    nome: str
    argumentos: dict[str, Any] | None


@dataclass(frozen=True)
class RespostaConversa:
    """O que o modelo devolveu numa volta do chat: texto final OU chamadas de ferramenta (ADR 0017, item 8)."""

    texto: str | None = None
    chamadas: tuple[ChamadaFerramenta, ...] = ()


@dataclass(frozen=True)
class ResultadoConversa:
    resposta: RespostaConversa | None
    motivo: str | None
    provedor: str | None
    modelo: str | None
    retry_apos_s: float | None = None  # so com `motivo = provedor_limite`: o `retry-after` do provedor, se veio


class ProvedorLLM(Protocol):
    def completar(self, sistema: str, usuario: str, timeout_s: float) -> str: ...

    def conversar(self, mensagens: list[dict[str, Any]], ferramentas: list[dict[str, Any]], timeout_s: float) -> RespostaConversa: ...


class ProvedorFalso:
    """Provedor dos testes e do CI: sem rede, sem chave. `modo` escolhe o que devolve, para provar as checagens e os erros."""

    # Passa na `checar_texto` (checagens_feedback@2) com pacote comum: cada linha com verbo da lista (com acento), sem número.
    # Com o atalho `dor` reprova por `dor_regra` (nao traz a frase da dor); ver `test_texto_do_provedor_falso_nas_checagens_reais`.
    TEXTO_BOM = (
        "Este é um texto de teste do provedor falso.\n"
        "Esta linha foi escrita só para os testes.\n"
        "Nenhum dado real é usado aqui."
    )
    TEXTO_RUIM = (  # sinteticos: numero fora do pacote, linguagem proibida e mais de 5 linhas
        "Voce correu 99 km hoje.\nIsso foi por causa do calor, com certeza.\nDescanse amanha.\n"
        "Voce deveria treinar mais.\nO professor aprovou.\nLinha extra.\n"
    )

    def __init__(self, texto: str | None = None, modo: str = "bom", roteiro: list[Any] | None = None, demo_chat: bool = False) -> None:
        if modo not in ("bom", "ruim", "vazio", "erro", "tempo", "limite"):
            raise ValueError("modo invalido")
        self.texto, self.modo = texto, modo
        # `demo_chat` (issue #648): sem roteiro, o chat responde sozinho, de forma deterministica (ver `_conversar_demo`). So o `.env`
        # (`LLM_PROVIDER=falso`) liga isto, em `criar_redator`; nos testes o padrao segue sendo "sem roteiro = erro".
        self.demo_chat = demo_chat
        self.chamadas = 0
        # `conversar`: lista de respostas na ordem das chamadas. Cada item e um `RespostaConversa`, um `str` (texto final) ou uma
        # excecao do provedor (`ErroProvedor`, `TempoLimite`, `LimiteDoProvedor`), que e levantada. Roteiro esgotado = erro.
        self.roteiro = list(roteiro) if roteiro is not None else None
        self.ferramentas_recebidas: list[list[dict[str, Any]]] = []  # os esquemas de cada chamada
        self.recebidas: list[list[dict[str, Any]]] = []  # as mensagens de cada chamada, para os testes conferirem o que iria ao provedor

    def conversar(self, mensagens: list[dict[str, Any]], ferramentas: list[dict[str, Any]], timeout_s: float) -> RespostaConversa:
        self.chamadas += 1
        self.recebidas.append(json.loads(json.dumps(mensagens)))
        self.ferramentas_recebidas.append(ferramentas)
        if self.roteiro is None and self.demo_chat:
            return _conversar_demo(mensagens)
        if not self.roteiro:
            raise ErroProvedor()
        item = self.roteiro.pop(0)
        if isinstance(item, BaseException):
            raise item
        return RespostaConversa(texto=item) if isinstance(item, str) else item

    def completar(self, sistema: str, usuario: str, timeout_s: float) -> str:
        self.chamadas += 1
        if self.modo == "erro":
            raise ErroProvedor()
        if self.modo == "tempo":
            raise TempoLimite()
        if self.modo == "limite":
            raise LimiteDoProvedor()
        if self.modo == "vazio":
            return ""
        if self.texto is not None:
            return self.texto
        return self.TEXTO_RUIM if self.modo == "ruim" else self.TEXTO_BOM


PREFIXO_SISTEMA_PROFESSOR = "Voce responde perguntas de um professor"  # o inicio do `prompt_chat_professor` (um teste confere que continua igual)


def _fala_com_professor(mensagens: list[dict[str, Any]]) -> bool:
    """O sistema do chat do professor fala do professor e do aluno; o do atleta, do atleta. O provedor falso so olha o inicio do sistema."""
    return any(m.get("role") == "system" and str(m.get("content", "")).startswith(PREFIXO_SISTEMA_PROFESSOR) for m in mensagens)


def _conversar_demo(mensagens: list[dict[str, Any]]) -> RespostaConversa:
    """Resposta do provedor falso do `.env` ao chat (issue #648): sem rede, sem chave, a mesma saida para o mesmo banco.

    Volta 1 (ainda sem resultado de ferramenta): chama `listar_atividades` (28 dias, 3 treinos). Volta 2: escreve duas linhas curtas
    **so com o texto pronto do resultado** (data, distancia, duracao, pace e total), que e o que a `checagens_chat@1` aceita. Nao le a
    pergunta: serve para ver o fluxo do app e da API de ponta a ponta, nao para conversar. Nada daqui vai a log.
    """
    resultados = [m for m in mensagens if m.get("role") == "tool"]  # o historico enviado ao provedor nao traz `tool` de perguntas antigas
    if not resultados:
        return RespostaConversa(chamadas=(ChamadaFerramenta("demo-1", "listar_atividades", {"periodo": "ultimos_28_dias", "limite": 3}),))
    try:
        r = json.loads(resultados[-1]["content"])
    except (KeyError, TypeError, ValueError):
        r = {}
    atividades = r.get("atividades") if isinstance(r, dict) else None
    if not atividades:
        return RespostaConversa(texto="Não encontrei treinos nos últimos 28 dias.")
    a = atividades[0]
    sujeito = "O treino mais recente do aluno foi" if _fala_com_professor(mensagens) else "Seu treino mais recente foi"  # #740: neutro para o professor
    linha = f"{sujeito} em {a['data_texto']}: {a['modalidade']}, {a['distancia_texto']} em {a['duracao_texto']}"
    linha += f", pace de {a['pace_texto']}." if a.get("pace_texto") else "."
    total = r["total"]
    return RespostaConversa(texto=f"{linha}\nNo período, {total} treino." if total == 1 else f"{linha}\nNo período, {total} treinos.")


def _configurar_litellm():
    """Importa o LiteLLM sem rede e sem registrar conteudo. Nomes conferidos no codigo da 1.108.4 (ver a ADR 0013)."""
    # sem isso a importacao tenta baixar a tabela de precos de um repositorio remoto
    os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
    # no modo padrao ("DEV") a importacao faz `load_dotenv()` e joga o `.env` mais proximo (com credenciais de outros
    # modulos) em `os.environ`; em "PRODUCTION" nao faz. Quem le o `.env` aqui e so o `Settings`.
    os.environ.setdefault("LITELLM_MODE", "PRODUCTION")
    import litellm

    litellm.turn_off_message_logging = True  # padrao False
    litellm.redact_messages_in_exceptions = True  # padrao False
    litellm.suppress_debug_info = True
    litellm.log_raw_request_response = False
    litellm.input_callback, litellm.success_callback = [], []
    litellm.failure_callback, litellm.callbacks = [], []
    for nome in ("LiteLLM", "LiteLLM Router", "LiteLLM Proxy", "httpx"):  # o padrao do LiteLLM e DEBUG
        logging.getLogger(nome).setLevel(logging.CRITICAL)
    return litellm


class ProvedorLiteLLM:
    """Chama `litellm.completion` com `<provedor>/<modelo>`. A chave vai explicita (nao polui `os.environ`)."""

    def __init__(self, provedor: str, modelo: str, chave: str, extra: dict[str, Any] | None = None,
                 max_tokens: int | None = None, reasoning_effort: str | None = None) -> None:
        self.provedor, self.modelo, self._chave = provedor, modelo, chave
        self._extra = extra or {}  # so para testes offline (`mock_response`)
        # Teto de saida e esforco de raciocinio (#395). Vazio/None/<=0 = nao manda o parametro (padrao do provedor).
        self.max_tokens = max_tokens if isinstance(max_tokens, int) and max_tokens > 0 else None
        self.reasoning_effort = (reasoning_effort or "").strip().lower() or None

    def _parametros(self) -> dict[str, Any]:
        p: dict[str, Any] = {}
        if self.max_tokens is not None:
            p["max_tokens"] = self.max_tokens
        if self.reasoning_effort is not None:
            p["reasoning_effort"] = self.reasoning_effort
            # nem todo modelo aceita `reasoning_effort`: sem isto o LiteLLM levanta UnsupportedParamsError e o
            # feedback viraria `provedor_erro`. Com isto ele descarta o parametro e segue (so vale para esta chamada).
            p["drop_params"] = True
        p.update(self._extra)
        return p

    def completar(self, sistema: str, usuario: str, timeout_s: float) -> str:
        litellm = _configurar_litellm()
        try:
            resp = litellm.completion(
                model=f"{self.provedor}/{self.modelo}",
                messages=[{"role": "system", "content": sistema}, {"role": "user", "content": usuario}],
                api_key=self._chave,
                timeout=timeout_s,
                num_retries=0,
                temperature=0.2,
                **self._parametros(),
            )
            texto = resp.choices[0].message.content
        except Exception as e:  # noqa: BLE001  (so a CLASSE conta; a mensagem pode ter dado de saude)
            if isinstance(e, TimeoutError) or "Timeout" in e.__class__.__name__:
                raise TempoLimite() from None
            if "RateLimit" in e.__class__.__name__ or getattr(e, "status_code", None) == 429:
                raise LimiteDoProvedor() from None
            raise ErroProvedor() from None
        if not isinstance(texto, str) or not texto.strip():
            raise ErroProvedor()
        return texto

    def conversar(self, mensagens: list[dict[str, Any]], ferramentas: list[dict[str, Any]], timeout_s: float) -> RespostaConversa:
        """Chamada com ferramentas (formato OpenAI). `drop_params` NAO se aplica: sem `tools` o laco nao funciona, e o erro vira `provedor_erro`."""
        litellm = _configurar_litellm()
        parametros = {k: v for k, v in self._parametros().items() if k != "drop_params"}
        try:
            resp = litellm.completion(
                model=f"{self.provedor}/{self.modelo}", messages=mensagens, tools=ferramentas, tool_choice="auto",
                api_key=self._chave, timeout=timeout_s, num_retries=0, temperature=0.2, drop_params=False, **parametros,
            )
            msg = resp.choices[0].message
            chamadas = tuple(
                ChamadaFerramenta(str(getattr(t, "id", "") or f"chamada_{i}"), str(t.function.name), _argumentos(t.function.arguments))
                for i, t in enumerate(getattr(msg, "tool_calls", None) or [])
            )
            texto = msg.content
        except Exception as e:  # noqa: BLE001  (so a CLASSE conta; a mensagem pode ter dado de saude)
            if isinstance(e, TimeoutError) or "Timeout" in e.__class__.__name__:
                raise TempoLimite() from None
            if "RateLimit" in e.__class__.__name__ or getattr(e, "status_code", None) == 429:
                raise LimiteDoProvedor(_retry_apos(e)) from None
            raise ErroProvedor() from None
        if chamadas:
            return RespostaConversa(chamadas=chamadas)
        if not isinstance(texto, str) or not texto.strip():
            raise ErroProvedor()
        return RespostaConversa(texto=texto)


def _argumentos(bruto: Any) -> dict[str, Any] | None:
    try:
        valor = json.loads(bruto) if isinstance(bruto, str) and bruto.strip() else ({} if bruto in (None, "") else bruto)
    except ValueError:
        return None
    return valor if isinstance(valor, dict) else None


class Redator:
    """Uma instancia por execucao do worker: conta as chamadas e traduz tudo em `ResultadoLLM`."""

    def __init__(self, provedor: ProvedorLLM | None, nome_provedor: str | None, modelo: str | None,
                 timeout_s: float = 20.0, limite_chamadas: int = 20, intervalo_s: float = 0.0,
                 dormir: Callable[[float], None] = time.sleep) -> None:
        self._provedor = provedor
        self.nome_provedor, self.modelo = nome_provedor, modelo
        self.timeout_s, self.limite_chamadas = timeout_s, limite_chamadas
        self.intervalo_s, self._dormir = max(0.0, intervalo_s), dormir
        self.chamadas = 0
        self.limite_do_provedor = False  # o provedor recusou por limite: quem chama deve parar a execucao

    @property
    def configurado(self) -> bool:
        return self._provedor is not None

    def _res(self, texto: str | None = None, motivo: str | None = None) -> ResultadoLLM:
        return ResultadoLLM(texto, motivo, self.nome_provedor, self.modelo)

    def redigir(self, sistema: str, pacote: dict | str) -> ResultadoLLM:
        self.limite_do_provedor = False  # vale so para ESTA chamada (um `Redator` reutilizado nao herda o 429 anterior)
        if self._provedor is None:
            return self._res(motivo=MOTIVO_NAO_CONFIGURADO)
        if self.chamadas >= self.limite_chamadas:
            return self._res(motivo=MOTIVO_LIMITE)
        if self.chamadas and self.intervalo_s:  # pausa so ENTRE chamadas, nunca antes da primeira
            self._dormir(self.intervalo_s)
        self.chamadas += 1
        usuario = pacote if isinstance(pacote, str) else json.dumps(pacote, ensure_ascii=False, separators=(",", ":"))  # compacto e na ordem do pacote (menos tokens)
        try:
            texto = self._provedor.completar(sistema, usuario, self.timeout_s)
        except TempoLimite:
            return self._res(motivo=MOTIVO_TEMPO_LIMITE)
        except LimiteDoProvedor:
            self.limite_do_provedor = True
            return self._res(motivo=MOTIVO_LIMITE)
        except Exception:  # noqa: BLE001  (nunca repete nem registra a excecao)
            return self._res(motivo=MOTIVO_ERRO)
        if not isinstance(texto, str) or not texto.strip():
            return self._res(motivo=MOTIVO_ERRO)
        return self._res(texto=limpar_texto(texto))

    def conversar(self, mensagens: list[dict[str, Any]], ferramentas: list[dict[str, Any]],
                           timeout_s: float | None = None) -> ResultadoConversa:
        """Uma volta do chat. Mesmas regras de `redigir`: nunca levanta, devolve um motivo; sem nova tentativa; conta no limite da instancia."""
        self.limite_do_provedor = False

        def res(r: RespostaConversa | None = None, motivo: str | None = None, retry_apos_s: float | None = None) -> ResultadoConversa:
            return ResultadoConversa(r, motivo, self.nome_provedor, self.modelo, retry_apos_s)

        if self._provedor is None:
            return res(motivo=MOTIVO_NAO_CONFIGURADO)
        if self.chamadas >= self.limite_chamadas:
            return res(motivo=MOTIVO_LIMITE)
        if self.chamadas and self.intervalo_s:
            self._dormir(self.intervalo_s)
        self.chamadas += 1
        try:
            r = self._provedor.conversar(mensagens, ferramentas, self.timeout_s if timeout_s is None else timeout_s)
        except TempoLimite:
            return res(motivo=MOTIVO_TEMPO_LIMITE)
        except LimiteDoProvedor as e:
            self.limite_do_provedor = True
            return res(motivo=MOTIVO_PROVEDOR_LIMITE, retry_apos_s=e.retry_apos_s)
        except Exception:  # noqa: BLE001  (nunca repete nem registra a excecao)
            return res(motivo=MOTIVO_ERRO)
        if not isinstance(r, RespostaConversa) or not (r.chamadas or (isinstance(r.texto, str) and r.texto.strip())):
            return res(motivo=MOTIVO_ERRO)
        return res(r if r.chamadas else RespostaConversa(texto=limpar_texto(r.texto)))



def limpar_texto(texto: str) -> str:
    """Tira os espacos do fim de cada linha e os do comeco e do fim do texto (#367).

    Feito na camada, e nao no worker, porque o resquicio e do provedor: toda saida de `redigir` ja sai limpa, e o texto que as
    checagens leem e o que o worker grava e o MESMO. Nao muda nenhuma regra das checagens.
    """
    return "\n".join(linha.rstrip() for linha in texto.strip().splitlines())


def criar_redator(config: Settings | None = None, *, sem_pausa: bool = False) -> Redator:
    """Monta o `Redator` do `.env`. Sem provedor, sem modelo, sem chave ou provedor desconhecido: `nao configurado`.

    `sem_pausa=True` ignora `LLM_INTERVALO_S` (pausa do worker em lote): o chat responde em ate 45 s e nao pode dormir entre chamadas.
    """
    from app.config import settings

    c = config or settings
    provedor = (c.llm_provider or "").strip().lower()
    modelo = (c.llm_model or "").strip()
    comum = dict(timeout_s=c.llm_timeout_s, limite_chamadas=c.llm_limite_chamadas, intervalo_s=0.0 if sem_pausa else c.llm_intervalo_s)
    if provedor == PROVEDOR_FALSO:
        return Redator(ProvedorFalso(demo_chat=True), PROVEDOR_FALSO, modelo or PROVEDOR_FALSO, **comum)
    campo = CHAVES.get(provedor)
    chave = getattr(c, campo, None) if campo else None
    chave_txt = chave.get_secret_value().strip() if chave is not None else ""
    if not (provedor and modelo and campo and chave_txt):
        return Redator(None, provedor or None, modelo or None, **comum)
    lite = ProvedorLiteLLM(provedor, modelo, chave_txt, max_tokens=c.llm_max_tokens, reasoning_effort=c.llm_reasoning_effort)
    return Redator(lite, provedor, modelo, **comum)
