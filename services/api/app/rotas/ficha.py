"""Ficha do aluno: rotas de LEITURA do professor em `/professores/{professor_id}/alunos/{atleta_id}/...` (#704, ADR 0018, item 6).

- Toda rota passa por `professor_da_rota` (o professor e o da SESSAO) e por `atleta_visivel` (o filtro unico de vinculo e consentimento). Aluno
  inexistente, de outro professor, sem consentimento, na `termo@0` ou desfeito: o MESMO `404` `atleta_nao_encontrado`, byte a byte.
- Reusam os servicos e os corpos do atleta (mesmos numeros e campos; o app nao recalcula), com os textos prontos em forma NEUTRA para o professor
  (`servicos/texto_professor.py`, #723): "o normal do aluno", "O aluno registrou dor", nunca "seu" nem "Voce". Os do atleta nao mudam. Nenhuma rota `/atletas/{id}/...` aceita o professor.
- SEM a Evolucao (a tela e as series ao longo do tempo) e SEM as conversas do atleta com o chat: nao ha rota para elas aqui.
- So le. Corrigir o tipo continua no `PUT /professores/{id}/tipos-de-treino`; check-in, upload e semana-padrao gravam so pelo atleta.
- Nada de nome, treino ou texto do aluno em log; so o `conta_id` (nunca professor e aluno juntos: diria quem consultou quem).
"""

from __future__ import annotations

import logging
from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.autenticacao import ContaAtual, conta_liberada
from app.db.models import Atividade, CheckinTreino, VinculoProfessorAtleta
from app.db.session import get_session
from app.explicacao import ferramentas_chat as fc
from app.rotas import atividades as r_atividades
from app.rotas import carga as r_carga
from app.rotas import feedback_leituras
from app.rotas import lista_atividades as r_lista
from app.rotas import semana_padrao as r_semana
from app.rotas.checkin import AtalhoOut
from app.rotas.evolucao import Erro
from app.rotas.professor import RotaProfessor
from app.servicos import checkin as checkin_svc
from app.servicos import conexoes_vivas as vivas
from app.servicos import texto_professor
from app.servicos import consentimento as cons
from app.servicos.fuso import FUSO_PADRAO, data_local
from app.servicos.professor import atleta_visivel, agora_utc, professor_da_rota

log = logging.getLogger(__name__)

router = APIRouter(prefix="/professores/{professor_id}/alunos/{atleta_id}", tags=["ficha do aluno"], route_class=RotaProfessor)

JANELA_DIAS = 14
PERIODO_TEXTO = f"Últimos {JANELA_DIAS} dias"
SEM_TREINOS_TEXTO = "Ainda não há treinos. Quando o primeiro for sincronizado, ele aparece aqui."
# Tamanho maximo das frases prontas novas (a spec da Lia, 390 pt; o teste confere).
MAX_PERIODO_TEXTO = 24
MAX_SEM_TREINOS_TEXTO = 80
MAX_ATUALIZADA_TEXTO = 32

_404 = {"model": Erro, "description": "Aluno inexistente, de outro professor, sem consentimento ou desfeito (`atleta_nao_encontrado`, uniforme)"}


class NoiteMedidaOut(BaseModel):
    chave: str
    rotulo: str
    estado: str
    valor_texto: str | None = None
    normal_texto: str | None = None
    diferenca_texto: str | None = None
    texto: str


class NoiteOut(BaseModel):
    data_texto: str
    medidas: list[NoiteMedidaOut]


class RecuperacaoResumoOut(BaseModel):
    versao: str
    estado: str  # `ok` ou `sem_dados`
    motivo_texto: str | None = None  # so em `sem_dados`: "Sem sono, VFC nem FC de repouso importados nesse período."
    noites: list[NoiteOut]  # da mais nova para a mais antiga


class CheckinResumoOut(BaseModel):
    atividade_id: int
    data_texto: str  # "qua, 25/11"
    modalidade: str
    pse_texto: str
    sensacao_texto: str
    atalhos: list[AtalhoOut]
    observacao_texto: str | None = None  # o que o aluno escreveu; o `termo@1` diz que o professor a ve


class ResumoOut(BaseModel):
    atleta_id: int
    nome: str
    conectado_texto: str  # "Conectado desde 10/11/26"
    periodo_texto: str  # "Últimos 14 dias"
    sem_treinos: bool  # o aluno nunca sincronizou um treino
    sem_treinos_texto: str | None = None  # so com `sem_treinos`
    ultimo_treino_texto: str  # o mesmo da lista de Alunos
    carga: r_carga.CargaSerieOut  # os ultimos 14 dias da serie (o mesmo corpo de `GET /atletas/{id}/carga?ultimos=14`)
    recuperacao: RecuperacaoResumoOut
    checkins_recentes: list[CheckinResumoOut]  # os dos ultimos 14 dias, do mais novo ao mais antigo


class SemanaPadraoFichaOut(r_semana.SemanaPadraoOut):
    atualizada_texto: str | None = None  # "Atualizada em 10/11/26" (a vigencia em uso); nulo sem plano


def _neutro(modelo):
    """Os textos prontos do atleta ("seu normal", "Voce registrou dor") em forma neutra para o professor (#723); numeros e campos iguais."""
    return type(modelo).model_validate(texto_professor.neutralizar(modelo.model_dump(mode="json")))


def _visivel(session: Session, professor_id: int, atleta_id: int, agora: datetime):
    return atleta_visivel(session, professor_id, atleta_id, agora)


@router.get("/resumo", response_model=ResumoOut, operation_id="resumoDoAluno", responses={404: _404})
def resumo(atleta_id: int, professor_id: int = Depends(professor_da_rota), session: Session = Depends(get_session),
           agora: datetime = Depends(agora_utc), conta: ContaAtual = Depends(conta_liberada)) -> ResumoOut:
    """O resumo dos ultimos 14 dias: carga e forma, recuperacao e check-ins, com os textos de dado do atleta."""
    atleta = _visivel(session, professor_id, atleta_id, agora)
    vinculo = session.get(VinculoProfessorAtleta, (professor_id, atleta_id))
    hoje = agora.astimezone(FUSO_PADRAO).date()
    desde = hoje - timedelta(days=JANELA_DIAS - 1)
    carga = r_carga.carga_do_atleta(atleta_id=atleta_id, inicio=None, fim=None, ultimos=JANELA_DIAS, session=session, agora=agora)
    rec = fc.recuperacao_noites(session, atleta_id, None, desde.isoformat(), hoje.isoformat(), agora)
    tem_treino = session.scalar(select(Atividade.id).where(Atividade.atleta_id == atleta_id).limit(1)) is not None
    q = (select(Atividade).join(CheckinTreino, CheckinTreino.atividade_id == Atividade.id)
         .where(Atividade.atleta_id == atleta_id, Atividade.inicio >= datetime.combine(desde - timedelta(days=1), datetime.min.time(), tzinfo=agora.tzinfo))
         .options(joinedload(Atividade.checkin)).order_by(Atividade.inicio.desc(), Atividade.id.desc()))
    checkins = []
    for a in session.scalars(q).unique():
        dia = data_local(a.inicio, a.fuso_min)
        if not desde <= dia <= hoje:
            continue
        ch = a.checkin
        checkins.append(CheckinResumoOut(
            atividade_id=a.id, data_texto=f"{vivas.DIAS_CURTOS[dia.weekday()]}, {dia:%d/%m}", modalidade=a.modalidade,
            pse_texto=checkin_svc.PSE_ANCORA.get(ch.pse, str(ch.pse)), sensacao_texto=checkin_svc.SENSACAO_TEXTO[ch.sensacao],
            atalhos=[AtalhoOut(chave=k, texto=checkin_svc.ATALHO_TEXTO[k]) for k in checkin_svc.ATALHO_TEXTO if getattr(ch, k)],
            observacao_texto=ch.texto or None))
    log.info("ficha: resumo conta=%s", conta.conta_id)  # so a conta: professor e aluno juntos diriam quem consultou quem
    return _neutro(ResumoOut(
        atleta_id=atleta_id, nome=atleta.nome, conectado_texto=cons.conectado_texto(vinculo.consentimento_em), periodo_texto=PERIODO_TEXTO,
        sem_treinos=not tem_treino, sem_treinos_texto=None if tem_treino else SEM_TREINOS_TEXTO,
        ultimo_treino_texto=vivas.ultimo_treino_texto(session, atleta_id, agora), carga=carga,
        recuperacao=RecuperacaoResumoOut(versao=rec["versao"], estado=rec["estado"], motivo_texto=rec.get("motivo_texto"),
                                         noites=[NoiteOut(**n) for n in rec.get("noites", [])]),
        checkins_recentes=checkins))


@router.get("/treinos", response_model=r_lista.ListaOut, operation_id="treinosDoAluno", responses={404: _404})
def treinos(
    atleta_id: int,
    limite: int = Query(r_lista.svc.LIMITE_PADRAO, ge=1, le=r_lista.svc.LIMITE_MAX),
    antes_de: str | None = Query(None, description="cursor: o `proximo` da pagina anterior"),
    modalidade: r_lista.Modalidade | None = None,
    professor_id: int = Depends(professor_da_rota),
    session: Session = Depends(get_session),
    agora: datetime = Depends(agora_utc),
) -> r_lista.ListaOut:
    """Os treinos do aluno, do mais recente para o mais antigo: o mesmo corpo e os mesmos filtros de `GET /atletas/{id}/atividades`."""
    _visivel(session, professor_id, atleta_id, agora)
    return _neutro(r_lista.listar_atividades(atleta_id=atleta_id, limite=limite, antes_de=antes_de, modalidade=modalidade, checkin_pendente=False, session=session))


@router.get("/treinos/{atividade_id}", response_model=r_atividades.AtividadeOut, operation_id="treinoDoAluno",
            response_model_exclude={"sugestao_garmin"},  # a sugestao do Garmin e so do atleta (adendo 2 da ADR 0012, item 6.5): a chave nem sai
            dependencies=[Depends(r_atividades._sem_cache)],
            responses={404: {"model": Erro, "description": "Aluno uniforme (`atleta_nao_encontrado`) ou treino que nao e dele (`atividade não encontrada`)"}})
def treino(atleta_id: int, atividade_id: int, professor_id: int = Depends(professor_da_rota), session: Session = Depends(get_session),
           agora: datetime = Depends(agora_utc)) -> r_atividades.AtividadeOut:
    """Um treino do aluno: o mesmo corpo de `GET /atletas/{id}/atividades/{id}` (clima, esforcos, carga, check-in, feedback, linha de base)."""
    _visivel(session, professor_id, atleta_id, agora)
    # O professor nao responde check-in: os campos de acao do atleta (e a linha de apoio "Responda pelo que voce lembra") nao se aplicam (#727).
    t = r_atividades.buscar_atividade(atleta_id=atleta_id, atividade_id=atividade_id, session=session)
    t = _neutro(t.model_copy(update={"checkin_aberto": False, "checkin_tardio": False, "checkin_tardio_texto": None, "sugestao_garmin": None}))
    # Depois da neutralizacao: o texto do professor e o da IA nao se reescrevem, e o professor so le o dele (adendo 25).
    return t.model_copy(update=feedback_leituras.do_professor(session, session.get(Atividade, atividade_id), professor_id))


@router.get("/semana-padrao", response_model=SemanaPadraoFichaOut, operation_id="semanaPadraoDoAluno", responses={404: _404})
def semana_padrao(atleta_id: int, em: date | None = None, professor_id: int = Depends(professor_da_rota), session: Session = Depends(get_session),
                  agora: datetime = Depends(agora_utc)) -> SemanaPadraoFichaOut:
    """A semana-padrao do aluno (so leitura; quem grava e o atleta), com o texto pronto "Atualizada em 10/11/26"."""
    _visivel(session, professor_id, atleta_id, agora)
    base = r_semana.semana_padrao_do_atleta(atleta_id=atleta_id, em=em, session=session)
    texto = None if base.vigente is None else f"Atualizada em {base.vigente.vigente_desde:%d/%m/%y}"
    return _neutro(SemanaPadraoFichaOut(**base.model_dump(), atualizada_texto=texto))
