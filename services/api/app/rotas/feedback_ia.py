"""`POST /atletas/{atleta_id}/feedback-ia`: o botão "Gerar feedback da IA" (issue #755; adendo 25 da ADR 0004; ADR 0019, itens 2 e 9).

Só o atleta da sessão (`atleta_da_sessao`); o professor não tem este botão. O alvo é um treino, ou (#822) uma semana ou quinzena FECHADA
(`periodo_inicio` = a segunda). Texto da IA é dado de saúde: `Cache-Control: no-store` em toda resposta (inclusive erro), o 422 não repete o
enviado, o corpo ilegível é 400 (#856), o 500 tem texto fixo e nada vai a log.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as HTTPExceptionStarlette

from app.autenticacao import ContaAtual, conta_liberada
from app.db.models import Atividade
from app.db.session import get_session
from app.llm.camada import Redator, criar_redator
from app.rotas.checkin import RotaCheckin
from app.rotas.evolucao import Erro
from app.rotas.feedback_leituras import ia_out
from app.rotas.feedback_objetos import FeedbackIaOut
from app.servicos import feedback_ia as svc
from app.servicos import feedback_ia_periodo as svc_periodo
from app.servicos import periodo as per
from app.servicos import uso_ia
from app.servicos.carga_leitura import hoje_do_atleta
from app.servicos.checkin import elegivel

SEM_CACHE = {"Cache-Control": "no-store"}
FRASE_LIMITE = f"Você fez {uso_ia.USOS_POR_HORA} pedidos à IA na última hora."


class RotaFeedbackIa(RotaCheckin):
    MSG_500 = "erro ao processar o feedback"
    LOG_500 = "feedback-ia"

    def get_route_handler(self) -> Callable:
        original = super().get_route_handler()

        async def handler(request: Request) -> Response:
            try:
                resposta = await original(request)
            except HTTPExceptionStarlette as e:  # `404`, `422` e o `400` do corpo ilegível também levam `no-store`
                e.headers = {**(e.headers or {}), **SEM_CACHE}
                raise
            resposta.headers.update(SEM_CACHE)
            return resposta

        return handler


router = APIRouter(prefix="/atletas/{atleta_id}", tags=["feedback da IA"], route_class=RotaFeedbackIa)


class PedidoFeedbackIaIn(BaseModel):
    """O alvo do botao (adendo 25): `treino` com `atividade_id`, ou `semana`/`quinzena` com `periodo_inicio` (a segunda). Incompleto ou misturado: `alvo_invalido`."""

    escopo: Literal["treino", "semana", "quinzena"]
    atividade_id: int | None = None
    periodo_inicio: date | None = None


class MuitosPedidosOut(BaseModel):
    detail: str
    espere_s: int
    espere_texto: str  # "Tente de novo em 12 minutos."


def get_redator() -> Redator:
    """Um `Redator` por toque, sem a pausa do worker em lote. Os testes trocam por um provedor falso."""
    return criar_redator(sem_pausa=True)


def relogio() -> datetime:
    """Dependencia, para o teste fixar a hora."""
    return datetime.now(timezone.utc)


def _422(tipo: str, msg: str) -> HTTPException:
    return HTTPException(status_code=422, detail=[{"loc": ["body"], "msg": msg, "type": tipo}])


@router.post(
    "/feedback-ia",
    response_model=FeedbackIaOut,
    operation_id="gerarFeedbackIa",
    responses={
        404: {"model": Erro, "description": "Atleta ou treino não encontrados (treino de outro atleta também)"},
        422: {"description": "`alvo_invalido`, `atividade_sem_feedback_ia` (multiesporte_pai e troca), `periodo_invalido` (em curso, fora da segunda, ou fora das 12 semanas sem texto guardado em dia) ou `periodo_sem_treino`. Nunca repete o enviado"},
        429: {"model": MuitosPedidosOut, "description": "10 pedidos à IA na última hora; vem com `Retry-After`"},
    },
)
def gerar_feedback_ia(
    atleta_id: int,
    corpo: PedidoFeedbackIaIn,
    response: Response,
    session: Session = Depends(get_session),
    conta: ContaAtual = Depends(conta_liberada),
    redator: Redator = Depends(get_redator),
    agora: datetime = Depends(relogio),
):
    """Mostra o texto guardado em dia (sem chamar o provedor) ou gera agora. `pronto` ou `indisponivel`."""
    try:
        per.validar_alvo(corpo.escopo, corpo.atividade_id, corpo.periodo_inicio)
    except per.ErroDePeriodo as e:
        raise _422(e.tipo, e.msg) from None
    if corpo.escopo != "treino":
        return _periodo(session, atleta_id, conta, corpo, response, redator, agora)
    a = session.get(Atividade, corpo.atividade_id) if 0 < corpo.atividade_id < 2**31 else None  # fora do int4 o Postgres daria 500
    if a is None or a.atleta_id != atleta_id:
        raise HTTPException(status_code=404, detail="atividade não encontrada")
    if not elegivel(a):
        raise _422("atividade_sem_feedback_ia", "este treino não tem feedback da IA")
    try:
        lido = svc.pedir(session, a, conta.conta_id, redator, lambda: agora)
    except uso_ia.LimiteDeUso as e:
        corpo_429 = MuitosPedidosOut(detail=FRASE_LIMITE, espere_s=e.espere_s, espere_texto=uso_ia.espere_texto(e.espere_s))
        return JSONResponse(status_code=429, content=corpo_429.model_dump(), headers={**SEM_CACHE, "Retry-After": str(e.espere_s)})
    if lido is None:
        raise HTTPException(status_code=404, detail="atividade não encontrada")
    response.headers.update(SEM_CACHE)
    return ia_out(lido)


def _periodo(session: Session, atleta_id: int, conta: ContaAtual, corpo: PedidoFeedbackIaIn, response: Response, redator: Redator, agora: datetime):
    """O botão de semana ou quinzena (#822). Só o próprio atleta (quem chama passou por `atleta_da_sessao`). O guardado em dia volta sem chamar o
    provedor e sem gastar o contador; o `429` compartilha o contador de 10 por hora (`uso_ia`, tipo `feedback_ia`) com o treino e deixa a linha
    `sem_feedback` com `limite_de_chamadas` e `tentativas = 0` (uma linha que já existe não muda)."""
    escopo, inicio = corpo.escopo, corpo.periodo_inicio
    fuso = session.scalar(select(Atividade.fuso_min).where(Atividade.atleta_id == atleta_id).order_by(Atividade.inicio.desc(), Atividade.id.desc()).limit(1))
    hoje = hoje_do_atleta(fuso, agora)
    try:
        per.validar_periodo(escopo, inicio, hoje, permitir_fora_da_janela=True)
        if per.estado_do_periodo(escopo, inicio, hoje) != per.FECHADA and not svc_periodo.guardado_em_dia(session, atleta_id, escopo, inicio):
            per.validar_periodo(escopo, inicio, hoje)  # fora das 12 semanas e sem texto guardado em dia: `periodo_invalido`
    except per.ErroDePeriodo as e:
        raise _422(e.tipo, e.msg) from None
    try:
        lido = svc_periodo.pedir(session, atleta_id, escopo, inicio, redator, lambda: agora,
                                 lambda: uso_ia.reservar(session, conta.conta_id, "feedback_ia", agora))
    except uso_ia.LimiteDeUso as e:  # antes da chamada: nada foi ao provedor
        pacote = svc_periodo.pacote_do_periodo(session, atleta_id, escopo, inicio)
        if pacote is not None:
            svc_periodo.gravar_sem_feedback(session, atleta_id, escopo, inicio, pacote, "limite_de_chamadas", agora, tentativas=0)
        corpo_429 = MuitosPedidosOut(detail=FRASE_LIMITE, espere_s=e.espere_s, espere_texto=uso_ia.espere_texto(e.espere_s))
        return JSONResponse(status_code=429, content=corpo_429.model_dump(), headers={**SEM_CACHE, "Retry-After": str(e.espere_s)})
    if lido is None:
        raise _422("periodo_sem_treino", "o período não tem treinos")
    response.headers.update(SEM_CACHE)
    return ia_out(lido)
