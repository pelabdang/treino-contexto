"""Regras de codigo em volta da migracao 0023 (#753, ADR 0019): quem apaga o que, e o upsert por atividade. Tudo sintetico."""

from datetime import date, datetime, timedelta, timezone

import pytest
from app.db.models import (
    Assessoria, Atividade, Atleta, CheckinTreino, Conta, FeedbackProfessor, FeedbackTreino, Professor, UsoIa,
    VinculoProfessorAtleta,
)
from app.servicos import checkin as svc_checkin
from app.servicos import conta as svc_conta
from app.servicos import exclusao
from app.servicos.conexoes_vivas import desfazer
from app.servicos.feedback import Versoes, _gravar
from app.servicos.recuperacao_banco import apagar_recuperacao_do_atleta
from sqlalchemy import func, select

AGORA = datetime(2026, 12, 7, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def atleta(session):
    a = Atleta(nome="Atleta Teste")
    session.add(a)
    session.commit()
    return a


def _atividade(session, atleta, fonte_id):
    at = Atividade(atleta_id=atleta.id, fonte="t", fonte_id=fonte_id, modalidade="corrida", inicio=AGORA, duracao_s=1800.0)
    session.add(at)
    session.flush()
    return at


def _checkin(session, at):
    c = CheckinTreino(atividade_id=at.id, pse=5, sensacao=3, nada_a_relatar=True, versao="checkin@1",
                      registrado_em=AGORA, atualizado_em=AGORA)
    session.add(c)
    session.flush()
    return c


def _feedback(session, at, c=None, **kw):
    fb = FeedbackTreino(atividade_id=at.id, checkin_id=c.id if c else None, checkin_atualizado_em=AGORA if c else None,
                        estado="pronto", texto="Texto sintetico.", versao_fatos="fatos_treino@3", versao_prompt="p",
                        versao_checagens="c", provedor="falso", modelo="falso", tentado_em=AGORA, **kw)
    session.add(fb)
    session.commit()
    return fb


def _com_e_sem_checkin(session, atleta, **kw):
    com, sem = _atividade(session, atleta, "com"), _atividade(session, atleta, "sem")
    c = _checkin(session, com)
    _feedback(session, com, c, **kw)
    _feedback(session, sem, **kw)
    return com, sem


def _de_quais(session):
    return sorted(session.scalars(select(FeedbackTreino.atividade_id)))


def test_apagar_o_checkin_apaga_o_feedback_gerado_dele_e_deixa_o_sem_checkin(session, atleta):
    com, sem = _com_e_sem_checkin(session, atleta)
    session.expire_all()
    assert svc_checkin.apagar_checkin(session, com.id)
    assert _de_quais(session) == [sem.id]


def test_apagar_todos_os_checkins_do_atleta_conta_so_o_feedback_deles(session, atleta):
    _, sem = _com_e_sem_checkin(session, atleta)
    assert svc_checkin.apagar_checkins_e_feedbacks_do_atleta(session, atleta.id) == (1, 1)
    assert _de_quais(session) == [sem.id]


def test_apagar_a_recuperacao_leva_tambem_o_feedback_sem_checkin_que_a_usou(session, atleta):
    _com_e_sem_checkin(session, atleta, recuperacao_importada_em=AGORA)
    assert apagar_recuperacao_do_atleta(session, atleta.id) == (0, 2)
    assert _de_quais(session) == []


def test_excluir_a_conta_leva_o_feedback_sem_checkin(session, atleta, tmp_path):
    _com_e_sem_checkin(session, atleta)
    r = exclusao.excluir_atleta(session, atleta.id, tmp_path)
    assert r.linhas["feedback_treino"] == 2 and _de_quais(session) == []


def test_gerar_com_checkin_reaproveita_a_linha_feita_sem_ele(session, atleta):
    at = _atividade(session, atleta, "x")
    antigo = _feedback(session, at, exibido_em=AGORA)
    c = _checkin(session, at)
    session.commit()
    _gravar(session, at.id, c.id, c.atualizado_em, estado="pronto", motivo=None, texto="Texto novo.", provedor="falso", modelo="falso",
            versoes=Versoes("fatos_treino@3", "p", "c"), agora=AGORA)
    session.expire_all()
    (fb,) = session.scalars(select(FeedbackTreino)).all()
    assert (fb.id, fb.checkin_id, fb.texto, fb.tentativas) == (antigo.id, c.id, "Texto novo.", 1)
    assert c.feedback is fb


def test_desconectar_nao_apaga_o_que_o_professor_escreveu(session, atleta):
    ass = Assessoria(nome="Assessoria Teste")
    session.add(ass)
    session.flush()
    prof = Professor(nome="Professor Teste", assessoria_id=ass.id)
    session.add(prof)
    session.flush()
    session.add(VinculoProfessorAtleta(professor_id=prof.id, atleta_id=atleta.id, consentimento_em=AGORA - timedelta(days=1)))
    session.add(FeedbackProfessor(professor_id=prof.id, atleta_id=atleta.id, escopo="semana", periodo_inicio=date(2026, 11, 30),
                                  texto="Texto sintetico.", enviado_em=AGORA, atualizado_em=AGORA))
    session.commit()
    desfazer(session, atleta.id, prof.id, "atleta", AGORA)
    session.commit()
    assert session.scalar(select(func.count()).select_from(FeedbackProfessor)) == 1


def test_a_limpeza_apaga_o_uso_da_ia_com_mais_de_um_dia(session, atleta):
    conta = Conta(email="a@exemplo.test", senha_hash="h", atleta_id=atleta.id)
    session.add(conta)
    session.flush()
    for horas in (1, 23, 25, 48):
        session.add(UsoIa(conta_id=conta.id, tipo="feedback_ia", ocorrida_em=AGORA - timedelta(hours=horas)))
    session.commit()
    assert svc_conta.limpar_expiradas(session, AGORA) == (0, 0)  # o retorno nao muda
    session.commit()
    assert session.scalar(select(func.count()).select_from(UsoIa)) == 2
