"""O "Gerar feedback da IA" de um treino: o botão do atleta e o que cada leitura mostra (issue #755; ADR 0019, itens 1, 2, 2A e 9;
adendo 25 da ADR 0004).

- **Só no toque.** O guardado `pronto` e em dia volta **sem** chamar o provedor e sem contar no limite; senão gera agora, uma chamada.
- **O pedido é o da ADR 0013 e nada mais** (`montar_pedido`): o prompt fixo e o pacote de fatos do treino. Nenhum texto de professor
  é lido por este módulo.
- **`exibido_em`** quer dizer "o atleta recebeu este texto": o botão o grava ao entregar (e não o move se já estava); toda regravação da
  linha o zera (`servicos/feedback._gravar`).
- **Falhou** (provedor ou checagens): a resposta é `indisponivel`. Um `pronto` guardado (mesmo desatualizado) **não** é apagado nem
  trocado; sem ele, fica a linha `sem_feedback` com o código do motivo. Texto reprovado nunca é gravado nem devolvido.

Dado de saúde: nada do pacote, do texto nem de exceção vai a log.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import FEEDBACK_TEXTO_MAX, Atividade, CheckinTreino, ClimaAtividade, FeedbackIaPeriodo, FeedbackTreino
from app.explicacao import checagens
from app.explicacao.fatos_treino import VERSAO as VERSAO_FATOS
from app.llm.camada import PROVEDOR_FALSO, Redator
from app.servicos.checkin import checkin_da_atividade, elegivel
from app.servicos.clima import assinatura_clima
from app.servicos.feedback import Versoes, _gravar, desatualizado, linha_da_atividade, tipo_atual, transicao_atual
from app.servicos.feedback_fatos import fatos_da_atividade
from app.servicos.recuperacao_pacote import carregar_da_atividade, importado_em_de_hoje


# Frases prontas do adendo 25 da ADR 0004 (quem escreve é a API).
RODAPE_ATLETA = "Gerado pela IA a partir dos seus dados. Não é uma recomendação."
RODAPE_PROFESSOR = "Gerado pela IA a partir dos dados do aluno. Não é uma recomendação."
RODAPE_TESTE = "Texto de teste, gerado sem o provedor de verdade. Não é um feedback de verdade."
MSG_INDISPONIVEL = "Ainda não foi possível gerar o feedback deste treino. Tente de novo mais tarde."
MSG_SEM_PROVEDOR = "O feedback da IA não está ligado neste app."


@dataclass(frozen=True)
class FeedbackIa:
    estado: str  # nao_pedido | pronto | desatualizado | indisponivel
    texto: str | None = None  # só em pronto
    origem_texto: str | None = None  # "ia" em pronto: a marca "da IA"
    rodape_texto: str | None = None  # só em pronto
    mensagem: str | None = None  # só em indisponivel
    motivo: str | None = None  # só em indisponivel (código)


def _em_dia(session: Session, a: Atividade, fb: FeedbackTreino, checkin: CheckinTreino | None) -> bool:
    """`pronto` e sem nenhum motivo de "desatualizado" (check-in, versão, noite, clima, tipo, transição)."""
    if fb.estado != "pronto":
        return False
    noite = importado_em_de_hoje(carregar_da_atividade(session, a), a)
    clima = session.scalars(select(ClimaAtividade).where(ClimaAtividade.atividade_id == a.id)).first()
    return not desatualizado(fb, checkin, VERSAO_FATOS, noite, assinatura_clima(a, clima), tipo_atual(a), transicao_atual(a))


def _pronto(fb: FeedbackTreino, rodape: str) -> FeedbackIa:
    return FeedbackIa("pronto", texto=fb.texto, origem_texto="ia", rodape_texto=RODAPE_TESTE if fb.provedor == PROVEDOR_FALSO else rodape)


def do_atleta(session: Session, a: Atividade) -> FeedbackIa | None:
    """O que o atleta vê no `GET`. `None`: sem botão (`multiesporte_pai` e `troca`). Sem `exibido_em`, `nao_pedido`: o texto guardado
    não sai antes do toque."""
    if not elegivel(a):
        return None
    fb = linha_da_atividade(session, a.id)
    if fb is None or fb.estado != "pronto" or fb.exibido_em is None:
        return FeedbackIa("nao_pedido")
    if not _em_dia(session, a, fb, checkin_da_atividade(session, a.id)):
        return FeedbackIa("desatualizado")
    return _pronto(fb, RODAPE_ATLETA)


def do_professor(session: Session, a: Atividade) -> FeedbackIa | None:
    """O que o professor vê: só o que o aluno JÁ pediu e continua em dia (`pronto`); senão `None`. Quem chama já passou por
    `atleta_visivel`."""
    lido = do_atleta(session, a)
    if lido is None or lido.estado != "pronto":
        return None
    return _pronto(linha_da_atividade(session, a.id), RODAPE_PROFESSOR)


def impressao_do_pacote(pacote: dict[str, Any]) -> str:
    """O `pacote_visto` do `feedback_ia_periodo`: SHA-256 do `fatos_periodo@1` em JSON canônico (chaves ordenadas, sem espaço, UTF-8).
    Quem GRAVA a linha (P1.8, #821) deve usar esta mesma função, senão o texto nunca está "em dia"."""
    bruto = json.dumps(pacote, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(bruto).hexdigest()


def do_professor_periodo(session: Session, atleta_id: int, escopo: str, periodo_inicio: date, pacote: dict[str, Any] | None) -> FeedbackIa | None:
    """O que o professor vê do "da IA" de uma semana ou quinzena: só o texto que o aluno JÁ pediu (`exibido_em`), `pronto` e em dia
    (mesma versão de fatos e mesma impressão do pacote de hoje); senão `None`. Período sem treino (`pacote is None`) não tem. Só lê."""
    if pacote is None:
        return None
    from app.explicacao.fatos_periodo import VERSAO as VERSAO_FATOS_PERIODO  # lazy: `fatos_periodo` puxa `app.llm` e as leituras da caixa nao podem

    fb = session.scalars(select(FeedbackIaPeriodo).where(
        FeedbackIaPeriodo.atleta_id == atleta_id, FeedbackIaPeriodo.escopo == escopo,
        FeedbackIaPeriodo.periodo_inicio == periodo_inicio)).first()
    if fb is None or fb.estado != "pronto" or fb.exibido_em is None:
        return None
    if fb.versao_fatos != VERSAO_FATOS_PERIODO or fb.pacote_visto != impressao_do_pacote(pacote):
        return None
    return _pronto(fb, RODAPE_PROFESSOR)


def montar_pedido(session: Session, a: Atividade) -> tuple[str, dict] | None:
    """O que vai ao provedor: o texto de sistema e o pacote de fatos do treino. `None`: não elegível."""
    from app.llm import prompt_feedback  # so quem pede o texto carrega o prompt: as leituras (e a caixa do dia) nao

    pacote = fatos_da_atividade(session, a, checkin_da_atividade(session, a.id))
    return None if pacote is None else (prompt_feedback.para(pacote), pacote)


def _indisponivel(motivo: str) -> FeedbackIa:
    return FeedbackIa("indisponivel", motivo=motivo,
                      mensagem=MSG_SEM_PROVEDOR if motivo == "provedor_nao_configurado" else MSG_INDISPONIVEL)


def pedir(session: Session, a: Atividade, conta_id: int, redator: Redator, agora: Callable[[], datetime]) -> FeedbackIa | None:
    """O toque no botão. `a` já é do atleta da sessão e elegível. Levanta `uso_ia.LimiteDeUso`. `None`: o treino sumiu durante a chamada."""
    atividade_id = a.id
    checkin = checkin_da_atividade(session, atividade_id)
    fb = linha_da_atividade(session, atividade_id)
    if fb is not None and _em_dia(session, a, fb, checkin):  # guardado em dia: nenhuma chamada, nada conta no limite
        if fb.exibido_em is None:
            fb.exibido_em = agora()
            session.commit()
        return _pronto(fb, RODAPE_ATLETA)

    # O que o pacote vai ver, para o "desatualizado" depois
    checkin_id, atualizado_em = (None, None) if checkin is None else (checkin.id, checkin.atualizado_em)
    clima = session.scalars(select(ClimaAtividade).where(ClimaAtividade.atividade_id == atividade_id)).first()
    visto = dict(recuperacao_em=importado_em_de_hoje(carregar_da_atividade(session, a), a), clima_visto=assinatura_clima(a, clima),
                 tipo_visto=tipo_atual(a), transicao_visto=transicao_atual(a))
    sistema, pacote = montar_pedido(session, a)
    if redator.configurado:
        from app.servicos import uso_ia  # traz os tetos de `app.llm`: as leituras (e a caixa do dia) nao carregam

        uso_ia.reservar(session, conta_id, "feedback_ia", agora())  # antes da chamada; o commit solta a transação
    res = redator.redigir(sistema, pacote)  # uma chamada, sem nova tentativa (ADR 0013)

    motivo = res.motivo
    if res.texto is not None and (len(res.texto) > FEEDBACK_TEXTO_MAX or checagens.checar(pacote, res.texto) is not None):
        motivo = "texto_reprovado"

    # Durante a chamada o treino ou o check-in podem ter sido apagados: o texto derivado do que sumiu não é gravado nem entregue.
    session.expire_all()
    if session.scalar(select(Atividade.id).where(Atividade.id == atividade_id)) is None:
        return None
    if checkin_id is not None and session.scalar(
            select(CheckinTreino.id).where(CheckinTreino.id == checkin_id).with_for_update()) is None:
        session.rollback()
        return _indisponivel("texto_reprovado")

    from app.llm import prompt_feedback

    versoes = Versoes(fatos=VERSAO_FATOS, prompt=prompt_feedback.VERSAO, checagens=checagens.VERSAO)
    momento = agora()
    atual = linha_da_atividade(session, atividade_id)
    if motivo is not None and atual is not None and atual.estado == "pronto":  # a falha não apaga o texto guardado
        session.rollback()
        return _indisponivel(motivo)
    _gravar(session, atividade_id, checkin_id, atualizado_em, estado="sem_feedback" if motivo else "pronto", motivo=motivo,
            texto=None if motivo else res.texto, provedor=res.provedor, modelo=res.modelo, versoes=versoes, agora=momento,
            exibido_em=None if motivo else momento, **visto)
    if motivo:
        return _indisponivel(motivo)
    return _pronto(linha_da_atividade(session, atividade_id), RODAPE_ATLETA)
