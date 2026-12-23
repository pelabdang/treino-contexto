"""Preenche `feedback_professor` e `feedback_ia` nas leituras de treino (#755; adendo 25 da ADR 0004).

Os modelos e o formato de cada texto do professor ficam em `rotas/feedback_objetos.py` (o mesmo da tela de escrever, #754). Aqui: quem vê o quê
na leitura do atleta, na ficha do professor, na caixa do dia e na resposta do botão. Só lê. Quem chama já passou por `atleta_da_sessao` ou
`atleta_visivel`. Dado de saúde: nada em log.
"""

from __future__ import annotations

from dataclasses import asdict
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Atividade, FeedbackProfessor, Professor
from app.rotas.feedback_objetos import FeedbackIaOut, FeedbackProfessorOut, item_do_professor
from app.servicos import feedback_ia


def textos_do_professor(session: Session, atleta_id: int, atividade_id: int, professor_id: int | None = None) -> list[FeedbackProfessorOut]:
    """Os textos do treino, o `enviado_em` mais recente primeiro (editar não muda a ordem).

    `professor_id=None`: leitura do atleta, todos os professores (inclusive desconectados). Com ele: leitura do professor, **só o dele**.
    """
    q = (select(FeedbackProfessor, Professor.nome).join(Professor, Professor.id == FeedbackProfessor.professor_id)
         .where(FeedbackProfessor.atleta_id == atleta_id, FeedbackProfessor.atividade_id == atividade_id)
         .order_by(FeedbackProfessor.enviado_em.desc(), FeedbackProfessor.id.desc()))
    if professor_id is not None:
        q = q.where(FeedbackProfessor.professor_id == professor_id)
    linhas = session.execute(q).all()
    if not linhas:
        return []
    # o fuso do aluno e o de `hoje_do_atleta`: o da atividade mais recente dele
    fuso_min = session.scalar(select(Atividade.fuso_min).where(Atividade.atleta_id == atleta_id)
                              .order_by(Atividade.inicio.desc(), Atividade.id.desc()).limit(1))
    return [item_do_professor(f, nome, fuso_min, para_o_autor=professor_id is not None) for f, nome in linhas]


def ia_out(lido: feedback_ia.FeedbackIa | None) -> FeedbackIaOut | None:
    return None if lido is None else FeedbackIaOut(**asdict(lido))


def do_atleta(session: Session, a: Atividade) -> dict:
    """Os dois campos na leitura do atleta (`**` no corpo da atividade)."""
    return {"feedback_professor": textos_do_professor(session, a.atleta_id, a.id), "feedback_ia": ia_out(feedback_ia.do_atleta(session, a))}


def do_professor(session: Session, a: Atividade, professor_id: int) -> dict:
    """Os dois campos na leitura do professor: só o texto dele, e o da IA que o aluno já pediu (em dia)."""
    return {"feedback_professor": textos_do_professor(session, a.atleta_id, a.id, professor_id),
            "feedback_ia": ia_out(feedback_ia.do_professor(session, a))}


def textos_do_periodo(session: Session, atleta_id: int, escopo: str, periodo_inicio: date) -> list[FeedbackProfessorOut]:
    """Os textos de semana ou quinzena, na leitura do atleta (#824): todos os professores que escreveram, inclusive os desconectados, o
    `enviado_em` mais recente primeiro (editar não muda a ordem)."""
    linhas = session.execute(
        select(FeedbackProfessor, Professor.nome).join(Professor, Professor.id == FeedbackProfessor.professor_id)
        .where(FeedbackProfessor.atleta_id == atleta_id, FeedbackProfessor.escopo == escopo, FeedbackProfessor.periodo_inicio == periodo_inicio)
        .order_by(FeedbackProfessor.enviado_em.desc(), FeedbackProfessor.id.desc())).all()
    if not linhas:
        return []
    fuso_min = session.scalar(select(Atividade.fuso_min).where(Atividade.atleta_id == atleta_id)
                              .order_by(Atividade.inicio.desc(), Atividade.id.desc()).limit(1))
    return [item_do_professor(f, nome, fuso_min, para_o_autor=False) for f, nome in linhas]
