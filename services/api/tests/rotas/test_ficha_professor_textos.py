"""Textos prontos em forma neutra nas rotas da ficha do aluno (#723), contra o oraculo da carga. Atleta e professor SINTETICOS.

O atleta le "Ainda aprendendo a sua forma"; o professor, na ficha, le "Ainda aprendendo a forma do aluno". Mesmos numeros e campos.
"""

from __future__ import annotations

import importlib.util
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db.models import Assessoria, Atividade, CheckinTreino, FeedbackTreino, Professor, VinculoProfessorAtleta
from app.db.session import get_session
from app.main import criar_app
from app.servicos import consentimento as cons
from app.servicos import conta as svc_conta
from app.servicos import professor as svc_prof
from app.servicos.texto_professor import neutralizar
from tests.acesso_de_teste import sem_login

_spec = importlib.util.spec_from_file_location("_test_carga_rotas_2", Path(__file__).with_name("test_carga.py"))
_t = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _t
_spec.loader.exec_module(_t)

AGORA = datetime(2026, 11, 29, 15, 0, tzinfo=timezone.utc)
SENHA = "uma-senha-longa-de-teste-9"
SEGUNDA_PESSOA = re.compile(r"\b(seu|sua|seus|suas|você)\b", re.IGNORECASE)


@pytest.fixture
def mundo(session):
    atleta_id = _t._atleta(session)  # a carga do oraculo (#137): treinos com carga, forma e linha de base
    ass = Assessoria(nome="Assessoria Teste")
    session.add(ass)
    session.flush()
    prof = Professor(nome="Carlos Exemplo", assessoria_id=ass.id)
    session.add(prof)
    session.flush()
    session.add(VinculoProfessorAtleta(professor_id=prof.id, atleta_id=atleta_id, consentimento_em=AGORA - timedelta(days=1), termo_versao=cons.TERMO_VIGENTE))
    svc_conta.criar_conta(session, "carlos@exemplo.com", SENHA, professor_id=prof.id)
    session.commit()
    return atleta_id, prof.id


@pytest.fixture
def clientes(session, mundo):
    app = criar_app("http://localhost:8081")
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[svc_prof.agora_utc] = lambda: AGORA
    prof = TestClient(app)
    token = prof.post("/sessao", json={"email": "carlos@exemplo.com", "senha": SENHA}).json()["token"]
    prof.headers["Authorization"] = f"Bearer {token}"
    app_atleta = sem_login(criar_app("http://localhost:8081"))
    app_atleta.dependency_overrides[get_session] = lambda: session
    return prof, TestClient(app_atleta)


def _textos(corpo, caminho=()):
    """Todo texto do corpo, com o caminho (para isentar o que o aluno escreveu)."""
    if isinstance(corpo, str):
        yield caminho, corpo
    elif isinstance(corpo, list):
        for v in corpo:
            yield from _textos(v, caminho)
    elif isinstance(corpo, dict):
        for k, v in corpo.items():
            yield from _textos(v, (*caminho, k))


def _do_aluno(caminho):
    return caminho[-1:] == ("observacao_texto",) or caminho[-2:] in (("checkin", "texto"), ("feedback", "texto"))  # escrito por alguem


def test_o_atleta_le_segunda_pessoa_e_o_professor_le_o_texto_neutro_com_os_mesmos_numeros(session, mundo, clientes):
    atleta_id, prof_id = mundo
    prof, atleta = clientes
    ids = [i for (i,) in session.execute(select(Atividade.id).order_by(Atividade.inicio))]
    achou_segunda_pessoa = 0
    for i in ids:
        do_atleta = atleta.get(f"/atletas/{atleta_id}/atividades/{i}").json()
        do_professor = prof.get(f"/professores/{prof_id}/alunos/{atleta_id}/treinos/{i}").json()
        achou_segunda_pessoa += sum(1 for c, t in _textos(do_atleta) if SEGUNDA_PESSOA.search(t) and not _do_aluno(c))
        sem_acao = {**{k: v for k, v in do_atleta.items() if k != "sugestao_garmin"}, "checkin_aberto": False, "checkin_tardio": False, "checkin_tardio_texto": None,  # o professor nao responde check-in (#727)
                    "feedback_ia": None}  # #755: nada pedido, o professor nao recebe o objeto
        assert do_professor == neutralizar(sem_acao), i  # so os textos mudam; numeros, campos e ids iguais
        assert not [t for c, t in _textos(do_professor) if SEGUNDA_PESSOA.search(t) and not _do_aluno(c)], i
    assert achou_segunda_pessoa >= 3  # o oraculo traz textos em segunda pessoa; sem eles o teste nao provaria nada


def test_os_textos_do_atleta_nao_mudam(session, mundo, clientes):
    atleta_id, _ = mundo
    _, atleta = clientes
    ids = [i for (i,) in session.execute(select(Atividade.id).order_by(Atividade.inicio))]
    corpos = [atleta.get(f"/atletas/{atleta_id}/atividades/{i}").json() for i in ids]
    assert any(SEGUNDA_PESSOA.search(t) for corpo in corpos for c, t in _textos(corpo))  # continua "sua forma", "seu normal"


def test_a_lista_de_treinos_e_a_semana_tambem_sao_neutras(session, mundo, clientes):
    atleta_id, prof_id = mundo
    prof, atleta = clientes
    lista = prof.get(f"/professores/{prof_id}/alunos/{atleta_id}/treinos?limite=100").json()
    assert lista == neutralizar(atleta.get(f"/atletas/{atleta_id}/atividades?limite=100").json())
    assert not [t for c, t in _textos(lista) if SEGUNDA_PESSOA.search(t)]
    semana = prof.get(f"/professores/{prof_id}/alunos/{atleta_id}/semana-padrao").json()
    assert not [t for c, t in _textos(semana) if SEGUNDA_PESSOA.search(t)]


def test_o_rodape_da_ia_sai_neutro_para_o_professor_e_o_texto_como_foi_escrito(session, mundo, clientes):
    """#740 e #755: o professor nao le "seus dados" na frase da API; o texto (escrito por alguem) nao e reescrito (decisao do Theo, #724)."""
    atleta_id, prof_id = mundo
    prof, atleta = clientes
    a = session.scalars(select(Atividade).order_by(Atividade.inicio)).first()
    c = CheckinTreino(atividade_id=a.id, pse=5, sensacao=3, nada_a_relatar=True, versao="checkin@1", registrado_em=AGORA, atualizado_em=AGORA)
    session.add(c)
    session.flush()
    texto = "Você correu leve e seu pace ficou estável."
    session.add(FeedbackTreino(atividade_id=c.atividade_id, checkin_id=c.id, estado="pronto", motivo=None, texto=texto, versao_fatos="fatos_treino@2", versao_prompt="feedback_prompt@1",
                               versao_checagens="checagens_feedback@1", provedor="groq", modelo="modelo-x", tentativas=1,
                               checkin_atualizado_em=c.atualizado_em, tentado_em=AGORA, exibido_em=AGORA))
    session.commit()
    do_atleta = atleta.get(f"/atletas/{atleta_id}/atividades/{a.id}").json()["feedback_ia"]
    do_prof = prof.get(f"/professores/{prof_id}/alunos/{atleta_id}/treinos/{a.id}").json()["feedback_ia"]
    assert do_atleta["rodape_texto"] == "Gerado pela IA a partir dos seus dados. Não é uma recomendação."
    assert do_prof["rodape_texto"] == "Gerado pela IA a partir dos dados do aluno. Não é uma recomendação."
    assert do_atleta["texto"] == do_prof["texto"] == texto  # o feedback sai como foi escrito para os dois
