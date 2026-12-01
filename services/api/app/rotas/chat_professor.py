"""Chat do professor sobre um aluno (#706, adendo 1 da ADR 0017; adendo 23 da ADR 0004).

Rotas em `/professores/{professor_id}/alunos/{atleta_id}/conversas...`. O professor e o da SESSAO (`professor_da_rota`); o aluno vem do caminho mas so
vale se estiver no filtro unico (`atleta_visivel`: vinculo, consentimento, versao vigente do termo). Aluno inexistente, de outro professor, sem
consentimento ou desfeito, e tambem conversa de outro professor, de outro aluno ou inexistente: o MESMO `404` `atleta_nao_encontrado`, byte a byte.
- O filtro roda a cada pergunta, antes de montar a `Consulta` e DE NOVO antes de gravar: se a conexao acabou no meio da pergunta, a resposta e
  descartada, nada e gravado e a rota devolve o `404`.
- Mesma camada e mesmas ferramentas do chat do atleta, no papel `professor` (sem `ler_serie` nem `comparar_periodos`; nenhuma le conversa, mensagem ou feedback).
- Cota propria: 20 perguntas por hora por CONTA do professor (todos os alunos somados), o mesmo `429`. A do atleta conta so `dono_papel = 'atleta'`.
- Dado de saude: pergunta, resultado e resposta nunca em log nem em mensagem de erro. O log leva so o `conta_id` (nunca professor e aluno juntos:
  diria quem consultou quem). Texto reprovado nunca e gravado nem devolvido. Apagada ao desfazer a conexao (`servicos/conexoes_vivas.py`) e com a conta.
"""

from __future__ import annotations

import logging
import time
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

import app.chat  # noqa: F401  (registra as ferramentas)
from app.autenticacao import ContaAtual, conta_liberada
from app.chat import laco, perguntas_prontas as pp, prompt
from app.chat.registro import Consulta, Quem, executar
from app.db.models import CHAT_TITULO_MAX, Conversa, Mensagem
from app.db.session import get_session
from app.explicacao import checagens_chat as ck
from app.llm.camada import Redator
from app.rotas.chat import (
    ConversaOut, ConversaResumoOut, ListaConversasOut, MensagemOut, Muitas, PerguntaIn, PerguntasProntasOut, RotaChat, _checar_limite, _com_fuso,
    _historico, _mensagem_out, _resumo, get_redator,
)
from app.rotas.evolucao import Erro
from app.servicos.checkin import hoje_local
from app.servicos.professor import ATLETA_NAO_ENCONTRADO, agora_utc, atleta_visivel, professor_da_rota
from fastapi import HTTPException

log = logging.getLogger(__name__)

router = APIRouter(prefix="/professores/{professor_id}/alunos/{atleta_id}", tags=["chat do professor"], route_class=RotaChat)

_404 = {404: {"model": Erro, "description": "Aluno inexistente, de outro professor, sem consentimento ou desfeito, ou conversa que nao e dele "
                                               "(`atleta_nao_encontrado`, o mesmo corpo para todos)"}}
_422 = {422: {"description": "Pergunta vazia ou grande demais. Nunca repete o que foi enviado: so `loc`, `msg` e `type`"}}
_429 = {429: {"model": Muitas, "description": "20 perguntas por hora por conta do professor; `espere_texto` (frase pronta), `espere_s` e `Retry-After` em segundos"}}


def _nao_encontrado() -> HTTPException:
    return HTTPException(status_code=404, detail=ATLETA_NAO_ENCONTRADO["detail"])


def _visivel(session: Session, professor_id: int, atleta_id: int, agora: datetime | None = None) -> None:
    atleta_visivel(session, professor_id, atleta_id, agora or datetime.now(timezone.utc))


def _conversa_do_professor(session: Session, conta: ContaAtual, atleta_id: int, conversa_id: int) -> Conversa:
    c = session.scalar(select(Conversa).where(Conversa.id == conversa_id, Conversa.atleta_id == atleta_id, Conversa.dono_papel == "professor",
                                              Conversa.dono_conta_id == conta.conta_id))
    if c is None:
        raise _nao_encontrado()
    return c


def _responder(session: Session, redator: Redator, conta: ContaAtual, atleta_id: int, conversa: Conversa, pergunta: str) -> Mensagem:
    historico = _historico(session, conversa.id) if conversa.id is not None else []
    consulta = Consulta(Quem("professor", conta.conta_id), atleta_id, hoje_local())
    inicio = time.monotonic()
    r = laco.responder(redator, lambda nome, args: executar(session, consulta, nome, args), consulta, pergunta, historico)
    log.info("chat professor: conta=%s estado=%s motivo=%s ferramentas=%s duracao_ms=%s", conta.conta_id, r.estado, r.motivo,
             ",".join(c["nome"] for c in r.chamadas_ferramenta), int((time.monotonic() - inicio) * 1000))
    ordem = 1 if conversa.id is None else (session.scalar(select(func.max(Mensagem.ordem)).where(Mensagem.conversa_id == conversa.id)) or 0) + 1
    motivo = r.motivo if r.estado != "respondida" else None
    if r.estado in ("reprovada", "erro", "recusada") and not motivo:
        motivo = "provedor_erro"
    m = Mensagem(
        ordem=ordem, pergunta=pergunta, chamadas_ferramenta=r.chamadas_ferramenta, resposta=r.resposta if r.estado in ("respondida", "recusada") else None,
        estado=r.estado, motivo=motivo, versao_checagens=ck.VERSAO, versao_prompt=prompt.versao("professor"), provedor=r.provedor, modelo=r.modelo,
    )
    m.conversa = conversa
    return m


@router.post("/conversas", response_model=ConversaOut, status_code=201, operation_id="criarConversaDoAluno", responses={**_404, **_422, **_429})
def criar_conversa(atleta_id: int, corpo: PerguntaIn, professor_id: int = Depends(professor_da_rota), conta: ContaAtual = Depends(conta_liberada),
                   session: Session = Depends(get_session), agora: datetime = Depends(agora_utc), redator: Redator = Depends(get_redator)):
    """Abre uma conversa sobre o aluno com a primeira pergunta e a responde (sincrono). O titulo e a pergunta cortada, sem passar pelo provedor."""
    _visivel(session, professor_id, atleta_id, agora)
    if (limite := _checar_limite(session, atleta_id, dono_conta_id=conta.conta_id)) is not None:
        return limite
    agora_c = datetime.now(timezone.utc)
    conversa = Conversa(atleta_id=atleta_id, dono_papel="professor", dono_conta_id=conta.conta_id, titulo=corpo.pergunta[:CHAT_TITULO_MAX],
                        criada_em=agora_c, atualizada_em=agora_c)
    m = _responder(session, redator, conta, atleta_id, conversa, corpo.pergunta)
    try:
        with session.no_autoflush:  # a conversa ainda nao esta na sessao: nada a gravar antes de conferir
            _visivel(session, professor_id, atleta_id)  # a conexao pode ter acabado durante o laco: descarta, nada gravado
    except HTTPException:
        session.rollback()
        raise
    session.add(conversa)
    session.commit()
    return ConversaOut(**_resumo(conversa), mensagens=[_mensagem_out(m)])


@router.post("/conversas/{conversa_id}/mensagens", response_model=MensagemOut, operation_id="enviarMensagemDoAluno", responses={**_404, **_422, **_429})
def enviar_mensagem(atleta_id: int, conversa_id: int, corpo: PerguntaIn, professor_id: int = Depends(professor_da_rota),
                    conta: ContaAtual = Depends(conta_liberada), session: Session = Depends(get_session), agora: datetime = Depends(agora_utc),
                    redator: Redator = Depends(get_redator)):
    """Continua a conversa sobre o aluno: a pergunta e a resposta de uma vez (sincrono)."""
    _visivel(session, professor_id, atleta_id, agora)
    conversa = _conversa_do_professor(session, conta, atleta_id, conversa_id)
    if (limite := _checar_limite(session, atleta_id, dono_conta_id=conta.conta_id)) is not None:
        return limite
    m = _responder(session, redator, conta, atleta_id, conversa, corpo.pergunta)
    try:
        with session.no_autoflush:  # `m.conversa = conversa` ja pendurou a mensagem na conversa da sessao: nao a grave antes de conferir (SAWarning)
            _visivel(session, professor_id, atleta_id)
    except HTTPException:
        session.rollback()
        raise
    conversa.atualizada_em = datetime.now(timezone.utc)
    session.add(m)
    session.commit()
    return _mensagem_out(m)


@router.get("/conversas", response_model=ListaConversasOut, operation_id="listarConversasDoAluno", responses=_404)
def listar_conversas(atleta_id: int, limite: int = Query(50, ge=1, le=100), professor_id: int = Depends(professor_da_rota),
                     conta: ContaAtual = Depends(conta_liberada), session: Session = Depends(get_session), agora: datetime = Depends(agora_utc)):
    """As conversas do professor sobre este aluno, da mais recente para a mais antiga (so as dele; nunca as do atleta)."""
    _visivel(session, professor_id, atleta_id, agora)
    q = (select(Conversa).where(Conversa.atleta_id == atleta_id, Conversa.dono_papel == "professor", Conversa.dono_conta_id == conta.conta_id)
         .order_by(Conversa.atualizada_em.desc(), Conversa.id.desc()).limit(limite))
    return ListaConversasOut(atleta_id=atleta_id, conversas=[ConversaResumoOut(**_resumo(c)) for c in session.scalars(q)])


@router.get("/conversas/{conversa_id}", response_model=ConversaOut, operation_id="buscarConversaDoAluno", responses=_404)
def buscar_conversa(atleta_id: int, conversa_id: int, professor_id: int = Depends(professor_da_rota), conta: ContaAtual = Depends(conta_liberada),
                    session: Session = Depends(get_session), agora: datetime = Depends(agora_utc)):
    _visivel(session, professor_id, atleta_id, agora)
    c = _conversa_do_professor(session, conta, atleta_id, conversa_id)
    return ConversaOut(**_resumo(c), mensagens=[_mensagem_out(m) for m in c.mensagens])


@router.delete("/conversas/{conversa_id}", status_code=204, operation_id="apagarConversaDoAluno", responses=_404)
def apagar_conversa(atleta_id: int, conversa_id: int, professor_id: int = Depends(professor_da_rota), conta: ContaAtual = Depends(conta_liberada),
                    session: Session = Depends(get_session), agora: datetime = Depends(agora_utc)) -> Response:
    """Apaga a conversa e as mensagens dela (a pedido do professor)."""
    _visivel(session, professor_id, atleta_id, agora)
    c = _conversa_do_professor(session, conta, atleta_id, conversa_id)
    session.execute(delete(Mensagem).where(Mensagem.conversa_id == c.id))  # explicito: o SQLite dos testes nao aplica o ON DELETE CASCADE
    session.delete(c)
    session.commit()
    return Response(status_code=204)


@router.get("/chat/perguntas-prontas", response_model=PerguntasProntasOut, operation_id="listarPerguntasProntasDoAluno", responses=_404)
def perguntas_prontas(atleta_id: int, professor_id: int = Depends(professor_da_rota), session: Session = Depends(get_session),
                      agora: datetime = Depends(agora_utc)):
    """De 3 a 6 perguntas prontas, neutras ("do aluno"), escolhidas pelo que o aluno visivel tem. Textos fixos; sem dado, as de apoio."""
    _visivel(session, professor_id, atleta_id, agora)
    return PerguntasProntasOut(versao=pp.VERSAO_PROFESSOR, atleta_id=atleta_id,
                               perguntas=[p.texto for p in pp.perguntas_prontas(session, atleta_id, hoje_local(), "professor")])
