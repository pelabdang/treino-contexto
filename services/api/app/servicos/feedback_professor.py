"""Feedback de treino escrito pelo professor: enviar, editar, apagar e ler (#754, ADR 0019, itens 1 e 8).

So existe linha de texto ENVIADO. Um por professor, aluno e treino: o `PUT` substitui; `enviado_em` nao muda (ordem dos exemplos) e
`editado_em` so quando o texto muda. Quem chama ja conferiu o vinculo (`atleta_visivel`) e que a atividade e do aluno.
Dado de saude do aluno: o texto nunca vai a log nem a mensagem de erro.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import FeedbackProfessor


def normalizar(texto: str) -> str:
    """Pontas aparadas e a quebra de linha como 1 caractere (ADR 0004, adendo 25). O NUL sai: o Postgres nao o guarda."""
    return texto.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "").strip()


def do_professor(session: Session, professor_id: int, atleta_id: int, atividade_id: int) -> FeedbackProfessor | None:
    return session.scalars(select(FeedbackProfessor).where(
        FeedbackProfessor.professor_id == professor_id, FeedbackProfessor.atleta_id == atleta_id,
        FeedbackProfessor.atividade_id == atividade_id)).first()


def _editar(f: FeedbackProfessor, texto: str, agora: datetime) -> None:
    if f.texto != texto:
        f.texto, f.editado_em, f.atualizado_em = texto, agora, agora


def enviar(session: Session, professor_id: int, atleta_id: int, atividade_id: int, texto: str, agora: datetime) -> FeedbackProfessor:
    """Grava o primeiro envio ou edita o que existe, e faz commit. `texto` ja normalizado e dentro do teto."""
    f = do_professor(session, professor_id, atleta_id, atividade_id)
    if f is None:
        f = FeedbackProfessor(professor_id=professor_id, atleta_id=atleta_id, escopo="treino", atividade_id=atividade_id, texto=texto,
                              enviado_em=agora, atualizado_em=agora)
        session.add(f)
        try:
            session.commit()
            return f
        except IntegrityError:  # dois envios ao mesmo tempo: o outro criou a linha
            session.rollback()
            f = do_professor(session, professor_id, atleta_id, atividade_id)
            if f is None:
                raise
    _editar(f, texto, agora)
    session.commit()
    return f


def apagar(session: Session, professor_id: int, atleta_id: int, atividade_id: int) -> int:
    """Apaga o texto do professor (o aluno deixa de ver); devolve quantas linhas sairam."""
    n = session.execute(delete(FeedbackProfessor).where(
        FeedbackProfessor.professor_id == professor_id, FeedbackProfessor.atleta_id == atleta_id,
        FeedbackProfessor.atividade_id == atividade_id)).rowcount
    session.commit()
    return n
