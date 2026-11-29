"""Consulta e aceite do codigo de convite pelo atleta (#660, ADR 0018, itens 2 e 5).

- `consultar`: nao cria nem consome nada; devolve o nome do professor e o termo.
- `aceitar`: numa so transacao (o commit e da rota) marca o convite como usado, cria ou preenche o vinculo com consentimento
  (`consentimento_em`, `termo_versao`, `convite_id`) e acrescenta o `consentimento_evento` `aceito`.
- Codigo que nao existe, vencido, usado, cancelado ou de professor sem conta ativa: a MESMA recusa (`ConviteInvalido`).
- Forca bruta: 5 falhas em 15 minutos por CONTA (tabela `tentativa_convite`, so as falhas, sem o codigo). Passou do limite, a
  consulta e o aceite recusam ate com o codigo certo (`ForcaBruta`), e a checagem vem ANTES de olhar o codigo.
O codigo nunca vai a log nem a excecao.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.db.models import Conta, ConsentimentoEvento, Convite, Professor, TentativaConvite, VinculoProfessorAtleta
from app.servicos import consentimento as cons
from app.servicos.convite import estado_de, hash_do_codigo

MAX_FALHAS = 5
JANELA_FALHAS = timedelta(minutes=15)


class ConviteInvalido(Exception):
    """Uniforme: nao diz se o codigo existiu, venceu, foi usado ou cancelado. A falha ja foi registrada (a rota faz commit)."""


class ForcaBruta(Exception):
    def __init__(self, espere_s: int) -> None:
        super().__init__("muitas tentativas")
        self.espere_s = espere_s


class JaConectado(Exception):
    """O atleta ja tem esse professor com consentimento ativo. Nao gasta o codigo."""


class TermoDesatualizado(Exception):
    pass


@dataclass(frozen=True)
class Consulta:
    professor_nome: str


@dataclass(frozen=True)
class Conexao:
    professor_id: int
    nome: str
    consentimento_em: datetime
    termo_versao: str


def _checar_limite(session: Session, conta_id: int, agora: datetime) -> None:
    desde = agora - JANELA_FALHAS
    quando = sorted(session.scalars(select(TentativaConvite.ocorrida_em).where(TentativaConvite.conta_id == conta_id, TentativaConvite.ocorrida_em > desde)))
    if len(quando) >= MAX_FALHAS:
        # libera quando a falha que deixa o total abaixo de 5 sair da janela
        liberar = cons.para_utc(quando[len(quando) - MAX_FALHAS]) + JANELA_FALHAS
        raise ForcaBruta(max(1, int((liberar - agora).total_seconds()) + 1))


def _falha(session: Session, conta_id: int, agora: datetime) -> ConviteInvalido:
    session.add(TentativaConvite(conta_id=conta_id, ocorrida_em=agora))
    session.flush()
    return ConviteInvalido()


def _convite_aberto(session: Session, codigo: str, agora: datetime) -> tuple[Convite, Professor] | None:
    c = session.scalars(select(Convite).where(Convite.codigo_hash == hash_do_codigo(codigo))).first()
    if c is None or estado_de(c, agora) != "aberto":
        return None
    ativa = session.scalar(select(Conta.id).where(Conta.professor_id == c.professor_id, Conta.ativa.is_(True)))
    prof = session.get(Professor, c.professor_id)
    if ativa is None or prof is None:
        return None
    return c, prof


def consultar(session: Session, conta_id: int, codigo: str, agora: datetime) -> Consulta:
    """Sem commit. `ForcaBruta` ou `ConviteInvalido` (a rota faz commit da falha antes de responder)."""
    _checar_limite(session, conta_id, agora)
    achado = _convite_aberto(session, codigo, agora)
    if achado is None:
        raise _falha(session, conta_id, agora)
    return Consulta(professor_nome=achado[1].nome)


def aceitar(session: Session, atleta_id: int, conta_id: int, codigo: str, termo_versao: str, agora: datetime) -> Conexao:
    """Sem commit. Ordem: `ForcaBruta`, `ConviteInvalido`, `JaConectado`, `TermoDesatualizado`; so entao grava, tudo ou nada."""
    _checar_limite(session, conta_id, agora)
    achado = _convite_aberto(session, codigo, agora)
    if achado is None:
        raise _falha(session, conta_id, agora)
    convite, prof = achado
    v = session.get(VinculoProfessorAtleta, (convite.professor_id, atleta_id))
    if v is not None and cons.ativo(v, agora):
        raise JaConectado()
    if termo_versao != cons.TERMO_VIGENTE:
        raise TermoDesatualizado()
    # Quem ganha e o UPDATE condicional: dois aceites ao mesmo tempo, so uma linha muda.
    r = session.execute(
        update(Convite)
        .where(Convite.id == convite.id, Convite.usado_em.is_(None), Convite.cancelado_em.is_(None), Convite.expira_em > agora)
        .values(usado_em=agora, atleta_id=atleta_id, etiqueta=None)
        .execution_options(synchronize_session=False)  # a comparacao em Python falha com datetime sem fuso (SQLite)
    )
    if r.rowcount != 1:
        raise _falha(session, conta_id, agora)
    session.expire(convite)
    if v is None:
        v = VinculoProfessorAtleta(professor_id=convite.professor_id, atleta_id=atleta_id)
        session.add(v)
    v.consentimento_em = agora
    v.termo_versao = cons.TERMO_VIGENTE
    v.consentimento_revogado_em = None
    v.convite_id = convite.id
    session.add(ConsentimentoEvento(atleta_id=atleta_id, professor_id=convite.professor_id, acao="aceito", termo_versao=cons.TERMO_VIGENTE,
                                    ocorrida_em=agora, convite_id=convite.id))
    session.flush()
    return Conexao(professor_id=convite.professor_id, nome=prof.nome, consentimento_em=agora, termo_versao=cons.TERMO_VIGENTE)
