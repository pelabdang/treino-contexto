"""Adaptador do pacote de período: banco -> `EntradaDoPeriodo` de `fatos_periodo@2` (issue #818, P1.6; ADR 0019, item 6).

A função pura `app.explicacao.fatos_periodo.fatos_periodo` não lê o banco. Aqui o atleta, o escopo e a segunda-feira do período viram a entrada
dela **com os serviços de leitura que a API já usa** (período, semana-padrão, linha de base, carga, série); nada é recalculado nem gravado.

- **Quais treinos:** as atividades do atleta (e só dele) cuja **data local** (`fuso.data_local`, com o `fuso_min` da própria atividade, ADR 0003)
  cai no período; `multiesporte_pai` e `troca` não são treino. A semana (1 ou 2) vem da mesma data local; a data nunca sai daqui.
- **Semana-padrão:** a vigente **na segunda** de cada semana (`semana_padrao.vigente_em`); sem vigência ou sem tipo previsto, `None`.
- **Carga:** `carga@2` em pontos (só `calculada` e na versão atual; senão `None`) e `carga_pse@1` em UA (só com check-in).
- **Linha de base:** `linha_base@3` de todos os treinos do período com UMA consulta de histórico (`linha_base_resultados`).
- **Check-in:** só a PSE e os 5 atalhos (colunas escolhidas na consulta). A observação (`texto`) **nunca é lida**; sem check-in, `atalhos = None`.
- **Forma:** a `serie_carga@2` no domingo do período e no domingo anterior ao período (semana: 7 dias antes; quinzena: 14 dias antes).
- **Recuperação (#895, adendo 3 da ADR 0019):** a `recuperacao_dia` lida em UMA consulta (as 28 noites antes da primeira segunda e as 7 ou 14 do
  período, `recuperacao_periodo_banco`) e a `recuperacao_periodo@1`; o pacote leva só estado, `n`, total e `*_texto`. Sem migração.

Quem chama valida o período fechado (`periodo.validar_periodo`) e o acesso (`atleta_visivel`); `professor_id` é uma segunda trava opcional.
Dado de saúde: este módulo não registra nada em log.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.models import Atividade, Atleta, CheckinTreino
from app.explicacao import fatos_periodo as fp
from app.metricas import carga as cg
from app.metricas import carga_pse as cpse
from app.servicos import periodo as per
from app.servicos.carga_leitura import serie_do_atleta
from app.servicos.fuso import data_local
from app.servicos.linha_base_leitura import diferenca_da_metrica, linha_base_resultados
from app.servicos.professor import atletas_do_professor
from app.servicos.recuperacao_periodo_banco import recuperacao_do_periodo
from app.servicos.semana_padrao import vigente_em

# Margem da janela em UTC: o fuso vai de UTC-12 a UTC+14 (ADR 0003); a data local exata é conferida depois, atividade por atividade.
_MARGEM = timedelta(days=2)


class AtletaForaDoAlcance(LookupError):
    """O atleta não é visível ao professor (sem vínculo, sem consentimento ou consentimento retirado). A rota responde o mesmo `404` de atleta inexistente."""


@dataclass(frozen=True)
class _Treino:
    atividade: Atividade
    semana: int


def _validar_chave(escopo: str, inicio: date) -> None:
    per.semanas_do_periodo(escopo, inicio)  # escopo desconhecido (ou `treino`): `alvo_invalido`
    if inicio.weekday() != 0:
        raise per.ErroDePeriodo(per.PERIODO_INVALIDO, "o período deve começar numa segunda-feira")


def _checar_acesso(session: Session, atleta_id: int, professor_id: int | None, agora: datetime | None) -> None:
    if professor_id is None:
        return
    visivel = session.scalars(
        select(Atleta.id).where(Atleta.id == atleta_id, Atleta.id.in_(atletas_do_professor(professor_id, agora or datetime.now(UTC))))
    ).first()
    if visivel is None:
        raise AtletaForaDoAlcance


def _atividades_do_periodo(session: Session, atleta_id: int, escopo: str, inicio: date) -> list[_Treino]:
    """As atividades do atleta com data local no período, em ordem cronológica, cada uma com a semana (1 ou 2)."""
    semanas = per.semanas_do_periodo(escopo, inicio)
    de = datetime.combine(semanas[0].segunda, time.min, tzinfo=UTC) - _MARGEM
    ate = datetime.combine(semanas[-1].domingo, time.max, tzinfo=UTC) + _MARGEM
    candidatas = session.scalars(
        select(Atividade)
        .where(Atividade.atleta_id == atleta_id, Atividade.inicio >= de, Atividade.inicio <= ate)
        .options(selectinload(Atividade.carga), selectinload(Atividade.blocos), selectinload(Atividade.rotulo_transicao))
        .order_by(Atividade.inicio, Atividade.id)
    ).all()
    saida: list[_Treino] = []
    for a in candidatas:
        if cg.ignorada(a.subtipo):
            continue
        semana = per.semana_da_data(data_local(a.inicio, a.fuso_min), escopo, inicio)
        if semana is not None:
            saida.append(_Treino(a, semana))
    return saida


def tem_treino_no_periodo(session: Session, atleta_id: int, escopo: str, periodo_inicio: date,
                          professor_id: int | None = None, agora: datetime | None = None) -> bool:
    """Há ao menos um treino do atleta no período (pela data local de cada atividade)? Daqui saem o `periodo_sem_treino`, o `rascunho_disponivel` e o cartão do atleta."""
    _validar_chave(escopo, periodo_inicio)
    _checar_acesso(session, atleta_id, professor_id, agora)
    return bool(_atividades_do_periodo(session, atleta_id, escopo, periodo_inicio))


# ------------------------------------------------------------------ leituras por treino
def _carga_em_pontos(a: Atividade) -> float | None:
    """`carga@2` calculada; sem linha, linha de versão antiga ou `sem_carga`: `None` (a ausência não vira zero)."""
    c = a.carga
    if c is None or c.versao != cg.VERSAO or c.estado != "calculada":
        return None
    return c.carga


def _checkins(session: Session, ids: list[int]) -> dict[int, tuple[int, list[str]]]:
    """`atividade_id -> (PSE, atalhos marcados)`. Só estas colunas: a observação (`texto`) e a sensação nunca saem do banco."""
    c = CheckinTreino
    linhas = session.execute(
        select(c.atividade_id, c.pse, c.dor, c.cansaco, c.sono_ruim, c.calor, c.trabalho_estresse).where(c.atividade_id.in_(ids))
    ).all()
    return {i: (pse, [nome for nome, marcado in zip(fp.ATALHOS, (dor, cansaco, sono_ruim, calor, trabalho), strict=True) if marcado])
            for i, pse, dor, cansaco, sono_ruim, calor, trabalho in linhas}


def _plano(session: Session, atleta_id: int, segunda: date) -> list[str] | None:
    """Os tipos previstos da semana-padrão vigente na segunda, um por item e na ordem dos dias; `None` sem vigência ou sem tipo previsto."""
    vigencia = vigente_em(session, atleta_id, segunda)
    if vigencia is None:
        return None
    tipos = [i.tipo_treino for i in sorted(vigencia.itens, key=lambda i: (i.dia_semana, i.id)) if i.tipo_treino]
    return tipos or None


def _forma(session: Session, atleta_id: int, periodo: per.Periodo) -> fp.FormaDoPeriodo:
    """CTL, ATL e TSB no domingo do período; o anterior é o domingo anterior ao período. Dia `aprendendo` não tem número (`poucos_dias`)."""
    dias = {d.dia: d for d in serie_do_atleta(session, atleta_id, ate=periodo.fim).serie.dias}
    domingo = dias.get(periodo.fim)
    if domingo is None:
        return fp.FormaDoPeriodo("sem_serie")
    if domingo.aprendendo:
        return fp.FormaDoPeriodo("poucos_dias")
    anterior = dias.get(periodo.inicio - timedelta(days=1))
    dia = lambda d: fp.DiaDaForma(d.ctl, d.atl, d.tsb)  # noqa: E731
    return fp.FormaDoPeriodo("ok", dia(domingo), None if anterior is None or anterior.aprendendo else dia(anterior))


def entrada_do_periodo(session: Session, atleta_id: int, escopo: str, periodo_inicio: date,
                       professor_id: int | None = None, agora: datetime | None = None) -> fp.EntradaDoPeriodo:
    """A entrada de `fatos_periodo` para o atleta, o escopo (`semana` ou `quinzena`) e a segunda-feira do período.

    `ErroDePeriodo` para escopo desconhecido ou chave que não é segunda. Com `professor_id`, `AtletaForaDoAlcance` se o atleta não é dele.
    Período sem treino devolve a entrada com `treinos` vazio (a função pura responde `None`)."""
    _validar_chave(escopo, periodo_inicio)
    _checar_acesso(session, atleta_id, professor_id, agora)
    periodo = per.Periodo(escopo, periodo_inicio)
    treinos = _atividades_do_periodo(session, atleta_id, escopo, periodo_inicio)
    planos = [_plano(session, atleta_id, s.segunda) for s in periodo.semanas]
    if not treinos:
        return fp.EntradaDoPeriodo(escopo, [], planos)
    atividades = [t.atividade for t in treinos]
    checkins = _checkins(session, [a.id for a in atividades])
    linhas_base = linha_base_resultados(session, atividades)
    saida: list[fp.TreinoDoPeriodo] = []
    for t in treinos:
        a = t.atividade
        pse, atalhos = checkins.get(a.id, (None, None))
        ua = cpse.carga_pse(pse, a.duracao_s, a.subtipo)
        medidas = [fp.MedidaNormal(m.estado, diferenca_da_metrica(m)) for m in linhas_base[a.id].metricas]
        saida.append(fp.TreinoDoPeriodo(
            semana=t.semana, modalidade=a.modalidade, duracao_s=a.duracao_s, distancia_m=a.distancia_m, tipo=a.tipo_treino,
            carga=_carga_em_pontos(a), carga_pse=ua.valor if ua is not None and ua.estado == cpse.CALCULADA else None,
            atalhos=atalhos, medidas=medidas))
    return fp.EntradaDoPeriodo(escopo, saida, planos, _forma(session, atleta_id, periodo),
                              recuperacao_do_periodo(session, atleta_id, escopo, periodo_inicio))


def fatos_do_periodo(session: Session, atleta_id: int, escopo: str, periodo_inicio: date,
                     professor_id: int | None = None, agora: datetime | None = None) -> dict[str, Any] | None:
    """O pacote `fatos_periodo@2` do atleta no período, ou `None` quando o período não tem treino (não há resumo)."""
    return fp.fatos_periodo(entrada_do_periodo(session, atleta_id, escopo, periodo_inicio, professor_id, agora))


VERSAO = fp.VERSAO
