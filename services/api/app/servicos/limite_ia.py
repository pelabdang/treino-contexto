"""Limite por hora das chamadas a IA a pedido de uma conta (ADR 0019, item 9), contado na tabela `uso_ia` (sem contador em memoria)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import UsoIa
from app.llm.limites_feedback import USOS_POR_HORA


def espera_s(session: Session, conta_id: int, tipo: str, agora: datetime) -> int | None:
    """Segundos ate liberar mais um uso, ou `None` se pode chamar agora."""
    usos = session.scalars(
        select(UsoIa.ocorrida_em).where(UsoIa.conta_id == conta_id, UsoIa.tipo == tipo, UsoIa.ocorrida_em > agora - timedelta(hours=1))
        .order_by(UsoIa.ocorrida_em.desc()).limit(USOS_POR_HORA)
    ).all()
    if len(usos) < USOS_POR_HORA:
        return None
    antigo = usos[-1] if usos[-1].tzinfo else usos[-1].replace(tzinfo=timezone.utc)  # o SQLite devolve sem fuso
    return max(1, int((antigo + timedelta(hours=1) - agora).total_seconds()) + 1)


def registrar(session: Session, conta_id: int, tipo: str, agora: datetime) -> None:
    """Um uso, com commit: vale mesmo que a chamada falhe depois."""
    session.add(UsoIa(conta_id=conta_id, tipo=tipo, ocorrida_em=agora))
    session.commit()


def espere_texto(espere_s: int) -> str:
    """"Tente de novo em 12 minutos." (minutos para cima; ADR 0004, adendo 25)."""
    minutos = max(1, -(-espere_s // 60))
    return f"Tente de novo em {minutos} {'minuto' if minutos == 1 else 'minutos'}."
