"""O "Gerar feedback da IA" de uma semana ou quinzena, o do atleta (issue #821, P1.8; ADR 0019, itens 1, 4 a 8 e adendos 1 a 4; adendo 25 da ADR 0004).

Caminho: pacote `fatos_periodo@1` (`fatos_periodo_banco`) -> prompt `feedback_periodo_prompt@1` (`app/llm/prompt_periodo`) -> camada trocável
(`Redator`, nunca o provedor direto) -> `checagens_periodo@1` -> `feedback_ia_periodo` (tabela da `0023`; sem migração).

- **O pedido é o prompt e o pacote, e mais nada** (`montar_pedido`): nenhum texto de professor nem exemplo, nenhuma data, a observação do check-in, sono,
  VFC ou FC de repouso (o pacote não os traz), nome ou id. Na nova tentativa vai também `reprovado_antes_por`, só com os códigos.
- **Só no toque.** O guardado `pronto` e em dia volta **sem** chamar o provedor e sem `ao_chamar` (o limite por hora não conta). Em dia = mesma
  `versao_fatos` e mesma impressão do pacote de hoje (`feedback_ia.impressao_do_pacote`, a que `do_professor_periodo` também usa).
- **Pacote acima de 3.500 caracteres** (`fatos_periodo.cabe`): não chama o provedor, `sem_feedback` com `pedido_grande_demais` e `tentativas = 0`; o
  pacote nunca é cortado.
- **Checagens e uma nova tentativa.** Reprovou: uma nova chamada, só com os códigos; reprovou de novo: `sem_feedback` com `texto_reprovado`. Texto
  reprovado nunca é gravado nem devolvido. Falha do provedor (erro, tempo, sem provedor) não repete.
- **`tentativas`** é o número de chamadas que foram de fato ao provedor (0 sem provedor ou com pacote grande demais).
- **`exibido_em`** = o atleta recebeu o texto: o toque o grava na hora, quando o texto é aprovado; o guardado sem `exibido_em` o ganha ao ser mostrado.
- **Falhou e já havia um `pronto`** (mesmo desatualizado): ele não é apagado nem trocado; a resposta é `indisponivel`. Sem ele, fica a linha
  `sem_feedback` com o código (o `GET` seguinte volta a `nao_pedido`).
- **Desatualizado:** o `pronto` com `exibido_em` cujo pacote mudou (versão ou impressão), sem o texto antigo; sem `exibido_em`, é `nao_pedido`.

Dado de saúde: este módulo não escreve nada em log (nem o pacote, nem o texto, nem exceção); `Redator.redigir` nunca levanta.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import FEEDBACK_PERIODO_TEXTO_MAX, Atleta, FeedbackIaPeriodo
from app.llm.camada import Redator
from app.servicos.feedback_ia import (
    MSG_SEM_PROVEDOR,
    RODAPE_ATLETA,
    FeedbackIa,
    _pronto,
    impressao_do_pacote,
)

MOTIVO_REPROVADO = "texto_reprovado"
MOTIVO_PEDIDO_GRANDE = "pedido_grande_demais"
MOTIVO_SEM_PROVEDOR = "provedor_nao_configurado"
TENTATIVAS = 2  # reprovou: uma nova, só com os códigos
MSG_INDISPONIVEL = "Ainda não foi possível gerar o feedback deste período. Tente de novo mais tarde."


@dataclass(frozen=True)
class Pedido:
    sistema: str
    usuario: dict[str, Any]  # o que `Redator.redigir` serializa (JSON compacto)


def montar_pedido(pacote: dict[str, Any], motivos: tuple[str, ...] = ()) -> Pedido:
    """O que vai ao provedor: o prompt de período e o pacote (e, na nova tentativa, os códigos que reprovaram). Nada mais."""
    from app.llm import prompt_periodo  # só quem pede o texto carrega o prompt: as leituras não

    corpo: dict[str, Any] = {"fatos": pacote}
    if motivos:
        corpo["reprovado_antes_por"] = list(motivos)
    return Pedido(prompt_periodo.TEXTO, corpo)


def _linha(session: Session, atleta_id: int, escopo: str, periodo_inicio: date) -> FeedbackIaPeriodo | None:
    return session.scalars(select(FeedbackIaPeriodo).where(
        FeedbackIaPeriodo.atleta_id == atleta_id, FeedbackIaPeriodo.escopo == escopo,
        FeedbackIaPeriodo.periodo_inicio == periodo_inicio)).first()


def _fatos_do_periodo(session: Session, atleta_id: int, escopo: str, periodo_inicio: date) -> dict[str, Any] | None:
    from app.servicos.fatos_periodo_banco import fatos_do_periodo  # lazy: `fatos_periodo` puxa `app.llm`; as leituras da caixa não podem

    return fatos_do_periodo(session, atleta_id, escopo, periodo_inicio)


def _em_dia(fb: FeedbackIaPeriodo, pacote: dict[str, Any]) -> bool:
    """`pronto`, na versão atual dos fatos e com o mesmo pacote de hoje."""
    from app.explicacao.fatos_periodo import VERSAO as VERSAO_FATOS

    return fb.estado == "pronto" and fb.versao_fatos == VERSAO_FATOS and fb.pacote_visto == impressao_do_pacote(pacote)


def do_atleta_periodo(session: Session, atleta_id: int, escopo: str, periodo_inicio: date, pacote: dict[str, Any] | None) -> FeedbackIa | None:
    """O que o atleta vê no `GET` do período. `None`: período sem treino (`pacote is None`), sem botão. Sem `exibido_em`, `nao_pedido`: o texto
    guardado não sai antes do toque; `pronto` mas com o pacote mudado, `desatualizado` (sem o texto). Só lê."""
    if pacote is None:
        return None
    fb = _linha(session, atleta_id, escopo, periodo_inicio)
    if fb is None or fb.estado != "pronto" or fb.exibido_em is None:
        return FeedbackIa("nao_pedido")
    if not _em_dia(fb, pacote):
        return FeedbackIa("desatualizado")
    return _pronto(fb, RODAPE_ATLETA)


def pacote_do_periodo(session: Session, atleta_id: int, escopo: str, periodo_inicio: date) -> dict[str, Any] | None:
    """O pacote de hoje do período (`None`: sem treino). Para a rota gravar o pedido que falhou antes do provedor (o `429`)."""
    return _fatos_do_periodo(session, atleta_id, escopo, periodo_inicio)


def guardado_em_dia(session: Session, atleta_id: int, escopo: str, periodo_inicio: date) -> bool:
    """Há um `pronto` em dia (mesma versão de fatos e mesmo pacote de hoje)? É o que deixa pedir um período fora das 12 semanas. Só lê."""
    fb = _linha(session, atleta_id, escopo, periodo_inicio)
    if fb is None or fb.estado != "pronto":
        return False
    pacote = _fatos_do_periodo(session, atleta_id, escopo, periodo_inicio)
    return pacote is not None and _em_dia(fb, pacote)


def _indisponivel(motivo: str) -> FeedbackIa:
    return FeedbackIa("indisponivel", motivo=motivo, mensagem=MSG_SEM_PROVEDOR if motivo == MOTIVO_SEM_PROVEDOR else MSG_INDISPONIVEL)


def gravar_sem_feedback(session: Session, atleta_id: int, escopo: str, periodo_inicio: date, pacote: dict[str, Any], motivo: str,
                        agora: datetime, tentativas: int = 0, provedor: str | None = None, modelo: str | None = None) -> bool:
    """Registra o pedido que falhou (`sem_feedback`, só o código; nunca texto). `False` e nada muda se já há uma linha, de qualquer estado.
    Serve ao `429` da #822 (`tentativas = 0`) e ao pacote grande demais. Faz o commit."""
    if _linha(session, atleta_id, escopo, periodo_inicio) is not None:  # linha existente, de qualquer estado, não muda
        return False
    return _gravar(session, atleta_id, escopo, periodo_inicio, pacote, motivo=motivo, texto=None, tentativas=tentativas, provedor=provedor,
                   modelo=modelo, agora=agora)


def _versoes() -> tuple[str, str, str]:
    from app.explicacao import checagens_periodo
    from app.explicacao.fatos_periodo import VERSAO as VERSAO_FATOS
    from app.llm import prompt_periodo

    return VERSAO_FATOS, prompt_periodo.VERSAO, checagens_periodo.VERSAO


def _gravar(session: Session, atleta_id: int, escopo: str, periodo_inicio: date, pacote: dict[str, Any], *, motivo: str | None, texto: str | None,
            tentativas: int, provedor: str | None, modelo: str | None, agora: datetime) -> bool:
    """Grava ou troca a linha do período. Com falha e um `pronto` guardado, ou com sucesso e um `pronto` já em dia (duplo toque): nada muda (`False`). Duas gravações ao mesmo tempo: a segunda
    desiste (a primeira venceu) e o commit que falhou é desfeito."""
    atual = _linha(session, atleta_id, escopo, periodo_inicio)
    if motivo is not None and atual is not None and atual.estado == "pronto":
        session.rollback()
        return False
    if motivo is None and atual is not None and _em_dia(atual, pacote):  # duplo toque: o texto que chegou primeiro fica
        session.rollback()
        return False
    fatos, prompt, checagens = _versoes()
    campos: dict[str, Any] = dict(
        estado="sem_feedback" if motivo else "pronto", motivo=motivo, texto=texto, versao_fatos=fatos, versao_prompt=prompt, versao_checagens=checagens,
        provedor=provedor, modelo=modelo, tentativas=tentativas, pacote_visto=impressao_do_pacote(pacote), tentado_em=agora,
        exibido_em=None if motivo else agora)
    if atual is None:
        session.add(FeedbackIaPeriodo(atleta_id=atleta_id, escopo=escopo, periodo_inicio=periodo_inicio, **campos))
    else:
        for nome, valor in campos.items():
            setattr(atual, nome, valor)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        return False
    return True


def _aprovado(pacote: dict[str, Any], texto: str) -> tuple[str, ...]:
    """Os códigos que reprovam o texto (`()` aprovado). Nunca o texto."""
    from app.explicacao import checagens_periodo

    r = checagens_periodo.checar_texto(pacote, texto)
    if len(texto) > FEEDBACK_PERIODO_TEXTO_MAX:  # a mesma trava do CHECK da tabela
        return tuple(dict.fromkeys((*r.motivos, "forma_tamanho_linha")))
    return () if r.aprovado else r.motivos


def pedir(session: Session, atleta_id: int, escopo: str, periodo_inicio: date, redator: Redator, agora: Callable[[], datetime],
          ao_chamar: Callable[[], None] | None = None) -> FeedbackIa | None:
    """O toque no botão de um período FECHADO do atleta (quem chama já validou o período e `atleta_da_sessao`). `None`: o período não tem treino
    (ou o atleta sumiu durante a chamada). `ao_chamar` roda uma vez, antes da primeira chamada que vai de fato ao provedor (a reserva do limite
    por hora, #822; pode levantar `LimiteDeUso` e então nada foi gravado nem chamado)."""
    from app.explicacao import fatos_periodo as fp

    pacote = _fatos_do_periodo(session, atleta_id, escopo, periodo_inicio)
    if pacote is None:
        return None
    guardado = _linha(session, atleta_id, escopo, periodo_inicio)
    if guardado is not None and _em_dia(guardado, pacote):  # guardado em dia: nenhuma chamada, nada conta no limite
        if guardado.exibido_em is None:
            guardado.exibido_em = agora()
            session.commit()
        return _pronto(guardado, RODAPE_ATLETA)

    if not fp.cabe(pacote):  # o pacote nunca é cortado e não vai ao provedor
        _gravar(session, atleta_id, escopo, periodo_inicio, pacote, motivo=MOTIVO_PEDIDO_GRANDE, texto=None, tentativas=0, provedor=None,
                modelo=None, agora=agora())  # havendo um `pronto`, ele fica como está
        return _indisponivel(MOTIVO_PEDIDO_GRANDE)

    if redator.configurado and ao_chamar is not None:
        ao_chamar()

    motivos: tuple[str, ...] = ()
    texto: str | None = None
    falha: str | None = None
    chamadas = 0
    provedor, modelo = redator.nome_provedor, redator.modelo
    for _ in range(TENTATIVAS):
        pedido = montar_pedido(pacote, motivos)
        res = redator.redigir(pedido.sistema, pedido.usuario)
        chamadas += int(redator.configurado)
        provedor, modelo = res.provedor, res.modelo
        if res.texto is None:
            falha = res.motivo
            break
        motivos = _aprovado(pacote, res.texto)
        if not motivos:
            texto = res.texto
            break
    else:
        falha = MOTIVO_REPROVADO

    # Durante a chamada o atleta pode ter sido excluído: o texto derivado dos dados dele não é gravado nem entregue.
    session.expire_all()
    if session.get(Atleta, atleta_id) is None:
        return None
    _gravar(session, atleta_id, escopo, periodo_inicio, pacote, motivo=falha, texto=None if falha else texto, tentativas=chamadas,
            provedor=provedor, modelo=modelo, agora=agora())
    if falha:
        return _indisponivel(falha)
    # A resposta é a leitura de hoje: se o pacote mudou durante a chamada, o texto gravado já nasce `desatualizado` (e não sai).
    return do_atleta_periodo(session, atleta_id, escopo, periodo_inicio, _fatos_do_periodo(session, atleta_id, escopo, periodo_inicio))
