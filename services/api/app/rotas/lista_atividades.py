"""`GET /atletas/{atleta_id}/atividades`: a lista de treinos do atleta (aba "Treinos" e tela inicial). So o atleta dono (`atleta_da_sessao`).

Item enxuto, sem dado de saude em texto (nada de check-in nem de feedback, so o ESTADO de cada um (e o selo `normal_estado`)). Paginacao por cursor (`antes_de` /
`proximo`); mais recente primeiro. Ver `app/servicos/lista_atividades.py`.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.models import MODALIDADES, Atividade
from app.db.session import get_session
from app.rotas.atividades import _duracao_hms, _pace_medio
from app.rotas.evolucao import Erro
from app.servicos import lista_atividades as svc
from app.servicos.distancia_texto import distancia_da_atividade
from app.metricas.normal_treino import normal_treino
from app.servicos.fuso import inicio_local
from app.servicos.linha_base_leitura import linha_base_resultados

router = APIRouter(prefix="/atletas/{atleta_id}/atividades", tags=["atividades"])

Modalidade = Literal[*MODALIDADES]


class ListaAtividadesItemOut(BaseModel):
    atividade_id: int
    inicio: datetime  # UTC
    data_local: str  # AAAA-MM-DD, pelo fuso da atividade
    hora_local: str  # HH:MM, pelo fuso da atividade
    modalidade: str
    subtipo: str | None
    tipo_treino: Literal["leve", "moderado", "longo", "intervalado", "fartlek"] | None
    duracao_s: float
    duracao: str  # h:mm:ss
    distancia_m: float | None
    distancia: str | None  # "10,00 km"; natacao em metros
    destaque: str | None  # frase curta pronta: "Pace médio 5:21 /km" (corrida) ou "Velocidade média 24,5 km/h" (ciclismo)
    checkin_estado: Literal["feito", "pendente", "vencido", "nao_se_aplica"]  # `vencido` nao sai mais (#727: o prazo acabou); fica no tipo por compatibilidade
    feedback_estado: Literal["pronto", "sem_checkin", "pendente", "desatualizado", "indisponivel"] | None  # sempre null desde a #755
    normal_estado: Literal["fora", "dentro", "aprendendo"] | None  # selo "normal" do treino (`normal_treino@1`, da `linha_base@3`); null sem linha de base ou sem valor


class ListaOut(BaseModel):
    atleta_id: int
    limite: int
    itens: list[ListaAtividadesItemOut]
    proximo: str | None  # passe em `antes_de` para a proxima pagina; null = acabou
    sem_checkin_total: int = 0  # treinos elegiveis sem check-in, de qualquer idade (#727); o mesmo em toda pagina
    sem_checkin_texto: str | None = None  # "3 treinos sem check-in" / "1 treino sem check-in"; nulo com 0 (a linha da aba Treinos some)


def _destaque(a: Atividade) -> str | None:
    pace = _pace_medio(a)
    if pace is not None:
        return f"Pace médio {pace} /km"
    if a.modalidade == "ciclismo" and a.distancia_m and a.distancia_m > 0 and a.duracao_s > 0:
        return f"Velocidade média {a.distancia_m / a.duracao_s * 3.6:.1f}".replace(".", ",") + " km/h"
    return None


def _item(a: Atividade, normal: str | None) -> ListaAtividadesItemOut:
    local = inicio_local(a.inicio, a.fuso_min)
    return ListaAtividadesItemOut(
        atividade_id=a.id, inicio=a.inicio, data_local=local.date().isoformat(), hora_local=local.strftime("%H:%M"),
        modalidade=a.modalidade, subtipo=a.subtipo, tipo_treino=a.tipo_treino, duracao_s=a.duracao_s, duracao=_duracao_hms(a.duracao_s),
        distancia_m=a.distancia_m, distancia=distancia_da_atividade(a.modalidade, a.distancia_m), destaque=_destaque(a),
        checkin_estado=svc.checkin_estado(a), feedback_estado=None, normal_estado=normal,  # adendo 25: sem geracao automatica, sem estado
    )


@router.get(
    "",
    response_model=ListaOut,
    operation_id="listarAtividades",
    responses={
        404: {"model": Erro, "description": "Atleta de outro (o mesmo 404 de atleta inexistente)"},
        422: {"description": "`antes_de` mal formado, `limite` fora de 1 a 100 ou `modalidade` desconhecida"},
    },
)
def listar_atividades(
    atleta_id: int,
    limite: int = Query(svc.LIMITE_PADRAO, ge=1, le=svc.LIMITE_MAX),
    antes_de: str | None = Query(None, description="cursor: o `proximo` da pagina anterior"),
    modalidade: Modalidade | None = None,
    checkin_pendente: bool = Query(False, description="so treinos que pedem check-in e ainda nao tem (de qualquer idade, #727)"),
    session: Session = Depends(get_session),
) -> ListaOut:
    """Os treinos do atleta, do mais recente para o mais antigo, `limite` por pagina."""
    try:
        cursor = None if antes_de is None else svc.ler_cursor(antes_de)
    except svc.CursorInvalido:
        raise HTTPException(status_code=422, detail=[{"loc": ["query", "antes_de"], "msg": "cursor invalido", "type": "cursor_invalido"}]) from None
    p = svc.pagina(session, atleta_id, limite, cursor, modalidade, checkin_pendente)
    bases = linha_base_resultados(session, p.atividades)  # 1 consulta de historico por pagina (sem N+1)
    normais = {i: normal_treino(b.estado, [m.estado for m in b.metricas]) for i, b in bases.items()}
    n_sem = svc.sem_checkin(session, atleta_id)
    return ListaOut(atleta_id=atleta_id, limite=limite, itens=[_item(a, normais.get(a.id)) for a in p.atividades], proximo=None if p.proximo is None else p.proximo.texto(),
                    sem_checkin_total=n_sem, sem_checkin_texto=svc.sem_checkin_texto(n_sem))
