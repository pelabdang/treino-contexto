"""Consulta e aceite do codigo de convite pelo atleta (#660, ADR 0018, itens 2, 5 e 8).

`POST /atletas/{id}/convites/consulta` (nao cria nada) e `POST /atletas/{id}/conexoes` (cria vinculo e consentimento juntos).
Entram por `atleta_da_sessao` (id de outro ou conta de professor: o 404 de sempre). O limite de falhas e por CONTA da sessao.

Formato dos erros (o app le `detail[0].type`):
- `404` `convite_invalido`, `409` `ja_conectado` e `409` `termo_desatualizado`: `{"detail": [{"loc": [...], "msg": "...", "type": "<codigo>"}]}`.
  O 404 e o mesmo, byte a byte, para codigo inexistente, vencido, usado, cancelado ou de professor sem conta ativa.
- `429`: `{"detail": "muitas tentativas", "espere_s": N, "espere_texto": "..."}` com `Retry-After`; vem ANTES de olhar o codigo.
O codigo so trafega no corpo; nunca em log, caminho ou query string. O 422 nao repete o enviado.
"""

from __future__ import annotations

import logging
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.autenticacao import ContaAtual, conta_liberada
from app.db.session import get_session
from app.rotas.checkin import RotaCheckin as _RotaSemEco
from app.rotas.consentimento import TermoOut, desfazer_como_atleta
from app.rotas.evolucao import Erro
from app.servicos import conexao as svc
from app.servicos import consentimento as cons
from app.servicos.professor import agora_utc

log = logging.getLogger(__name__)


class RotaConexoes(_RotaSemEco):
    MSG_500 = "erro ao processar o pedido"
    LOG_500 = "conexoes"


router = APIRouter(prefix="/atletas/{atleta_id}", tags=["conexoes"], route_class=RotaConexoes)


class CodigoIn(BaseModel):
    codigo: str = Field(min_length=1, max_length=40)


class AceiteConexaoIn(CodigoIn):
    termo_versao: str = Field(min_length=1, max_length=40)


class Escopo(BaseModel):
    ve: list[str]
    nao_ve: list[str]


class TermoComEscopo(TermoOut):
    escopo: Escopo


class ProfessorConsultaOut(BaseModel):
    nome: str


class ConsultaOut(BaseModel):
    professor: ProfessorConsultaOut
    termo: TermoComEscopo


class ConexaoOut(BaseModel):
    professor_id: int
    nome: str
    consentimento_em: datetime
    termo_versao: str


class Muitas(BaseModel):
    detail: str
    espere_s: int
    espere_texto: str


def _erro(status: int, tipo: str, msg: str) -> HTTPException:
    return HTTPException(status_code=status, detail=[{"loc": ["body", "codigo"], "msg": msg, "type": tipo}])


def _invalido() -> HTTPException:
    return _erro(404, "convite_invalido", "código inválido")


def _muitas(e: svc.ForcaBruta) -> JSONResponse:
    minutos = max(1, -(-e.espere_s // 60))
    return JSONResponse(status_code=429, headers={"Retry-After": str(e.espere_s)}, content={
        "detail": "muitas tentativas", "espere_s": e.espere_s, "espere_texto": f"Você pode tentar de novo em {minutos} min."})


_RESP = {
    404: {"model": Erro, "description": "`convite_invalido` (uniforme: inexistente, vencido, usado, cancelado ou de professor sem conta ativa); "
                                        "ou o 404 de sempre para atleta de outro e conta de professor. Corpo: `detail[0].type`"},
    429: {"model": Muitas, "description": "5 falhas em 15 minutos para a conta, ate com o codigo certo; `espere_s`, `espere_texto` e `Retry-After`"},
}


@router.post("/convites/consulta", response_model=ConsultaOut, operation_id="consultarConvite", responses=_RESP)
def consultar(corpo: CodigoIn, atleta_id: int, conta: ContaAtual = Depends(conta_liberada), session: Session = Depends(get_session),
              agora: datetime = Depends(agora_utc)):
    """Passo 1: o nome do professor e o termo, sem consumir o codigo. Falha conta na janela de 5 em 15 minutos."""
    try:
        c = svc.consultar(session, conta.conta_id, corpo.codigo, agora)
    except svc.ForcaBruta as e:
        log.info("convite: consulta limitada atleta=%s", atleta_id)
        return _muitas(e)
    except svc.ConviteInvalido:
        session.commit()  # grava a falha
        log.info("convite: consulta recusada atleta=%s", atleta_id)
        raise _invalido() from None
    return ConsultaOut(professor=ProfessorConsultaOut(nome=c.professor_nome),
                       termo=TermoComEscopo(versao=cons.TERMO_VIGENTE, provisorio=cons.TERMO_PROVISORIO, texto=cons.TERMO_TEXTO,
                                            escopo=Escopo(**cons.TERMO_ESCOPO)))


@router.post(
    "/conexoes", status_code=201, response_model=ConexaoOut, operation_id="aceitarConvite",
    responses={**_RESP, 409: {"model": Erro, "description": "`ja_conectado` (consentimento ativo com esse professor; o codigo nao e gasto) "
                                                              "ou `termo_desatualizado` (refazer a consulta). Corpo: `detail[0].type`"}},
)
def aceitar(corpo: AceiteConexaoIn, atleta_id: int, conta: ContaAtual = Depends(conta_liberada), session: Session = Depends(get_session),
            agora: datetime = Depends(agora_utc)):
    """Passo 2: numa transacao, usa o codigo, cria o vinculo com consentimento e acrescenta o evento `aceito`."""
    try:
        r = svc.aceitar(session, atleta_id, conta.conta_id, corpo.codigo, corpo.termo_versao, agora)
    except svc.ForcaBruta as e:
        log.info("convite: aceite limitado atleta=%s", atleta_id)
        return _muitas(e)
    except svc.ConviteInvalido:
        session.commit()  # so a falha; nada do aceite foi gravado
        log.info("convite: aceite recusado atleta=%s", atleta_id)
        raise _invalido() from None
    except svc.JaConectado:
        session.rollback()
        raise _erro(409, "ja_conectado", "você já está conectado a este professor") from None
    except svc.TermoDesatualizado:
        session.rollback()
        raise _erro(409, "termo_desatualizado", "o termo mudou: leia a versão atual") from None
    session.commit()
    log.info("convite: aceito atleta=%s professor=%s", atleta_id, r.professor_id)
    return ConexaoOut(professor_id=r.professor_id, nome=r.nome, consentimento_em=r.consentimento_em, termo_versao=r.termo_versao)


@router.delete(
    "/conexoes/{professor_id}", status_code=204, operation_id="desfazerConexao",
    responses={404: {"model": Erro, "description": "Sem conexão com esse professor, ou o 404 de sempre (atleta de outro, conta de professor)"}},
)
def desfazer(atleta_id: int, professor_id: int, session: Session = Depends(get_session), agora: datetime = Depends(agora_utc)) -> Response:
    """Desconecta (ADR 0018, item 3): apaga a conexão, sem aviso ao professor. Efeito imediato; para voltar, código novo."""
    return desfazer_como_atleta(atleta_id, professor_id, session, agora)
