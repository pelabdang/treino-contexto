"""Os resumos do atleta: a lista, o `resumo_novo` e o "visto" (#824; adendo 25 da ADR 0004, "Resumos do atleta"; ADR 0019, item 6).

Só lê, menos `marcar_visto` (a linha de `resumo_visto`). O "hoje" e o relógio entram como argumento (fuso do atleta, ADR 0003). Sem migração: as
tabelas são as da `0023` (`feedback_professor`, `feedback_ia_periodo`, `resumo_visto`). Dado de saúde: nada em log; este módulo só devolve códigos e datas.

- **`itens`:** períodos com texto de professor (de qualquer professor, inclusive desconectado) ou com pedido à IA (qualquer linha de
  `feedback_ia_periodo`, também `sem_feedback`), do que termina mais tarde ao mais antigo (empate: quinzena antes). Período em curso e chave
  fora da segunda não entram. Fora das 12 semanas só fica o que tem texto de professor ou texto da IA em dia: já não há como tentar de novo.
- **`resumo_novo`:** (a) período com texto de professor enviado ou editado depois do `visto_em` dele, ou nunca aberto; (b) a última semana
  fechada com treino nunca aberta. Vence o que termina mais tarde; empate, a quinzena. Sem o nome do professor (Lia, #867).
- **Existe** (`GET` de um período e `PUT .../visto`): o que está em `itens`, ou período fechado dentro da janela com treino.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import FeedbackIaPeriodo, FeedbackProfessor, ResumoVisto
from app.servicos import periodo as per
from app.servicos.fatos_periodo_banco import fatos_do_periodo, tem_treino_no_periodo
from app.servicos.feedback_ia_periodo import do_atleta_periodo


@dataclass(frozen=True)
class Resumo:
    escopo: str
    inicio: date
    do_professor: bool

    @property
    def fim(self) -> date:
        return per.semanas_do_periodo(self.escopo, self.inicio)[-1].domingo


def _utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)  # o SQLite devolve sem fuso


def _ordem(r: Resumo) -> tuple[date, bool]:
    """Maior primeiro: termina mais tarde; no empate, a quinzena."""
    return r.fim, r.escopo == per.QUINZENA


def _textos_do_professor(session: Session, atleta_id: int) -> dict[tuple[str, date], datetime]:
    """`(escopo, periodo_inicio) -> o instante do último envio ou edição`, de todos os professores."""
    saida: dict[tuple[str, date], datetime] = {}
    linhas = session.execute(select(FeedbackProfessor.escopo, FeedbackProfessor.periodo_inicio, FeedbackProfessor.enviado_em,
                                    FeedbackProfessor.editado_em).where(FeedbackProfessor.atleta_id == atleta_id,
                                                                        FeedbackProfessor.periodo_inicio.is_not(None)))
    for escopo, inicio, enviado, editado in linhas:
        quando = max(_utc(enviado), _utc(editado)) if editado is not None else _utc(enviado)
        chave = (escopo, inicio)
        saida[chave] = max(saida[chave], quando) if chave in saida else quando
    return saida


def _pedidos_a_ia(session: Session, atleta_id: int) -> set[tuple[str, date]]:
    """Os períodos em que o atleta pediu a IA, com qualquer resultado (inclusive `sem_feedback`)."""
    return {(e, i) for e, i in session.execute(select(FeedbackIaPeriodo.escopo, FeedbackIaPeriodo.periodo_inicio)
                                               .where(FeedbackIaPeriodo.atleta_id == atleta_id))}


def _ia_em_dia(session: Session, atleta_id: int, escopo: str, inicio: date) -> bool:
    pacote = fatos_do_periodo(session, atleta_id, escopo, inicio)
    lido = do_atleta_periodo(session, atleta_id, escopo, inicio, pacote)
    return lido is not None and lido.estado == "pronto"


def _entra(session: Session, atleta_id: int, escopo: str, inicio: date, hoje: date, prof: bool, pediu: bool) -> bool:
    estado = per.estado_do_periodo(escopo, inicio, hoje)
    if estado == per.FECHADA:
        return prof or pediu
    if estado == per.FORA_DA_JANELA:
        return prof or (pediu and _ia_em_dia(session, atleta_id, escopo, inicio))
    return False  # em curso ou chave fora da segunda


def itens(session: Session, atleta_id: int, hoje: date) -> list[Resumo]:
    professor = _textos_do_professor(session, atleta_id)
    pedidos = _pedidos_a_ia(session, atleta_id)
    saida = [Resumo(e, i, (e, i) in professor) for e, i in sorted(professor.keys() | pedidos)
             if _entra(session, atleta_id, e, i, hoje, (e, i) in professor, (e, i) in pedidos)]
    return sorted(saida, key=_ordem, reverse=True)


def resumo_novo(session: Session, atleta_id: int, hoje: date, lista: list[Resumo]) -> Resumo | None:
    vistos = {(e, i): _utc(v) for e, i, v in session.execute(
        select(ResumoVisto.escopo, ResumoVisto.periodo_inicio, ResumoVisto.visto_em).where(ResumoVisto.atleta_id == atleta_id))}
    professor = _textos_do_professor(session, atleta_id)
    candidatos = [r for r in lista if r.do_professor
                  and ((r.escopo, r.inicio) not in vistos or professor[(r.escopo, r.inicio)] > vistos[(r.escopo, r.inicio)])]
    ultima = per.ultimo_periodo_fechado(per.SEMANA, hoje)
    if (ultima is not None and (per.SEMANA, ultima.inicio) not in vistos
            and tem_treino_no_periodo(session, atleta_id, per.SEMANA, ultima.inicio)):
        candidatos.append(next((r for r in lista if (r.escopo, r.inicio) == (per.SEMANA, ultima.inicio)),
                               Resumo(per.SEMANA, ultima.inicio, False)))
    return max(candidatos, key=_ordem, default=None)


def existe(session: Session, atleta_id: int, escopo: str, inicio: date, hoje: date) -> bool:
    """O período tem resumo para o atleta: está em `itens`, ou é fechado, dentro da janela, e tem treino."""
    estado = per.estado_do_periodo(escopo, inicio, hoje)
    if estado not in (per.FECHADA, per.FORA_DA_JANELA):
        return False
    prof = (escopo, inicio) in _textos_do_professor(session, atleta_id)
    pediu = (escopo, inicio) in _pedidos_a_ia(session, atleta_id)
    if _entra(session, atleta_id, escopo, inicio, hoje, prof, pediu):
        return True
    return estado == per.FECHADA and tem_treino_no_periodo(session, atleta_id, escopo, inicio)


def marcar_visto(session: Session, atleta_id: int, escopo: str, inicio: date, agora: datetime) -> None:
    """Grava ou atualiza o `visto_em` do período e faz commit. Duas gravações ao mesmo tempo: a segunda atualiza a linha da primeira."""
    for _ in range(2):
        linha = session.scalars(select(ResumoVisto).where(ResumoVisto.atleta_id == atleta_id, ResumoVisto.escopo == escopo,
                                                          ResumoVisto.periodo_inicio == inicio)).first()
        if linha is None:
            session.add(ResumoVisto(atleta_id=atleta_id, escopo=escopo, periodo_inicio=inicio, visto_em=agora))
        else:
            linha.visto_em = agora
        try:
            session.commit()
            return
        except IntegrityError:
            session.rollback()
    raise RuntimeError("visto")
