"""Resumos do atleta: a lista, um período e o "visto" (#824; adendo 25 da ADR 0004, "Resumos do atleta"; ADR 0019, item 6).

`GET /atletas/{id}/resumos`, `GET .../resumos/{escopo}/{periodo_inicio}` e `PUT .../resumos/{escopo}/{periodo_inicio}/visto`. Só o atleta da sessão
(`atleta_da_sessao`: outro id, o `404` uniforme). Texto de professor e texto da IA são dado de saúde: `Cache-Control: no-store` em toda resposta
(inclusive erro), nada em log, corpo ilegível não vira `500` (#856). O `GET` não grava nada e **não chama o provedor**: o "da IA" vem de
`feedback_ia_periodo.do_atleta_periodo`. A exceção do "visto" do cartão com botão é do app (#774).
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as HTTPExceptionStarlette

from app.db.models import Atividade
from app.db.session import get_session
from app.explicacao.frases_periodo import resumo_periodo
from app.rotas.checkin import RotaCheckin
from app.rotas.evolucao import Erro
from app.rotas.feedback_leituras import ia_out, textos_do_periodo
from app.rotas.feedback_objetos import FeedbackIaOut, FeedbackProfessorOut
from app.servicos import periodo as per
from app.servicos import resumos as svc
from app.servicos.carga_leitura import hoje_do_atleta
from app.servicos.fatos_periodo_banco import fatos_do_periodo
from app.servicos.feedback_ia_periodo import do_atleta_periodo
from app.servicos.professor import agora_utc

Escopo = Literal["semana", "quinzena"]
NAO_ENCONTRADO = "resumo_nao_encontrado"


class RotaResumos(RotaCheckin):
    """`no-store` em toda resposta, inclusive os erros: há dado de saúde."""

    MSG_500 = "erro ao processar os resumos"
    LOG_500 = "resumos"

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


router = APIRouter(prefix="/atletas/{atleta_id}/resumos", tags=["resumos"], route_class=RotaResumos)


class ResumoItemOut(BaseModel):
    escopo: Escopo
    periodo_inicio: date  # a segunda-feira da primeira semana
    periodo_texto: str  # "Semana de 17/11 a 23/11"
    do_professor: bool  # há texto de professor neste período (sem o nome dele)


class ResumosOut(BaseModel):
    resumo_novo: ResumoItemOut | None  # null sem novidade
    itens: list[ResumoItemOut]  # o que termina mais tarde primeiro; empate, a quinzena


class ResumoDoPeriodoOut(BaseModel):
    escopo: Escopo
    periodo_inicio: date
    periodo_texto: str
    sem_treinos_texto: str | None  # só em período sem treino: "Sem treinos nesta semana."
    feedback_professor: list[FeedbackProfessorOut]  # [] sem texto; inclusive de professor desconectado
    feedback_ia: FeedbackIaOut | None  # null: sem botão (sem treino, ou fora da janela sem texto em dia)


_404 = {404: {"model": Erro, "description": "Atleta de outro (404 uniforme) ou `resumo_nao_encontrado`"}}


def _fuso_do_atleta(session: Session, atleta_id: int) -> int | None:
    return session.scalar(select(Atividade.fuso_min).where(Atividade.atleta_id == atleta_id)
                          .order_by(Atividade.inicio.desc(), Atividade.id.desc()).limit(1))


def _item(r: svc.Resumo, hoje: date) -> ResumoItemOut:
    return ResumoItemOut(escopo=r.escopo, periodo_inicio=r.inicio, periodo_texto=per.periodo_texto(r.escopo, r.inicio, hoje), do_professor=r.do_professor)


def _nao_encontrado() -> HTTPException:
    return HTTPException(status_code=404, detail=[{"loc": ["path", "periodo_inicio"], "msg": "resumo não encontrado", "type": NAO_ENCONTRADO}])


@router.get("", response_model=ResumosOut, operation_id="resumosDoAtleta", responses=_404)
def listar(atleta_id: int, session: Session = Depends(get_session), agora: datetime = Depends(agora_utc)) -> ResumosOut:
    """Os resumos do atleta: períodos com texto de professor ou com pedido à IA (qualquer resultado), e o `resumo_novo` (um só, ou `null`)."""
    hoje = hoje_do_atleta(_fuso_do_atleta(session, atleta_id), agora)
    lista = svc.itens(session, atleta_id, hoje)
    novo = svc.resumo_novo(session, atleta_id, hoje, lista)
    return ResumosOut(resumo_novo=None if novo is None else _item(novo, hoje), itens=[_item(r, hoje) for r in lista])


@router.get("/{escopo}/{periodo_inicio}", response_model=ResumoDoPeriodoOut, operation_id="resumoDoPeriodo", responses=_404)
def um_periodo(atleta_id: int, escopo: Escopo, periodo_inicio: date, session: Session = Depends(get_session),
               agora: datetime = Depends(agora_utc)) -> ResumoDoPeriodoOut:
    """Um período: o texto do professor (todos, inclusive de desconectado) e o "da IA" já guardado. Não grava nada e não chama o provedor."""
    hoje = hoje_do_atleta(_fuso_do_atleta(session, atleta_id), agora)
    if not svc.existe(session, atleta_id, escopo, periodo_inicio, hoje):
        raise _nao_encontrado()
    pacote = fatos_do_periodo(session, atleta_id, escopo, periodo_inicio)
    lido = do_atleta_periodo(session, atleta_id, escopo, periodo_inicio, pacote)
    if lido is not None and per.estado_do_periodo(escopo, periodo_inicio, hoje) != per.FECHADA and lido.estado != "pronto":
        lido = None  # fora da janela a IA não gera: só o texto guardado em dia aparece
    return ResumoDoPeriodoOut(
        escopo=escopo, periodo_inicio=periodo_inicio, periodo_texto=per.periodo_texto(escopo, periodo_inicio, hoje),
        sem_treinos_texto=resumo_periodo(pacote, escopo)["sem_treinos_texto"],
        feedback_professor=textos_do_periodo(session, atleta_id, escopo, periodo_inicio), feedback_ia=ia_out(lido))


@router.put("/{escopo}/{periodo_inicio}/visto", status_code=204, operation_id="marcarResumoVisto", responses=_404)
def visto(atleta_id: int, escopo: Escopo, periodo_inicio: date, session: Session = Depends(get_session),
          agora: datetime = Depends(agora_utc)) -> Response:
    """Grava ou atualiza o `visto_em` do período (sem corpo). O app chama quando o resumo carrega; a exceção do cartão com botão é do app."""
    hoje = hoje_do_atleta(_fuso_do_atleta(session, atleta_id), agora)
    if not svc.existe(session, atleta_id, escopo, periodo_inicio, hoje):
        raise _nao_encontrado()
    svc.marcar_visto(session, atleta_id, escopo, periodo_inicio, agora)
    return Response(status_code=204)
