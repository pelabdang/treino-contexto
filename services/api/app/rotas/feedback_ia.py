"""`POST /atletas/{atleta_id}/feedback-ia`: o botão "Gerar feedback da IA" (issue #755; adendo 25 da ADR 0004; ADR 0019, itens 2 e 9).

Só o atleta da sessão (`atleta_da_sessao`); o professor não tem este botão. Por enquanto o alvo é um treino; semana e quinzena entram com
a #756. Texto da IA é dado de saúde: `Cache-Control: no-store`, o 422 não repete o enviado, o 500 tem texto fixo e nada vai a log.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.autenticacao import ContaAtual, conta_liberada
from app.db.models import Atividade
from app.db.session import get_session
from app.llm.camada import Redator, criar_redator
from app.rotas.checkin import RotaCheckin
from app.rotas.evolucao import Erro
from app.rotas.feedback_leituras import ia_out
from app.rotas.feedback_objetos import FeedbackIaOut
from app.servicos import feedback_ia as svc
from app.servicos import uso_ia
from app.servicos.checkin import elegivel

SEM_CACHE = {"Cache-Control": "no-store"}
FRASE_LIMITE = f"Você fez {uso_ia.USOS_POR_HORA} pedidos à IA na última hora."


class RotaFeedbackIa(RotaCheckin):
    MSG_500 = "erro ao processar o feedback"
    LOG_500 = "feedback-ia"


router = APIRouter(prefix="/atletas/{atleta_id}", tags=["feedback da IA"], route_class=RotaFeedbackIa)


class PedidoFeedbackIaIn(BaseModel):
    """O alvo do botao (adendo 25). So treino nesta versao."""

    escopo: Literal["treino"]
    atividade_id: int | None = None
    periodo_inicio: str | None = None  # so para periodo (#756): num treino, e alvo misturado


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
        422: {"description": "`alvo_invalido` ou `atividade_sem_feedback_ia` (multiesporte_pai e troca). Nunca repete o enviado"},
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
    if corpo.atividade_id is None or corpo.periodo_inicio is not None:
        raise _422("alvo_invalido", "alvo inválido")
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
