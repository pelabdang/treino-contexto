"""Leitura da carga (issue #142; ADR 0010, itens 5 a 7).

Nao calcula carga por atividade: le o que `app.servicos.carga` gravou em `carga_atividade`. A serie (CTL, ATL, TSB)
e calculada na leitura por `app.metricas.serie_carga.calcular_serie`, com o dia local da ADR 0003 feito aqui.
Nada de saude sai daqui: limiar, zonas, recordes e carga do Garmin ficam no banco.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Atividade, CargaAtividade
from app.metricas import carga as cg
from app.metricas import serie_carga as sc
from app.servicos.fuso import FUSO_PADRAO, data_local


@dataclass(frozen=True)
class CargaLida:
    estado: str  # calculada | sem_carga | pendente
    carga: float | None
    metodo: str | None
    motivo: str | None
    cobertura_pct: float | None
    versao: str | None  # None em pendente


@dataclass(frozen=True)
class SerieLida:
    serie: sc.SerieCarga
    pendentes: int  # elegiveis sem linha em carga_atividade ou com linha de versao antiga (o comando precisa rodar)
    atividades_importadas: int
    hoje: date | None = None  # o "hoje" do atleta (fuso da atividade mais recente) usado para o fim da serie


def carga_da_atividade(session: Session, a: Atividade) -> CargaLida | None:
    """None: atividade ignorada (`multiesporte_pai`, `troca`). Elegivel sem linha, ou com linha de versao antiga
    (desatualizada ate o worker rodar), e `pendente`."""
    if cg.ignorada(a.subtipo):
        return None
    c = session.scalar(select(CargaAtividade).where(CargaAtividade.atividade_id == a.id))
    if c is None or c.versao != cg.VERSAO:
        return CargaLida("pendente", None, None, None, None, None)
    return CargaLida(c.estado, c.carga, c.metodo, c.motivo, c.cobertura_pct, c.versao)


def hoje_do_atleta(fuso_min_da_mais_recente: int | None, agora: datetime | None = None) -> date:
    """O dia de hoje no fuso do atleta: o `fuso_min` da atividade mais recente; sem ele, America/Sao_Paulo. O relogio e injetavel."""
    agora = agora or datetime.now(timezone.utc)
    if fuso_min_da_mais_recente is None:
        return agora.astimezone(FUSO_PADRAO).date()
    return (agora.astimezone(timezone.utc) + timedelta(minutes=fuso_min_da_mais_recente)).date()


def serie_do_atleta(session: Session, atleta_id: int, agora: datetime | None = None, estender: bool = True,
                    ate: date | None = None) -> SerieLida:
    """A serie vai do primeiro dia com carga ate `max(ONTEM, ultimo dia com atividade)` (`serie_carga@2`): hoje ainda nao acabou.
    `estender=False` (a forma do dia de UMA atividade) mantem o fim no ultimo dia com atividade: um treino ainda `pendente` no fim nao ganha
    numeros de dias sem a carga dele. `ate` fixa o ultimo dia da serie (o domingo de um periodo fechado, #818), sem depender do relogio."""
    q = (
        select(Atividade.inicio, Atividade.fuso_min, Atividade.subtipo, CargaAtividade.estado, CargaAtividade.carga,
               CargaAtividade.motivo, CargaAtividade.versao)
        .outerjoin(CargaAtividade, CargaAtividade.atividade_id == Atividade.id)
        .where(Atividade.atleta_id == atleta_id)
    )
    entradas: list[sc.AtividadeCarga] = []
    ignoradas = pendentes = total = 0
    mais_recente: tuple[datetime, int | None] | None = None
    for inicio, fuso_min, subtipo, estado, carga, motivo, versao in session.execute(q):
        total += 1
        if mais_recente is None or inicio > mais_recente[0]:
            mais_recente = (inicio, fuso_min)
        if cg.ignorada(subtipo):
            ignoradas += 1
        elif estado is None or versao != cg.VERSAO:
            pendentes += 1
        else:
            dia = data_local(inicio, fuso_min)
            entradas.append(sc.AtividadeCarga(dia, carga) if estado == "calculada" else sc.AtividadeCarga(dia, motivo=motivo))
    hoje = hoje_do_atleta(None if mais_recente is None else mais_recente[1], agora)
    if ate is None and estender:
        ate = hoje - timedelta(days=1)
    return SerieLida(sc.calcular_serie(entradas, ignoradas, ate=ate), pendentes, total, hoje)
