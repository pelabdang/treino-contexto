"""`importar_fit` grava a sugestao do Garmin (adendo 2 da ADR 0012, itens 3 a 6). FIT sinteticos em memoria, `FIT_DIR` em `tmp_path`."""

from datetime import datetime, timedelta, timezone

import pytest
from app.db.models import CHECKIN_VERSAO, Atividade, Atleta, CheckinSugestaoGarmin, CheckinTreino
from app.ingestao.importacao import importar_fit
from fit_tool.profile.profile_type import Sport
from sqlalchemy import func, select
from tests.fit_esforco import fit_com_esforco

INICIO = datetime(2025, 4, 2, 8, 0, tzinfo=timezone.utc)


@pytest.fixture
def atleta(session):
    a = Atleta(nome="Atleta Ficticio")
    session.add(a)
    session.commit()
    return a


@pytest.fixture
def pasta(tmp_path):
    return tmp_path / "fit"


def _sug(session, atividade_id):
    return session.scalars(select(CheckinSugestaoGarmin).where(CheckinSugestaoGarmin.atividade_id == atividade_id)).first()


def _n_sug(session):
    return session.scalar(select(func.count()).select_from(CheckinSugestaoGarmin))


def _checkin(session, atividade_id):
    c = CheckinTreino(atividade_id=atividade_id, pse=3, sensacao=2, nada_a_relatar=True, dor=False, cansaco=False,
                      sono_ruim=False, calor=False, trabalho_estresse=False, texto=None, versao=CHECKIN_VERSAO,
                      registrado_em=INICIO, atualizado_em=INICIO)
    session.add(c)
    session.commit()
    return c


def test_70_e_75_viram_pse_7_e_sensacao_4(session, atleta, pasta):
    r = importar_fit(session, atleta.id, fit_com_esforco(INICIO, rpe=70, feel=75), pasta)
    s = _sug(session, r.atividade_id)
    assert (s.pse, s.sensacao, s.origem, s.versao) == (7, 4, "fit", "esforco_garmin@1")
    assert s.lida_em is not None
    assert r.sugestao == "gravada"


def test_nunca_escreve_em_checkin_treino(session, atleta, pasta):
    importar_fit(session, atleta.id, fit_com_esforco(INICIO, rpe=70, feel=75), pasta)
    assert session.scalar(select(func.count()).select_from(CheckinTreino)) == 0


def test_fit_sem_os_campos_fica_sem_sugestao(session, atleta, pasta):
    r = importar_fit(session, atleta.id, fit_com_esforco(INICIO), pasta)
    assert _n_sug(session) == 0
    assert r.sugestao == "sem_valor"


def test_esforco_zero_e_ausente(session, atleta, pasta):
    r = importar_fit(session, atleta.id, fit_com_esforco(INICIO, rpe=0), pasta)
    assert _n_sug(session) == 0 and r.sugestao == "sem_valor"


@pytest.mark.parametrize("rpe,feel", [(55, None), (110, None), (None, 30), (None, 99), (55, 10)])
def test_fora_da_escala_nao_grava(session, atleta, pasta, rpe, feel):
    r = importar_fit(session, atleta.id, fit_com_esforco(INICIO, rpe=rpe, feel=feel), pasta)
    assert _n_sug(session) == 0 and r.sugestao == "fora_da_escala"


@pytest.mark.parametrize("rpe,feel,pse,sens", [(70, 30, 7, None), (55, 75, None, 4), (0, 100, None, 5), (100, None, 10, None)])
def test_um_valido_e_outro_nao_grava_so_o_valido(session, atleta, pasta, rpe, feel, pse, sens):
    r = importar_fit(session, atleta.id, fit_com_esforco(INICIO, rpe=rpe, feel=feel), pasta)
    s = _sug(session, r.atividade_id)
    assert (s.pse, s.sensacao) == (pse, sens)
    assert r.sugestao == "gravada"


def test_reenviar_o_mesmo_fit_nao_muda_o_banco(session, atleta, pasta):
    conteudo = fit_com_esforco(INICIO, rpe=70, feel=75)
    r1 = importar_fit(session, atleta.id, conteudo, pasta)
    antes = _sug(session, r1.atividade_id)
    id_, lida = antes.id, antes.lida_em
    r2 = importar_fit(session, atleta.id, conteudo, pasta)
    depois = _sug(session, r2.atividade_id)
    assert _n_sug(session) == 1
    assert (depois.id, depois.pse, depois.sensacao, depois.lida_em) == (id_, 7, 4, lida)


def test_sem_checkin_valor_novo_valido_atualiza(session, atleta, pasta):
    r = importar_fit(session, atleta.id, fit_com_esforco(INICIO, rpe=70, feel=75), pasta)
    importar_fit(session, atleta.id, fit_com_esforco(INICIO, rpe=50, feel=75, serie=2), pasta)  # casa pela regra dos 60 s
    s = _sug(session, r.atividade_id)
    assert (s.pse, s.sensacao) == (5, 4)
    assert _n_sug(session) == 1


def test_sem_checkin_ausente_ou_fora_da_escala_nao_apaga(session, atleta, pasta):
    r = importar_fit(session, atleta.id, fit_com_esforco(INICIO, rpe=70, feel=75), pasta)
    r2 = importar_fit(session, atleta.id, fit_com_esforco(INICIO, serie=2), pasta)
    assert r2.atividade_id == r.atividade_id and r2.sugestao == "sem_valor"
    r3 = importar_fit(session, atleta.id, fit_com_esforco(INICIO, rpe=55, feel=30, serie=3), pasta)
    assert r3.sugestao == "fora_da_escala"
    s = _sug(session, r.atividade_id)
    assert (s.pse, s.sensacao) == (7, 4)


def test_um_campo_novo_valido_mantem_o_outro_que_havia(session, atleta, pasta):
    r = importar_fit(session, atleta.id, fit_com_esforco(INICIO, rpe=70, feel=75), pasta)
    importar_fit(session, atleta.id, fit_com_esforco(INICIO, rpe=90, serie=2), pasta)
    s = _sug(session, r.atividade_id)
    assert (s.pse, s.sensacao) == (9, 4)


def test_checkin_respondido_nao_toca_sugestao_nem_checkin(session, atleta, pasta):
    conteudo = fit_com_esforco(INICIO, rpe=70, feel=75)
    r = importar_fit(session, atleta.id, conteudo, pasta)
    c = _checkin(session, r.atividade_id)
    foto_sug = (_sug(session, r.atividade_id).pse, _sug(session, r.atividade_id).sensacao, _sug(session, r.atividade_id).lida_em)
    foto_check = (c.pse, c.sensacao, c.registrado_em, c.atualizado_em, c.texto, c.nada_a_relatar)
    r2 = importar_fit(session, atleta.id, fit_com_esforco(INICIO, rpe=20, feel=0, serie=2), pasta)
    assert r2.sugestao == "nao_se_aplica"
    s = _sug(session, r.atividade_id)
    assert (s.pse, s.sensacao, s.lida_em) == foto_sug
    c2 = session.scalars(select(CheckinTreino)).one()
    assert (c2.pse, c2.sensacao, c2.registrado_em, c2.atualizado_em, c2.texto, c2.nada_a_relatar) == foto_check


def test_checkin_respondido_nao_cria_sugestao_nova(session, atleta, pasta):
    r = importar_fit(session, atleta.id, fit_com_esforco(INICIO), pasta)
    _checkin(session, r.atividade_id)
    importar_fit(session, atleta.id, fit_com_esforco(INICIO, rpe=70, feel=75, serie=2), pasta)
    assert _n_sug(session) == 0


def test_checkin_respondido_nao_apaga_sugestao_existente(session, atleta, pasta):
    r = importar_fit(session, atleta.id, fit_com_esforco(INICIO, rpe=70, feel=75), pasta)
    _checkin(session, r.atividade_id)
    importar_fit(session, atleta.id, fit_com_esforco(INICIO, serie=2), pasta)
    assert _sug(session, r.atividade_id) is not None


# ---------- multiesporte: pai, partes e troca ----------

PAI = INICIO
NATACAO = INICIO + timedelta(minutes=1)
TROCA = INICIO + timedelta(minutes=30)
CORRIDA = INICIO + timedelta(minutes=35)


def _pai(**k):
    return fit_com_esforco(PAI, sport=Sport.MULTISPORT, duracao_s=3600.0, serie=10, **k)


def _parte(inicio, serie, **k):
    return fit_com_esforco(inicio, sport=Sport.SWIMMING, duracao_s=600.0, serie=serie, **k)


def test_pai_e_troca_sem_sugestao(session, atleta, pasta):
    r1 = importar_fit(session, atleta.id, _pai(rpe=70, feel=75), pasta)
    r2 = importar_fit(session, atleta.id, fit_com_esforco(TROCA, sport=Sport.TRANSITION, duracao_s=60.0, serie=11, rpe=70, feel=75), pasta)
    assert (r1.sugestao, r2.sugestao) == ("nao_se_aplica", "nao_se_aplica")
    assert _n_sug(session) == 0


def test_parte_depois_do_pai_sem_sugestao(session, atleta, pasta):
    importar_fit(session, atleta.id, _pai(), pasta)
    r = importar_fit(session, atleta.id, _parte(NATACAO, 12, rpe=70, feel=75), pasta)
    assert r.sugestao == "nao_se_aplica"
    assert _n_sug(session) == 0


def test_parte_antes_do_pai_perde_a_sugestao_quando_o_pai_chega(session, atleta, pasta):
    r = importar_fit(session, atleta.id, _parte(NATACAO, 12, rpe=70, feel=75), pasta)
    assert _n_sug(session) == 1
    importar_fit(session, atleta.id, _pai(rpe=70), pasta)
    assert _n_sug(session) == 0
    assert session.get(Atividade, r.atividade_id) is not None


def test_pai_chegando_nao_apaga_sugestao_de_treino_fora_do_intervalo(session, atleta, pasta):
    fora = INICIO + timedelta(days=1)
    r = importar_fit(session, atleta.id, _parte(fora, 13, rpe=70), pasta)
    importar_fit(session, atleta.id, _pai(), pasta)
    assert _sug(session, r.atividade_id) is not None


def test_pai_chegando_nao_apaga_sugestao_com_checkin(session, atleta, pasta):
    r = importar_fit(session, atleta.id, _parte(NATACAO, 12, rpe=70), pasta)
    _checkin(session, r.atividade_id)
    importar_fit(session, atleta.id, _pai(), pasta)
    assert _sug(session, r.atividade_id) is not None


def test_dois_atletas_nao_se_misturam(session, atleta, pasta):
    outro = Atleta(nome="Outro Ficticio")
    session.add(outro)
    session.commit()
    r = importar_fit(session, atleta.id, _parte(NATACAO, 12, rpe=70), pasta)
    importar_fit(session, outro.id, _pai(), pasta)
    assert _sug(session, r.atividade_id) is not None
