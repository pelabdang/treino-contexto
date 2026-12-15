"""Tela de escrever do professor (#754 treino; #819 `PUT` e `DELETE` de semana e quinzena; #823 rascunho de periodo; ADR 0019; ADR 0004, adendo 25).

O `GET` de periodo e da #820 (ver `tela`). O rascunho de periodo (#823) so vale em periodo FECHADO e DENTRO das 12 semanas, e com treino
(`periodo_invalido`, `periodo_sem_treino`); gasta o mesmo contador de 10 por hora do rascunho de treino.

`/professores/{professor_id}/alunos/{atleta_id}/feedbacks`: `GET` (a tela), `PUT` (enviar e editar), `DELETE` e `POST .../rascunho`.
- O professor e o da SESSAO e o aluno passa por `atleta_visivel` (o `404` uniforme). Treino que nao e do aluno: `404` "atividade não encontrada".
- Treino nao elegivel (`multiesporte_pai`, `troca`): escreve, edita e apaga; sem rascunho.
- Texto do professor, exemplos e rascunho sao dado de saude: `Cache-Control: no-store`, `422` sem eco, nada em log (so `conta_id`, codigo
  de motivo, duracao e contagem de exemplos). O texto do professor nao e checado nem reescrito; o rascunho reprovado nao sai.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from datetime import date, datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as HTTPExceptionStarlette
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.autenticacao import ContaAtual, conta_liberada
from app.db.models import FEEDBACK_PROFESSOR_PERIODO_MAX, FEEDBACK_PROFESSOR_TREINO_MAX, Atividade, Atleta, FeedbackProfessor, Professor
from app.db.session import get_session
from app.llm.camada import Redator
from app.rotas.chat import Muitas, get_redator
from app.rotas.evolucao import Erro
from app.rotas.feedback_leituras import ia_out
from app.rotas.feedback_objetos import FeedbackIaOut, FeedbackProfessorOut, item_do_professor
from app.rotas.professor import RotaProfessor
from app.servicos import feedback_ia, rascunho, uso_ia
from app.servicos import feedback_professor as svc
from app.servicos.checkin import elegivel
from app.servicos.conexoes_vivas import DIAS_CURTOS
from app.explicacao.frases_periodo import resumo_periodo
from app.servicos import periodo as per
from app.servicos.fatos_periodo_banco import fatos_do_periodo, tem_treino_no_periodo
from app.servicos.carga_leitura import hoje_do_atleta
from app.servicos.fuso import data_local
from app.servicos.professor import agora_utc, atleta_visivel, professor_da_rota

log = logging.getLogger(__name__)

AVISO_NOMES = "O seu texto vai à IA como exemplo; evite nomes."  # ADR 0019, item 7: o texto exato
SEM_EXEMPLOS_TEXTO = "Você ainda não tem feedbacks enviados; o rascunho vem sem o seu estilo."
RASCUNHO_FALHOU_TEXTO = "Não foi possível gerar o rascunho agora. Escreva o seu texto."
FRASE_LIMITE = f"Você pediu {uso_ia.USOS_POR_HORA} rascunhos na última hora."
MODALIDADE_TEXTO = {"corrida": "Corrida", "natacao": "Natação", "ciclismo": "Ciclismo", "outra": "Treino"}

Escopo = Literal["treino", "semana", "quinzena"]


class RotaFeedback(RotaProfessor):
    """`no-store` em toda resposta (inclusive os erros): ha dado de saude."""

    LOG_500 = "feedback do professor"

    def get_route_handler(self) -> Callable:
        original = super().get_route_handler()

        async def handler(request: Request) -> Response:
            try:
                resposta = await original(request)
            except HTTPExceptionStarlette as e:
                e.headers = {**(e.headers or {}), "Cache-Control": "no-store"}
                raise
            resposta.headers["Cache-Control"] = "no-store"
            return resposta

        return handler


router = APIRouter(prefix="/professores/{professor_id}/alunos/{atleta_id}/feedbacks", tags=["feedback do professor"], route_class=RotaFeedback)

_404 = {404: {"model": Erro, "description": "Aluno invisivel (`atleta_nao_encontrado`, uniforme) ou treino que nao e dele (`atividade não encontrada`)"}}
_422 = {422: {"description": "`alvo_invalido`, `periodo_invalido`, `texto_vazio`, `texto_longo` ou, no rascunho, `atividade_sem_rascunho` e `periodo_sem_treino`. Nunca repete o enviado"}}


class AlvoIn(BaseModel):
    """O alvo do feedback: `treino` com `atividade_id`, ou `semana`/`quinzena` com `periodo_inicio` (a segunda). `GET` e rascunho de periodo: #820 e #823."""

    escopo: Escopo
    atividade_id: int | None = None
    periodo_inicio: date | None = None


class EnvioIn(AlvoIn):
    texto: str


class PeriodoOut(BaseModel):
    periodo_inicio: date
    periodo_texto: str


class ResumoPeriodoOut(BaseModel):
    frases: list[str]
    sem_treinos_texto: str | None = None


class TelaFeedbackOut(BaseModel):
    escopo: Escopo
    atividade_id: int | None
    periodo_inicio: date | None
    aluno_nome: str
    alvo_texto: str  # "Corrida · ter, 25/11"
    periodos: list[PeriodoOut]  # [] no treino
    aviso_nomes: str
    limite_caracteres: int
    periodos_enviados: list[PeriodoOut]  # [] no treino
    rascunho_disponivel: bool
    sem_exemplos_texto: str | None
    resumo_periodo: ResumoPeriodoOut | None  # null no treino
    feedback_professor: list[FeedbackProfessorOut]  # so o do professor da sessao: 0 ou 1
    feedback_ia: FeedbackIaOut | None


class RascunhoOut(BaseModel):
    texto: str | None  # so o aprovado
    mensagem: str | None  # so sem texto: a frase pronta
    motivo: str | None  # so sem texto: texto_reprovado, provedor_erro, provedor_tempo_limite, provedor_nao_configurado, limite_de_chamadas, pedido_grande_demais
    sem_exemplos_texto: str | None


def _422_(codigo: str, msg: str, campo: str, onde: str = "body") -> HTTPException:
    return HTTPException(status_code=422, detail=[{"loc": [onde, campo], "msg": msg, "type": codigo}])


def _atividade_do_alvo(session: Session, atleta_id: int, alvo: AlvoIn, onde: str) -> Atividade:
    if alvo.escopo != "treino" or alvo.atividade_id is None or alvo.periodo_inicio is not None:
        raise _422_("alvo_invalido", "alvo inválido", "escopo", onde)  # semana e quinzena entram na #756
    a = session.get(Atividade, alvo.atividade_id) if 0 < alvo.atividade_id < 2**31 else None
    if a is None or a.atleta_id != atleta_id:
        raise HTTPException(status_code=404, detail="atividade não encontrada")
    return a


def _fuso_do_aluno(session: Session, atleta_id: int) -> int | None:
    """O fuso do aluno e o de `hoje_do_atleta`: o da atividade mais recente dele."""
    return session.scalar(select(Atividade.fuso_min).where(Atividade.atleta_id == atleta_id)
                          .order_by(Atividade.inicio.desc(), Atividade.id.desc()).limit(1))


def _alvo_valido(alvo: AlvoIn, onde: str) -> None:
    """`alvo_invalido` do adendo 25: treino + `atividade_id`, ou semana/quinzena + `periodo_inicio`; incompleto ou misturado nao vale."""
    try:
        per.validar_alvo(alvo.escopo, alvo.atividade_id, alvo.periodo_inicio)
    except per.ErroDePeriodo as e:
        raise _422_(e.tipo, e.msg, "escopo", onde) from None


def _periodo_do_alvo(session: Session, professor_id: int, atleta_id: int, alvo: AlvoIn, onde: str, agora: datetime,
                      escrevendo: bool) -> tuple[per.Periodo, FeedbackProfessor | None]:
    """O periodo fechado do alvo e o texto que este professor ja tem nele. `periodo_invalido` se nao comeca na segunda, esta em curso ou,
    so ao escrever o PRIMEIRO texto, esta fora das 12 semanas (editar e apagar nao tem prazo)."""
    hoje = hoje_do_atleta(_fuso_do_aluno(session, atleta_id), agora)
    try:
        p = per.validar_periodo(alvo.escopo, alvo.periodo_inicio, hoje, permitir_fora_da_janela=True)
        existente = svc.do_periodo(session, professor_id, atleta_id, p.escopo, p.inicio)
        if escrevendo and existente is None:
            per.validar_periodo(alvo.escopo, alvo.periodo_inicio, hoje)
    except per.ErroDePeriodo as e:
        raise _422_(e.tipo, e.msg, "periodo_inicio", onde) from None
    return p, existente


def _alvo_da_consulta(escopo: Escopo = Query(...), atividade_id: int | None = None, periodo_inicio: date | None = None) -> AlvoIn:
    return AlvoIn(escopo=escopo, atividade_id=atividade_id, periodo_inicio=periodo_inicio)


def _sem_exemplos_texto(session: Session, professor_id: int, agora: datetime) -> str | None:
    return None if rascunho.selecionar_exemplos(session, professor_id, agora) else SEM_EXEMPLOS_TEXTO


def _item(session: Session, professor_id: int, f, atleta_id: int) -> FeedbackProfessorOut:
    nome = session.scalar(select(Professor.nome).where(Professor.id == professor_id))
    fuso_min = _fuso_do_aluno(session, atleta_id)
    return item_do_professor(f, nome, fuso_min, para_o_autor=True)


@router.get("", response_model=TelaFeedbackOut, operation_id="feedbackDoAluno", responses={**_404, **_422})
def tela(atleta_id: int, alvo: AlvoIn = Depends(_alvo_da_consulta), professor_id: int = Depends(professor_da_rota),
         session: Session = Depends(get_session), agora: datetime = Depends(agora_utc)) -> TelaFeedbackOut:
    """A tela de escrever sobre um treino: o alvo, o aviso de nomes, o teto, o que o professor ja enviou e se ha rascunho."""
    # Periodo (`escopo` semana ou quinzena, #820): sem `periodo_inicio`, o ultimo periodo fechado. Fora das 12 semanas so abre com texto DESTE
    # professor (senao `422 periodo_invalido`); ai o `resumo_periodo` vem normalmente e `rascunho_disponivel` e `false`. (Fora do docstring de
    # proposito: ele vai ao `openapi.json`, e o cliente so se regera na #833.)
    atleta: Atleta = atleta_visivel(session, professor_id, atleta_id, agora)
    if alvo.escopo != "treino":
        return _tela_do_periodo(session, professor_id, atleta, alvo, agora)
    a = _atividade_do_alvo(session, atleta_id, alvo, "query")
    f = svc.do_professor(session, professor_id, atleta_id, a.id)
    dia = data_local(a.inicio, a.fuso_min)
    return TelaFeedbackOut(
        escopo="treino", atividade_id=a.id, periodo_inicio=None, aluno_nome=atleta.nome,
        alvo_texto=f"{MODALIDADE_TEXTO.get(a.modalidade, 'Treino')} · {DIAS_CURTOS[dia.weekday()]}, {dia:%d/%m}",
        periodos=[], aviso_nomes=AVISO_NOMES, limite_caracteres=FEEDBACK_PROFESSOR_TREINO_MAX, periodos_enviados=[],
        rascunho_disponivel=elegivel(a), sem_exemplos_texto=_sem_exemplos_texto(session, professor_id, agora), resumo_periodo=None,
        feedback_professor=[] if f is None else [_item(session, professor_id, f, atleta_id)], feedback_ia=ia_out(feedback_ia.do_professor(session, a)))  # so o que o aluno ja pediu, em dia


def _tela_do_periodo(session: Session, professor_id: int, atleta: Atleta, alvo: AlvoIn, agora: datetime) -> TelaFeedbackOut:
    if alvo.atividade_id is not None:
        raise _422_("alvo_invalido", "alvo inválido", "escopo", "query")
    hoje = hoje_do_atleta(_fuso_do_aluno(session, atleta.id), agora)
    inicio = alvo.periodo_inicio
    if inicio is None:  # o ultimo periodo fechado (a quinzena que termina nele)
        inicio = per.ultimo_periodo_fechado(alvo.escopo, hoje).inicio
    p, f = _periodo_do_alvo(session, professor_id, atleta.id, AlvoIn(escopo=alvo.escopo, periodo_inicio=inicio), "query", agora, escrevendo=True)
    pacote = fatos_do_periodo(session, atleta.id, p.escopo, p.inicio)
    na_janela = per.estado_do_periodo(p.escopo, p.inicio, hoje) == per.FECHADA
    saida = lambda datas: [PeriodoOut(periodo_inicio=d, periodo_texto=per.periodo_texto(p.escopo, d, hoje)) for d in datas]  # noqa: E731
    return TelaFeedbackOut(
        escopo=p.escopo, atividade_id=None, periodo_inicio=p.inicio, aluno_nome=atleta.nome, alvo_texto=per.alvo_texto(p.escopo, p.inicio, hoje),
        periodos=saida(x.inicio for x in per.periodos_fechados(p.escopo, hoje)), aviso_nomes=AVISO_NOMES,
        limite_caracteres=FEEDBACK_PROFESSOR_PERIODO_MAX, periodos_enviados=saida(svc.periodos_enviados(session, professor_id, atleta.id, p.escopo)),
        rascunho_disponivel=pacote is not None and na_janela, sem_exemplos_texto=_sem_exemplos_texto(session, professor_id, agora),
        resumo_periodo=ResumoPeriodoOut(**resumo_periodo(pacote, p.escopo)),
        feedback_professor=[] if f is None else [_item(session, professor_id, f, atleta.id)],
        feedback_ia=ia_out(feedback_ia.do_professor_periodo(session, atleta.id, p.escopo, p.inicio, pacote)))


@router.put("", response_model=FeedbackProfessorOut, operation_id="enviarFeedbackDoAluno", responses={**_404, **_422})
def enviar(atleta_id: int, corpo: EnvioIn, professor_id: int = Depends(professor_da_rota), conta: ContaAtual = Depends(conta_liberada),
           session: Session = Depends(get_session), agora: datetime = Depends(agora_utc)) -> FeedbackProfessorOut:
    """Envia o feedback do treino ou do periodo (limite 700 e 1.000), ou edita o ja enviado (o aluno passa a ver "editado em dd/mm"). O mesmo texto nao muda nada; o primeiro texto de periodo so nas ultimas 12 semanas."""
    atleta_visivel(session, professor_id, atleta_id, agora)
    _alvo_valido(corpo, "body")
    if corpo.escopo == "treino":
        a = _atividade_do_alvo(session, atleta_id, corpo, "body")
        limite = FEEDBACK_PROFESSOR_TREINO_MAX
    else:
        p, _ = _periodo_do_alvo(session, professor_id, atleta_id, corpo, "body", agora, escrevendo=True)
        limite = FEEDBACK_PROFESSOR_PERIODO_MAX
    texto = svc.normalizar(corpo.texto)
    if not texto:
        raise _422_("texto_vazio", "o texto não pode ser vazio", "texto")
    if len(texto) > limite:
        raise _422_("texto_longo", f"o texto passa de {limite} caracteres", "texto")
    f = (svc.enviar(session, professor_id, atleta_id, a.id, texto, agora) if corpo.escopo == "treino"
         else svc.enviar_periodo(session, professor_id, atleta_id, p.escopo, p.inicio, texto, agora))
    log.info("feedback do professor: enviado conta=%s", conta.conta_id)  # so a conta: nunca professor e aluno juntos
    return _item(session, professor_id, f, atleta_id)


@router.delete("", status_code=204, operation_id="apagarFeedbackDoAluno", responses={**_404, **_422})
def apagar(atleta_id: int, alvo: AlvoIn = Depends(_alvo_da_consulta), professor_id: int = Depends(professor_da_rota),
           conta: ContaAtual = Depends(conta_liberada), session: Session = Depends(get_session), agora: datetime = Depends(agora_utc)) -> Response:
    """Apaga o feedback do professor sobre o treino ou o periodo (o aluno deixa de ver). `204` tambem quando ja nao havia; sem prazo."""
    atleta_visivel(session, professor_id, atleta_id, agora)
    _alvo_valido(alvo, "query")
    if alvo.escopo == "treino":
        a = _atividade_do_alvo(session, atleta_id, alvo, "query")
        svc.apagar(session, professor_id, atleta_id, a.id)
    else:
        p, _ = _periodo_do_alvo(session, professor_id, atleta_id, alvo, "query", agora, escrevendo=False)
        svc.apagar_periodo(session, professor_id, atleta_id, p.escopo, p.inicio)
    log.info("feedback do professor: apagado conta=%s", conta.conta_id)
    return Response(status_code=204)


@router.post("/rascunho", response_model=RascunhoOut, operation_id="gerarRascunhoDoAluno",
             responses={**_404, **_422, 429: {"model": Muitas, "description": "10 rascunhos por hora por professor; `espere_texto`, `espere_s` e `Retry-After`"}})
def gerar_rascunho(atleta_id: int, corpo: AlvoIn, professor_id: int = Depends(professor_da_rota), conta: ContaAtual = Depends(conta_liberada),
                   session: Session = Depends(get_session), agora: datetime = Depends(agora_utc), redator: Redator = Depends(get_redator)):
    """O rascunho da IA, a pedido do professor. Nada e gravado nem enviado: o texto volta so para a tela dele."""
    # Periodo (#823): `escopo` semana ou quinzena + `periodo_inicio`; `periodo_invalido` e `periodo_sem_treino`. Fora do docstring de proposito (ele vai ao `openapi.json`).
    atleta_visivel(session, professor_id, atleta_id, agora)
    _alvo_valido(corpo, "body")
    if corpo.escopo == "treino":
        a = _atividade_do_alvo(session, atleta_id, corpo, "body")
        if not elegivel(a):
            raise _422_("atividade_sem_rascunho", "este treino não tem rascunho", "atividade_id")
        gerar = lambda momento, conferir, reservar: rascunho.gerar_rascunho(session, professor_id, a, redator, momento, conferir, reservar)  # noqa: E731
    else:
        hoje = hoje_do_atleta(_fuso_do_aluno(session, atleta_id), agora)
        try:
            p = per.validar_periodo(corpo.escopo, corpo.periodo_inicio, hoje)  # fechado e dentro das 12 semanas, sem excecao
        except per.ErroDePeriodo as e:
            raise _422_(e.tipo, e.msg, "periodo_inicio") from None
        if not tem_treino_no_periodo(session, atleta_id, p.escopo, p.inicio):
            raise _422_("periodo_sem_treino", "este período não tem treinos", "periodo_inicio")
        gerar = lambda momento, conferir, reservar: rascunho.gerar_rascunho_de_periodo(  # noqa: E731
            session, professor_id, atleta_id, p.escopo, p.inicio, redator, momento, conferir, reservar)
    inicio = time.monotonic()
    primeiro = [agora]  # a primeira volta usa o instante do pedido; as seguintes, o relogio de agora

    def momento() -> datetime:
        return primeiro.pop() if primeiro else datetime.now(timezone.utc)

    try:
        r = gerar(momento, lambda: atleta_visivel(session, professor_id, atleta_id, datetime.now(timezone.utc)),
                  lambda: uso_ia.reservar(session, conta.conta_id, "rascunho", agora))
    except uso_ia.LimiteDeUso as e:  # antes da primeira chamada: nada foi ao provedor
        return JSONResponse(status_code=429, headers={"Retry-After": str(e.espere_s)},
                            content={"detail": FRASE_LIMITE, "espere_s": e.espere_s, "espere_texto": uso_ia.espere_texto(e.espere_s)})
    log.info("rascunho: conta=%s motivo=%s chamadas=%s exemplos=%s duracao_ms=%s", conta.conta_id, r.motivo, r.chamadas, r.exemplos,
             int((time.monotonic() - inicio) * 1000))
    return RascunhoOut(texto=r.texto, mensagem=None if r.texto is not None else RASCUNHO_FALHOU_TEXTO, motivo=r.motivo,
                       sem_exemplos_texto=_sem_exemplos_texto(session, professor_id, agora))
