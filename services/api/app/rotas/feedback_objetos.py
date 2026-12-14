"""Os dois objetos de feedback do contrato (ADR 0004, adendo 25, "Dois objetos, um formato so"), para toda rota que os devolva.

`origem_texto` aqui e CODIGO (`professor`, `ia`), nao frase.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Literal

from pydantic import BaseModel

from app.db.models import FeedbackProfessor
from app.servicos.fuso import FUSO_PADRAO


class FeedbackProfessorOut(BaseModel):
    texto: str  # como o professor escreveu; nunca reescrito
    origem_texto: Literal["professor"] = "professor"
    autor_texto: str  # "Carlos Exemplo · 25/11" (nome e data do envio original)
    enviado_texto: str | None = None  # "Você enviou este feedback em 25/11."; so na leitura do professor autor
    editado_texto: str | None = None  # "editado em 27/11"; so se o texto mudou depois de enviado
    enviado_em: datetime  # UTC; o app nao formata nem ordena por ele


class FeedbackIaOut(BaseModel):
    estado: Literal["nao_pedido", "pronto", "desatualizado", "indisponivel"]
    texto: str | None = None  # so em `pronto`
    origem_texto: Literal["ia"] | None = None  # a marca "da IA", em `pronto`
    rodape_texto: str | None = None
    mensagem: str | None = None  # so em `indisponivel`
    motivo: str | None = None  # so em `indisponivel`; o app nao o mostra


def _utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)  # o SQLite devolve sem fuso


def _dia_mes(dt: datetime, fuso_min: int | None) -> str:
    """A data no fuso do aluno (ADR 0003): o `fuso_min` dado ou America/Sao_Paulo, como em `hoje_do_atleta`."""
    local = _utc(dt).astimezone(FUSO_PADRAO) if fuso_min is None else _utc(dt) + timedelta(minutes=fuso_min)
    return f"{local:%d/%m}"


def item_do_professor(f: FeedbackProfessor, nome_professor: str, fuso_min: int | None, para_o_autor: bool) -> FeedbackProfessorOut:
    dia = _dia_mes(f.enviado_em, fuso_min)
    return FeedbackProfessorOut(
        texto=f.texto, autor_texto=f"{nome_professor} · {dia}",
        enviado_texto=f"Você enviou este feedback em {dia}." if para_o_autor else None,
        editado_texto=None if f.editado_em is None else f"editado em {_dia_mes(f.editado_em, fuso_min)}",
        enviado_em=_utc(f.enviado_em))
