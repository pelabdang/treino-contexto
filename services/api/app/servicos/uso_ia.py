"""Limite por hora das chamadas à IA a pedido de uma conta (`uso_ia`; ADR 0019, itens 8 e 9; adendo 25 da ADR 0004).

Conta um uso por toque que vai chamar o provedor, sem texto nem pacote, e sem contador em memória (vale com várias instâncias). Serve ao
"Gerar feedback da IA" (`feedback_ia`, por atleta) e ao rascunho do professor (`rascunho`). O teto por hora fica em `llm/limites_feedback.py`.
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Conta, UsoIa
from app.llm.limites_feedback import USOS_POR_HORA

JANELA = timedelta(hours=1)


class LimiteDeUso(Exception):
    """Já foram `USOS_POR_HORA` chamadas na última hora; `espere_s` até liberar uma."""

    def __init__(self, espere_s: int) -> None:
        super().__init__()
        self.espere_s = espere_s


def espere_texto(espere_s: int) -> str:
    """"Tente de novo em 12 minutos." (minutos para cima; "1 minuto" no singular; adendo 25)."""
    minutos = max(1, math.ceil(espere_s / 60))
    return f"Tente de novo em {minutos} {'minuto' if minutos == 1 else 'minutos'}."


def reservar(session: Session, conta_id: int, tipo: str, agora: datetime) -> None:
    """Registra o uso ANTES da chamada e faz commit, ou levanta `LimiteDeUso`. A linha da conta é travada (Postgres) para dois toques
    simultâneos não passarem do limite; o commit solta a trava antes de o provedor ser chamado."""
    session.execute(select(Conta.id).where(Conta.id == conta_id).with_for_update())
    horas = session.scalars(select(UsoIa.ocorrida_em).where(UsoIa.conta_id == conta_id, UsoIa.tipo == tipo, UsoIa.ocorrida_em > agora - JANELA)
                            .order_by(UsoIa.ocorrida_em.desc()).limit(USOS_POR_HORA)).all()
    if len(horas) >= USOS_POR_HORA:
        mais_antiga = horas[-1] if horas[-1].tzinfo else horas[-1].replace(tzinfo=timezone.utc)  # o SQLite devolve sem fuso
        session.commit()
        raise LimiteDeUso(max(1, math.ceil((mais_antiga + JANELA - agora).total_seconds())))
    session.add(UsoIa(conta_id=conta_id, tipo=tipo, ocorrida_em=agora))
    session.commit()
