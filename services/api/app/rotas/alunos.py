"""Alunos do professor (#661, ADR 0018, item 8): `GET /professores/{id}/alunos` e `DELETE /professores/{id}/alunos/{atleta_id}`.

Entram por `professor_da_rota` (404 uniforme) e leem so pelo filtro unico de vinculo e consentimento. Sem rotas de leitura do aluno
(ficha, treinos, check-ins): sao da Meta 16. O log leva so ids; nunca o nome do aluno.
"""

from __future__ import annotations

import logging
from datetime import datetime

from fastapi import Depends, HTTPException, Response, APIRouter
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.autenticacao import ContaAtual, conta_liberada
from app.db.session import get_session
from app.rotas.evolucao import Erro
from app.rotas.professor import RotaProfessor
from app.servicos import conexoes_vivas as vivas
from app.servicos.professor import ATLETA_NAO_ENCONTRADO, agora_utc, professor_da_rota

log = logging.getLogger(__name__)

router = APIRouter(prefix="/professores/{professor_id}/alunos", tags=["professor"], route_class=RotaProfessor)


class AlunoConectadoOut(BaseModel):
    atleta_id: int
    nome: str
    conectado_desde: datetime  # o `consentimento_em`
    conectado_texto: str  # pronto: "Conectado desde 10/11/26" (data local)
    ultimo_treino_texto: str  # sempre preenchido e pronto: "Último treino: ter, 25/11" ou "Sem treino nos últimos 14 dias"


@router.get("", response_model=list[AlunoConectadoOut], operation_id="alunosDoProfessor")
def alunos(professor_id: int = Depends(professor_da_rota), session: Session = Depends(get_session), agora: datetime = Depends(agora_utc)):
    """Lista direta (sem envelope) das conexões vivas, em ordem de nome."""
    return [AlunoConectadoOut(**a.__dict__) for a in vivas.alunos_do_professor(session, professor_id, agora)]


@router.delete(
    "/{atleta_id}", status_code=204, operation_id="desfazerAluno",
    responses={404: {"model": Erro, "description": "Aluno inexistente ou fora do vínculo e consentimento (`atleta_nao_encontrado`, uniforme)"}},
)
def desfazer(atleta_id: int, professor_id: int = Depends(professor_da_rota), session: Session = Depends(get_session),
             agora: datetime = Depends(agora_utc), conta: ContaAtual = Depends(conta_liberada)) -> Response:
    """Desfaz a conexão (ADR 0018, item 3): apaga o vínculo, acrescenta `desfeito_pelo_professor` e apaga as conversas do chat do professor sobre o aluno."""
    try:
        vivas.desfazer(session, atleta_id, professor_id, "professor", agora)
    except vivas.ConexaoInexistente:
        session.rollback()
        raise HTTPException(status_code=404, detail=ATLETA_NAO_ENCONTRADO["detail"]) from None
    session.commit()
    log.info("aluno desfeito pelo professor: conta=%s", conta.conta_id)  # so a conta: o par professor e aluno diria quem acompanhava quem
    return Response(status_code=204)
