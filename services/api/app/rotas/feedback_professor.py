"""Tela de escrever do professor, so de TREINO (#754; ADR 0019; ADR 0004, adendo 25). Semana e quinzena sao da #756.

`/professores/{professor_id}/alunos/{atleta_id}/feedbacks`: `GET` (a tela), `PUT` (enviar e editar), `DELETE` e `POST .../rascunho`.
- O professor e o da SESSAO e o aluno passa por `atleta_visivel` (o `404` uniforme). Treino que nao e do aluno: `404` "atividade não encontrada".
- Treino nao elegivel (`multiesporte_pai`, `troca`): escreve, edita e apaga; sem rascunho.
- Texto do professor, exemplos e rascunho sao dado de saude: `Cache-Control: no-store`, `422` sem eco, nada em log (so `conta_id`, codigo
  de motivo, duracao e contagem de exemplos). O texto do professor nao e checado nem reescrito; o rascunho reprovado nao sai.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from datetime import date, datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.autenticacao import ContaAtual, conta_liberada
from app.db.models import FEEDBACK_PROFESSOR_TREINO_MAX, Atividade, Atleta, Professor
from app.db.session import get_session
from app.llm.camada import Redator
from app.rotas.chat import Muitas, get_redator
from app.rotas.evolucao import Erro
from app.rotas.feedback_objetos import FeedbackIaOut, FeedbackProfessorOut, item_do_professor
from app.rotas.professor import RotaProfessor
from app.servicos import feedback_professor as svc
from app.servicos import limite_ia, rascunho
from app.servicos.checkin import elegivel
from app.servicos.conexoes_vivas import DIAS_CURTOS
from app.servicos.fuso import data_local
from app.servicos.professor import agora_utc, atleta_visivel, professor_da_rota

log = logging.getLogger(__name__)

AVISO_NOMES = "O seu texto vai à IA como exemplo; evite nomes."  # ADR 0019, item 7: o texto exato
SEM_EXEMPLOS_TEXTO = "Você ainda não tem feedbacks enviados; o rascunho vem sem o seu estilo."
RASCUNHO_FALHOU_TEXTO = "Não foi possível gerar o rascunho agora. Escreva o seu texto."
FRASE_LIMITE = "Você pediu 10 rascunhos na última hora."
MODALIDADE_TEXTO = {"corrida": "Corrida", "natacao": "Natação", "ciclismo": "Ciclismo", "outra": "Treino"}

Escopo = Literal["treino", "semana", "quinzena"]


class RotaFeedback(RotaProfessor):
    """`no-store` em toda resposta (inclusive os erros): ha dado de saude."""

    LOG_500 = "feedback do professor"

    def get_route_handler(self) -> Callable:
        original = super().get_route_handler()

        async def handler(request: Request) -> Response:
            try:
                resposta = await original(request)
            except HTTPException as e:
                e.headers = {**(e.headers or {}), "Cache-Control": "no-store"}
                raise
            resposta.headers["Cache-Control"] = "no-store"
            return resposta

        return handler


router = APIRouter(prefix="/professores/{professor_id}/alunos/{atleta_id}/feedbacks", tags=["feedback do professor"], route_class=RotaFeedback)

_404 = {404: {"model": Erro, "description": "Aluno invisivel (`atleta_nao_encontrado`, uniforme) ou treino que nao e dele (`atividade não encontrada`)"}}
_422 = {422: {"description": "`alvo_invalido`, `texto_vazio`, `texto_longo` ou, no rascunho, `atividade_sem_rascunho`. Nunca repete o enviado"}}


class AlvoIn(BaseModel):
    """O alvo do feedback. Nesta versao so `treino` com `atividade_id` (semana e quinzena: #756)."""

    escopo: Escopo
    atividade_id: int | None = None
    periodo_inicio: date | None = None


class EnvioIn(AlvoIn):
    texto: str


class PeriodoOut(BaseModel):
    periodo_inicio: date
    periodo_texto: str


class ResumoPeriodoOut(BaseModel):
    frases: list[str]
    sem_treinos_texto: str | None = None


class TelaFeedbackOut(BaseModel):
    escopo: Escopo
    atividade_id: int | None
    periodo_inicio: date | None
    aluno_nome: str
    alvo_texto: str  # "Corrida · ter, 25/11"
    periodos: list[PeriodoOut]  # [] no treino
    aviso_nomes: str
    limite_caracteres: int
    periodos_enviados: list[PeriodoOut]  # [] no treino
    rascunho_disponivel: bool
    sem_exemplos_texto: str | None
    resumo_periodo: ResumoPeriodoOut | None  # null no treino
    feedback_professor: list[FeedbackProfessorOut]  # so o do professor da sessao: 0 ou 1
    feedback_ia: FeedbackIaOut | None


class RascunhoOut(BaseModel):
    texto: str | None  # so o aprovado
    mensagem: str | None  # so sem texto: a frase pronta
    motivo: str | None  # so sem texto: texto_reprovado, provedor_erro, provedor_tempo_limite, provedor_nao_configurado, limite_de_chamadas, pedido_grande_demais
    sem_exemplos_texto: str | None


def _422_(codigo: str, msg: str, campo: str, onde: str = "body") -> HTTPException:
    return HTTPException(status_code=422, detail=[{"loc": [onde, campo], "msg": msg, "type": codigo}])


def _atividade_do_alvo(session: Session, atleta_id: int, alvo: AlvoIn, onde: str) -> Atividade:
    if alvo.escopo != "treino" or alvo.atividade_id is None or alvo.periodo_inicio is not None:
        raise _422_("alvo_invalido", "alvo inválido", "escopo", onde)  # semana e quinzena entram na #756
    a = session.get(Atividade, alvo.atividade_id) if 0 < alvo.atividade_id < 2**31 else None
    if a is None or a.atleta_id != atleta_id:
        raise HTTPException(status_code=404, detail="atividade não encontrada")
    return a


def _alvo_da_consulta(escopo: Escopo = Query(...), atividade_id: int | None = None, periodo_inicio: date | None = None) -> AlvoIn:
    return AlvoIn(escopo=escopo, atividade_id=atividade_id, periodo_inicio=periodo_inicio)


def _sem_exemplos_texto(session: Session, professor_id: int, agora: datetime) -> str | None:
    return None if rascunho.selecionar_exemplos(session, professor_id, agora) else SEM_EXEMPLOS_TEXTO


def _item(session: Session, professor_id: int, f, atleta_id: int) -> FeedbackProfessorOut:
    nome = session.scalar(select(Professor.nome).where(Professor.id == professor_id))
    # o fuso do aluno e o de `hoje_do_atleta`: o da atividade mais recente dele
    fuso_min = session.scalar(select(Atividade.fuso_min).where(Atividade.atleta_id == atleta_id)
                              .order_by(Atividade.inicio.desc(), Atividade.id.desc()).limit(1))
    return item_do_professor(f, nome, fuso_min, para_o_autor=True)


def _feedback_ia(session: Session, atividade: Atividade) -> FeedbackIaOut | None:
    """O "da IA" que o aluno ja pediu, so `pronto` e em dia (ADR 0004, adendo 25). O toque (`exibido_em`) e a regra de "em dia" sao da
    #755: ate la nenhum texto foi pedido, e a resposta e `null`."""
    return None


@router.get("", response_model=TelaFeedbackOut, operation_id="feedbackDoAluno", responses={**_404, **_422})
def tela(atleta_id: int, alvo: AlvoIn = Depends(_alvo_da_consulta), professor_id: int = Depends(professor_da_rota),
         session: Session = Depends(get_session), agora: datetime = Depends(agora_utc)) -> TelaFeedbackOut:
    """A tela de escrever sobre um treino: o alvo, o aviso de nomes, o teto, o que o professor ja enviou e se ha rascunho."""
    atleta: Atleta = atleta_visivel(session, professor_id, atleta_id, agora)
    a = _atividade_do_alvo(session, atleta_id, alvo, "query")
    f = svc.do_professor(session, professor_id, atleta_id, a.id)
    dia = data_local(a.inicio, a.fuso_min)
    return TelaFeedbackOut(
        escopo="treino", atividade_id=a.id, periodo_inicio=None, aluno_nome=atleta.nome,
        alvo_texto=f"{MODALIDADE_TEXTO.get(a.modalidade, 'Treino')} · {DIAS_CURTOS[dia.weekday()]}, {dia:%d/%m}",
        periodos=[], aviso_nomes=AVISO_NOMES, limite_caracteres=FEEDBACK_PROFESSOR_TREINO_MAX, periodos_enviados=[],
        rascunho_disponivel=elegivel(a), sem_exemplos_texto=_sem_exemplos_texto(session, professor_id, agora), resumo_periodo=None,
        feedback_professor=[] if f is None else [_item(session, professor_id, f, atleta_id)], feedback_ia=_feedback_ia(session, a))


@router.put("", response_model=FeedbackProfessorOut, operation_id="enviarFeedbackDoAluno", responses={**_404, **_422})
def enviar(atleta_id: int, corpo: EnvioIn, professor_id: int = Depends(professor_da_rota), conta: ContaAtual = Depends(conta_liberada),
           session: Session = Depends(get_session), agora: datetime = Depends(agora_utc)) -> FeedbackProfessorOut:
    """Envia o feedback do treino, ou edita o ja enviado (o aluno passa a ver "editado em dd/mm"). O mesmo texto nao muda nada."""
    atleta_visivel(session, professor_id, atleta_id, agora)
    a = _atividade_do_alvo(session, atleta_id, corpo, "body")
    texto = svc.normalizar(corpo.texto)
    if not texto:
        raise _422_("texto_vazio", "o texto não pode ser vazio", "texto")
    if len(texto) > FEEDBACK_PROFESSOR_TREINO_MAX:
        raise _422_("texto_longo", f"o texto passa de {FEEDBACK_PROFESSOR_TREINO_MAX} caracteres", "texto")
    f = svc.enviar(session, professor_id, atleta_id, a.id, texto, agora)
    log.info("feedback do professor: enviado conta=%s", conta.conta_id)  # so a conta: nunca professor e aluno juntos
    return _item(session, professor_id, f, atleta_id)


@router.delete("", status_code=204, operation_id="apagarFeedbackDoAluno", responses={**_404, **_422})
def apagar(atleta_id: int, alvo: AlvoIn = Depends(_alvo_da_consulta), professor_id: int = Depends(professor_da_rota),
           conta: ContaAtual = Depends(conta_liberada), session: Session = Depends(get_session), agora: datetime = Depends(agora_utc)) -> Response:
    """Apaga o feedback do professor sobre o treino (o aluno deixa de ver). `204` tambem quando ja nao havia."""
    atleta_visivel(session, professor_id, atleta_id, agora)
    a = _atividade_do_alvo(session, atleta_id, alvo, "query")
    svc.apagar(session, professor_id, atleta_id, a.id)
    log.info("feedback do professor: apagado conta=%s", conta.conta_id)
    return Response(status_code=204)


@router.post("/rascunho", response_model=RascunhoOut, operation_id="gerarRascunhoDoAluno",
             responses={**_404, **_422, 429: {"model": Muitas, "description": "10 rascunhos por hora por professor; `espere_texto`, `espere_s` e `Retry-After`"}})
def gerar_rascunho(atleta_id: int, corpo: AlvoIn, professor_id: int = Depends(professor_da_rota), conta: ContaAtual = Depends(conta_liberada),
                   session: Session = Depends(get_session), agora: datetime = Depends(agora_utc), redator: Redator = Depends(get_redator)):
    """O rascunho da IA, a pedido do professor. Nada e gravado nem enviado: o texto volta so para a tela dele."""
    atleta_visivel(session, professor_id, atleta_id, agora)
    a = _atividade_do_alvo(session, atleta_id, corpo, "body")
    if not elegivel(a):
        raise _422_("atividade_sem_rascunho", "este treino não tem rascunho", "atividade_id")
    if (espera := limite_ia.espera_s(session, conta.conta_id, "rascunho", agora)) is not None:
        return JSONResponse(status_code=429, headers={"Retry-After": str(espera)},
                            content={"detail": FRASE_LIMITE, "espere_s": espera, "espere_texto": limite_ia.espere_texto(espera)})
    inicio = time.monotonic()
    primeiro = [agora]  # a primeira volta usa o instante do pedido; as seguintes, o relogio de agora

    def momento() -> datetime:
        return primeiro.pop() if primeiro else datetime.now(timezone.utc)

    r = rascunho.gerar_rascunho(
        session, professor_id, a, redator, momento,
        conferir_acesso=lambda: atleta_visivel(session, professor_id, atleta_id, datetime.now(timezone.utc)),
        ao_chamar=lambda: limite_ia.registrar(session, conta.conta_id, "rascunho", agora))
    log.info("rascunho: conta=%s motivo=%s chamadas=%s exemplos=%s duracao_ms=%s", conta.conta_id, r.motivo, r.chamadas, r.exemplos,
             int((time.monotonic() - inicio) * 1000))
    return RascunhoOut(texto=r.texto, mensagem=None if r.texto is not None else RASCUNHO_FALHOU_TEXTO, motivo=r.motivo,
                       sem_exemplos_texto=_sem_exemplos_texto(session, professor_id, agora))
