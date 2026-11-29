"""Convites do professor (#659, ADR 0018, item 8): `POST`, `GET` e `DELETE` em `/professores/{id}/convites`.

Entram por `professor_da_rota` (404 uniforme). O codigo aparece UMA vez, no corpo do 201; nunca em log, caminho ou query string.
O log leva so `professor_id` e `convite_id`. O 422 e o 500 seguem a `RotaProfessor` (sem eco da entrada).
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Literal

from fastapi import Depends, HTTPException, Query, Response, APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db.session import get_session
from app.rotas.evolucao import Erro
from app.rotas.professor import RotaProfessor
from app.servicos import convite as svc
from app.servicos.professor import agora_utc, professor_da_rota

log = logging.getLogger(__name__)

router = APIRouter(prefix="/professores/{professor_id}/convites", tags=["professor"], route_class=RotaProfessor)

Estado = Literal["aberto", "usado", "cancelado", "vencido"]


class ConviteIn(BaseModel):
    etiqueta: str | None = Field(default=None, max_length=svc.ETIQUETA_MAX)


class ConviteCriadoOut(BaseModel):
    convite_id: int
    codigo: str  # "XXXX-XXXX"; so nesta resposta
    expira_em: datetime
    expira_texto: str  # pronto, no horario de Sao Paulo: "Vale até 30/11, 14:20"


class ConviteOut(BaseModel):
    convite_id: int
    estado: Estado
    criado_em: datetime
    expira_em: datetime
    etiqueta: str | None = None  # so nos abertos
    expira_texto: str | None = None  # "Vale até 30/11, 14:20" (aberto) ou "Venceu em ..." (vencido); nulo em usado e cancelado


class MuitosPorHora(BaseModel):
    detail: str
    espere_s: int
    espere_texto: str


def _espere_texto(s: int) -> str:
    return f"Você pode gerar outro código em {max(1, -(-s // 60))} min."


@router.post(
    "",
    status_code=201,
    response_model=ConviteCriadoOut,
    responses={
        409: {"model": Erro, "description": "20 convites abertos (`limite_de_convites_abertos`); cancele um"},
        429: {"model": MuitosPorHora, "description": "10 convites criados na ultima hora; `espere_s`, `espere_texto` e `Retry-After`"},
    },
)
def criar_convite(
    corpo: ConviteIn | None = None,
    professor_id: int = Depends(professor_da_rota),
    session: Session = Depends(get_session),
    agora: datetime = Depends(agora_utc),
):
    """Gera um convite de uso unico e 48 h. O `codigo` so vem aqui; o banco guarda o hash."""
    try:
        c = svc.criar(session, professor_id, corpo.etiqueta if corpo else None, agora)
    except svc.LimiteDeConvitesAbertos:
        session.rollback()
        log.info("convites: recusado professor=%s motivo=limite_de_convites_abertos", professor_id)
        raise HTTPException(status_code=409, detail=[{"loc": ["body"], "msg": "convites abertos demais", "type": "limite_de_convites_abertos"}])
    except svc.LimiteDeCriacaoPorHora as e:
        session.rollback()
        log.info("convites: recusado professor=%s motivo=limite_por_hora", professor_id)
        return JSONResponse(status_code=429, headers={"Retry-After": str(e.espere_s)},
                            content={"detail": "muitos convites na última hora", "espere_s": e.espere_s, "espere_texto": _espere_texto(e.espere_s)})
    session.commit()
    log.info("convites: criado professor=%s convite=%s", professor_id, c.convite_id)
    return ConviteCriadoOut(convite_id=c.convite_id, codigo=c.codigo, expira_em=c.expira_em, expira_texto=c.expira_texto)


@router.get("", response_model=list[ConviteOut])
def listar_convites(
    estado: Estado | None = Query(default=None, description="`aberto` lista so os abertos"),
    professor_id: int = Depends(professor_da_rota),
    session: Session = Depends(get_session),
    agora: datetime = Depends(agora_utc),
):
    """Os convites do professor, sem o codigo. A etiqueta so aparece nos abertos."""
    return [ConviteOut(**vars(c)) for c in svc.listar(session, professor_id, agora, estado)]


@router.delete(
    "/{convite_id}",
    status_code=204,
    responses={
        404: {"model": Erro, "description": "Convite inexistente ou de outro professor (`convite_inexistente`)"},
        409: {"model": Erro, "description": "Convite que nao esta aberto (`convite_nao_aberto`)"},
    },
)
def cancelar_convite(
    convite_id: int,
    professor_id: int = Depends(professor_da_rota),
    session: Session = Depends(get_session),
    agora: datetime = Depends(agora_utc),
) -> Response:
    """Cancela um convite aberto: o codigo deixa de valer e a etiqueta e apagada."""
    try:
        svc.cancelar(session, professor_id, convite_id, agora)
    except svc.ConviteInexistente:
        session.rollback()
        raise HTTPException(status_code=404, detail=[{"loc": ["path", "convite_id"], "msg": "convite não encontrado", "type": "convite_inexistente"}])
    except svc.ConviteNaoAberto:
        session.rollback()
        raise HTTPException(status_code=409, detail=[{"loc": ["path", "convite_id"], "msg": "convite não está aberto", "type": "convite_nao_aberto"}])
    session.commit()
    log.info("convites: cancelado professor=%s convite=%s", professor_id, convite_id)
    return Response(status_code=204)
