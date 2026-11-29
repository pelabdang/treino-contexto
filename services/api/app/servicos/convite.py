"""Convites do professor (ADR 0018, itens 1, 5 e 8; issue #659): gerar, listar e cancelar.

O codigo tem 8 caracteres de um alfabeto de 31 simbolos (sem 0, O, 1, I, L), vale 48 h e liga um atleta so. No banco fica apenas o
SHA-256 do codigo normalizado (sem pepper). O codigo em claro existe so no retorno de `criar` e nunca vai a log, a erro nem a URL.
O estado (`aberto`, `usado`, `cancelado`, `vencido`) e derivado das colunas, nunca guardado.
A etiqueta so existe enquanto o convite esta aberto: ao cancelar e apagada, e a lista nao a devolve de convite que nao esta aberto.
"""

from __future__ import annotations

import hashlib
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Convite
from app.servicos.fuso import FUSO_PADRAO

ALFABETO = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"  # 31 simbolos: sem 0, O, 1, I e L
TAMANHO = 8
VALIDADE = timedelta(hours=48)
MAX_ABERTOS = 20
MAX_POR_HORA = 10
JANELA_CRIACAO = timedelta(hours=1)
ETIQUETA_MAX = 40


class LimiteDeConvitesAbertos(Exception):
    """Ja ha 20 convites abertos: o professor cancela um (409)."""


class LimiteDeCriacaoPorHora(Exception):
    """10 convites criados na ultima hora (429)."""

    def __init__(self, espere_s: int) -> None:
        super().__init__("limite por hora")
        self.espere_s = espere_s


class ConviteInexistente(Exception):
    """Convite inexistente ou de outro professor: o mesmo 404."""


class ConviteNaoAberto(Exception):
    """So convite aberto se cancela (409)."""


@dataclass(frozen=True)
class ConviteCriado:
    convite_id: int
    codigo: str  # so aqui
    expira_em: datetime
    expira_texto: str


@dataclass(frozen=True)
class ConviteListado:
    convite_id: int
    estado: str
    criado_em: datetime
    expira_em: datetime
    etiqueta: str | None
    expira_texto: str | None


def normalizar(codigo: str) -> str:
    """Ignora hifen e espaco e poe em maiusculas. Nao corrige 0 em O: o que o alfabeto nao emite nao vale."""
    return "".join(c for c in codigo if c not in "- \t").upper()


def hash_do_codigo(codigo: str) -> str:
    """SHA-256 (hex) do codigo normalizado, sem pepper (ADR 0018, decisao 9). A #660 usa a mesma funcao para o aceite."""
    return hashlib.sha256(normalizar(codigo).encode("utf-8")).hexdigest()


def gerar_codigo() -> str:
    return "".join(secrets.choice(ALFABETO) for _ in range(TAMANHO))


def formatar_codigo(codigo: str) -> str:
    """XXXX-XXXX, como o app mostra."""
    return f"{codigo[:4]}-{codigo[4:]}"


def com_fuso(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt


def expira_texto(expira_em: datetime, estado: str = "aberto") -> str | None:
    """Texto pronto da validade, no horario de Sao Paulo ("Vale até 30/11, 14:20"); o app so mostra. Convite usado ou cancelado: `None`."""
    if estado not in ("aberto", "vencido"):
        return None
    quando = com_fuso(expira_em).astimezone(FUSO_PADRAO).strftime("%d/%m, %H:%M")
    return f"{'Vale até' if estado == 'aberto' else 'Venceu em'} {quando}"


def estado_de(c: Convite, agora: datetime) -> str:
    if c.cancelado_em is not None:
        return "cancelado"
    if c.usado_em is not None:
        return "usado"
    if com_fuso(c.expira_em) <= agora:
        return "vencido"
    return "aberto"


def criar(session: Session, professor_id: int, etiqueta: str | None, agora: datetime) -> ConviteCriado:
    """Cria o convite (sem commit). 409 com 20 abertos; 429 com 10 criados na ultima hora."""
    if agora.tzinfo is None:
        raise ValueError("agora precisa ter fuso (UTC)")
    abertos = session.scalar(
        select(func.count()).select_from(Convite).where(
            Convite.professor_id == professor_id, Convite.cancelado_em.is_(None), Convite.usado_em.is_(None), Convite.expira_em > agora
        )
    ) or 0
    if abertos >= MAX_ABERTOS:
        raise LimiteDeConvitesAbertos()
    recentes = list(session.scalars(
        select(Convite.criado_em).where(Convite.professor_id == professor_id, Convite.criado_em > agora - JANELA_CRIACAO).order_by(Convite.criado_em)
    ))
    if len(recentes) >= MAX_POR_HORA:
        espera = int((com_fuso(recentes[0]) + JANELA_CRIACAO - agora).total_seconds()) + 1  # libera quando o mais antigo sai da janela
        raise LimiteDeCriacaoPorHora(max(1, espera))
    texto = (etiqueta or "").strip() or None
    while True:  # colisao de hash e praticamente impossivel; a restricao unica e a ultima palavra
        codigo = gerar_codigo()
        h = hash_do_codigo(codigo)
        if session.scalar(select(Convite.id).where(Convite.codigo_hash == h)) is None:
            break
    c = Convite(professor_id=professor_id, codigo_hash=h, etiqueta=texto, criado_em=agora, expira_em=agora + VALIDADE)
    session.add(c)
    session.flush()
    return ConviteCriado(convite_id=c.id, codigo=formatar_codigo(codigo), expira_em=c.expira_em, expira_texto=expira_texto(c.expira_em))


def listar(session: Session, professor_id: int, agora: datetime, estado: str | None = None) -> list[ConviteListado]:
    """Os convites do professor, do mais novo ao mais velho. A etiqueta so sai nos abertos."""
    linhas = session.scalars(select(Convite).where(Convite.professor_id == professor_id).order_by(Convite.criado_em.desc(), Convite.id.desc()))
    saida = []
    for c in linhas:
        e = estado_de(c, agora)
        if estado is not None and e != estado:
            continue
        saida.append(ConviteListado(c.id, e, com_fuso(c.criado_em), com_fuso(c.expira_em), c.etiqueta if e == "aberto" else None, expira_texto(c.expira_em, e)))
    return saida


def cancelar(session: Session, professor_id: int, convite_id: int, agora: datetime) -> None:
    """Cancela um convite aberto (sem commit) e apaga a etiqueta. De outro professor ou inexistente: `ConviteInexistente`."""
    c = session.scalars(select(Convite).where(Convite.id == convite_id, Convite.professor_id == professor_id)).first()
    if c is None:
        raise ConviteInexistente()
    if estado_de(c, agora) != "aberto":
        raise ConviteNaoAberto()
    c.cancelado_em = agora
    c.etiqueta = None
