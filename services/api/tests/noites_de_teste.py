"""Noites SINTÉTICAS na `recuperacao_dia` para os testes do pacote de período (issue #895). Nenhum dado real.

Os números são os do adendo 3 da ADR 0019 (exemplos 1 a 4), calculados à mão em docs/metricas/recuperacao-periodo.md: normal de 14 noites
de sono (mediana 435 min), de VFC (mediana 48 ms) e de FC de repouso (mediana 52 bpm). Tudo em data local de acordar.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, date, datetime, timedelta

from app.servicos import recuperacao_banco as rb
from sqlalchemy.orm import Session

VERSAO_LEITURA = "recuperacao_leitura@1"
CHEGOU = datetime(2030, 1, 1, 12, 0, tzinfo=UTC)

SONO_MIN = [400, 410, 420, 420, 425, 430, 435, 435, 440, 440, 445, 450, 460, 470]  # normal: mediana 435, desvio 21,75 min
VFC = [44, 45, 46, 46, 47, 47, 48, 48, 48, 49, 49, 50, 51, 52]  # normal: mediana 48, MAD 1,5, desvio 2,4
FC = [50, 50, 51, 51, 52, 52, 52, 52, 53, 53, 54, 54, 55, 56]  # normal: mediana 52, MAD 1, desvio 2,6

# Períodos do adendo (semana de 7 noites): sono dentro (exemplo 1), VFC abaixo (3) e FC de repouso acima (4)
SONO_DENTRO = [400, 415, 420, 425, 430, 445]
VFC_ABAIXO = [41, 43, 43, 44, 45]
FC_ACIMA = [58, 58, 59, 60, 60, 61]


def gravar(session: Session, atleta_id: int, dia: date, sono_min: float | None = None, vfc: float | None = None, fc: int | None = None,
           chegou: datetime = CHEGOU) -> None:
    """Uma noite (data de acordar `dia`); `sono_min` em minutos vira `sono_s`. Faz o commit."""
    rb.gravar_noite(session, atleta_id, dia, None if sono_min is None else int(sono_min * 60), vfc, fc, VERSAO_LEITURA, chegou)
    session.commit()


def normal(session: Session, atleta_id: int, segunda: date, sono: Sequence[float] = SONO_MIN, vfc: Sequence[float] = VFC,
           fc: Sequence[int] = FC, chegou: datetime = CHEGOU) -> None:
    """O normal: uma noite por valor, terminando na véspera da `segunda` (a mais antiga primeiro). Listas com até 28 valores."""
    n = max(len(sono), len(vfc), len(fc))
    for i in range(n):
        dia = segunda - timedelta(days=n - i)
        rb.gravar_noite(session, atleta_id, dia, int(sono[i] * 60) if i < len(sono) else None, vfc[i] if i < len(vfc) else None,
                        fc[i] if i < len(fc) else None, VERSAO_LEITURA, chegou)
    session.commit()


def periodo(session: Session, atleta_id: int, segunda: date, sono: Sequence[float | None] = (), vfc: Sequence[float | None] = (),
            fc: Sequence[int | None] = (), chegou: datetime = CHEGOU) -> None:
    """As noites do período: o valor `i` de cada lista é a noite `segunda + i` (`None` = noite sem a medida)."""
    for i in range(max(len(sono), len(vfc), len(fc))):
        pega = lambda lista: lista[i] if i < len(lista) else None  # noqa: E731
        s = pega(sono)
        rb.gravar_noite(session, atleta_id, segunda + timedelta(days=i), None if s is None else int(s * 60), pega(vfc), pega(fc),
                        VERSAO_LEITURA, chegou)
    session.commit()
