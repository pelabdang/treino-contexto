"""Ficha do aluno: rotas de leitura do professor (#704, ADR 0018, item 6). Professor e alunos SINTETICOS, com sessao de verdade."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.db.models import Assessoria, Atividade, Atleta, CheckinSugestaoGarmin, CheckinTreino, Professor, VinculoProfessorAtleta
from app.db.session import get_session
from app.main import criar_app
from app.rotas import ficha
from app.servicos import consentimento as cons
from app.servicos import conta as svc_conta
from app.servicos import convite as svc_convite
from app.servicos import professor as svc_prof

AGORA = datetime(2026, 11, 29, 15, 0, tzinfo=timezone.utc)  # domingo
SENHA = "uma-senha-longa-de-teste-9"
ANA, BIA, CAIO, DUDA = 1, 2, 3, 4  # atletas
PAULO, LIA = 1, 2  # professores
SUFIXOS = ["resumo", "treinos", "treinos/{a}", "semana-padrao"]


@pytest.fixture
def client(session):
    session.add(Assessoria(id=1, nome="Assessoria Teste"))
    session.add_all([Professor(id=PAULO, assessoria_id=1, nome="Carlos Exemplo"), Professor(id=LIA, assessoria_id=1, nome="Marina Teste")])
    session.add_all([Atleta(id=i, assessoria_id=1, nome=n) for i, n in ((ANA, "Ana Modelo"), (BIA, "Bruno Exemplo"), (CAIO, "Caio Aluno"),
                                                                       (DUDA, "Duda Aluna"))])
    session.flush()
    for email, kw in (("ana@exemplo.com", dict(atleta_id=ANA)), ("bia@exemplo.com", dict(atleta_id=BIA)),
                      ("paulo@exemplo.com", dict(professor_id=PAULO)), ("lia@exemplo.com", dict(professor_id=LIA))):
        svc_conta.criar_conta(session, email, SENHA, **kw)
    session.commit()
    app = criar_app("http://localhost:8081")
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[svc_prof.agora_utc] = lambda: AGORA
    return TestClient(app, raise_server_exceptions=False)


def _h(client, quem):
    r = client.post("/sessao", json={"email": f"{quem}@exemplo.com", "senha": SENHA})
    return {"Authorization": f"Bearer {r.json()['token']}"}


def _conectar(client, session, quem, atleta_id, professor_id):
    c = svc_convite.criar(session, professor_id, None, AGORA - timedelta(minutes=5))
    session.commit()
    r = client.post(f"/atletas/{atleta_id}/conexoes", json={"codigo": c.codigo, "termo_versao": cons.TERMO_VIGENTE}, headers=_h(client, quem))
    assert r.status_code == 201, r.text


def _treino(session, atleta_id, dias_atras, fonte_id, *, checkin_texto=None, dor=False):
    a = Atividade(atleta_id=atleta_id, fonte="t", fonte_id=fonte_id, modalidade="corrida", inicio=AGORA - timedelta(days=dias_atras),
                  duracao_s=1800, distancia_m=5000.0, fuso_min=-180)
    session.add(a)
    session.flush()
    if checkin_texto is not None or dor:
        session.add(CheckinTreino(atividade_id=a.id, pse=7, sensacao=3, nada_a_relatar=False, dor=dor, cansaco=False, sono_ruim=False, calor=False,
                                  trabalho_estresse=False, texto=checkin_texto, versao="checkin@1", registrado_em=AGORA, atualizado_em=AGORA))
    session.commit()
    return a.id


def _url(atleta_id, sufixo, professor_id=PAULO, **kw):
    return f"/professores/{professor_id}/alunos/{atleta_id}/" + sufixo.format(**kw)


@pytest.fixture
def com_ana(client, session):
    _conectar(client, session, "ana", ANA, PAULO)
    return _treino(session, ANA, 2, "a1", checkin_texto="Perna pesada na subida", dor=True)


# ---------- o que o professor ve ----------

def test_resumo_traz_os_textos_prontos_dos_ultimos_14_dias(client, session, com_ana):
    _treino(session, ANA, 30, "a-velho", checkin_texto="Treino antigo, fora da janela")
    r = client.get(_url(ANA, "resumo"), headers=_h(client, "paulo"))
    assert r.status_code == 200
    j = r.json()
    assert (j["atleta_id"], j["nome"], j["periodo_texto"]) == (ANA, "Ana Modelo", "Últimos 14 dias")
    assert j["conectado_texto"] == "Conectado desde 29/11/26" and j["sem_treinos"] is False and j["sem_treinos_texto"] is None
    assert j["ultimo_treino_texto"] == "Último treino: sex, 27/11"
    assert j["carga"]["atleta_id"] == ANA and len(j["carga"]["dias"]) <= 14
    assert j["recuperacao"]["estado"] == "sem_dados" and j["recuperacao"]["noites"] == []
    assert j["recuperacao"]["motivo_texto"] == "Sem sono, VFC nem FC de repouso importados nesse período."
    assert [c["observacao_texto"] for c in j["checkins_recentes"]] == ["Perna pesada na subida"]  # o do dia 30 atras ficou de fora
    c = j["checkins_recentes"][0]
    assert (c["data_texto"], c["modalidade"], c["sensacao_texto"]) == ("sex, 27/11", "corrida", "normal")
    assert [a["chave"] for a in c["atalhos"]] == ["dor"] and c["atalhos"][0]["texto"] == "Dor"


def test_resumo_de_aluno_sem_treinos_traz_o_texto_do_estado_vazio(client, session):
    _conectar(client, session, "bia", BIA, PAULO)
    j = client.get(_url(BIA, "resumo"), headers=_h(client, "paulo")).json()
    assert j["sem_treinos"] is True and j["sem_treinos_texto"] == ficha.SEM_TREINOS_TEXTO
    assert j["ultimo_treino_texto"] == "Sem treino em 14 dias" and j["checkins_recentes"] == []


def test_treinos_e_um_treino_tem_o_mesmo_corpo_do_atleta(client, session, com_ana):
    ana = _h(client, "ana")
    paulo = _h(client, "paulo")
    do_atleta = client.get(f"/atletas/{ANA}/atividades", headers=ana).json()
    do_professor = client.get(_url(ANA, "treinos"), headers=paulo).json()
    assert do_professor == do_atleta and len(do_professor["itens"]) == 1
    assert client.get(_url(ANA, "treinos") + "?limite=1&modalidade=corrida", headers=paulo).status_code == 200
    assert client.get(_url(ANA, "treinos") + "?modalidade=xadrez", headers=paulo).status_code == 422
    assert client.get(_url(ANA, "treinos") + "?antes_de=lixo", headers=paulo).status_code == 422
    a = do_professor["itens"][0]["atividade_id"]
    um_prof = client.get(_url(ANA, "treinos/{a}", a=a), headers=paulo)
    do_atleta_um = {k: v for k, v in client.get(f"/atletas/{ANA}/atividades/{a}", headers=ana).json().items() if k != "sugestao_garmin"}  # so do atleta (#793)
    assert um_prof.status_code == 200 and um_prof.json() == {**do_atleta_um,
                                                             "checkin_aberto": False, "checkin_tardio": False, "checkin_tardio_texto": None,  # o professor nao responde check-in (#727)
                                                             "feedback_ia": None}  # #755: o professor so ve o que o aluno ja pediu
    assert um_prof.json()["checkin"]["texto"] == "Perna pesada na subida"  # a observacao livre


def test_treino_de_outro_aluno_do_mesmo_professor_nao_aparece(client, session, com_ana):
    _conectar(client, session, "bia", BIA, PAULO)
    outro = _treino(session, BIA, 1, "b1")
    h = _h(client, "paulo")
    r = client.get(_url(ANA, "treinos/{a}", a=outro), headers=h)
    nada = client.get(_url(ANA, "treinos/{a}", a=99999), headers=h)
    assert r.status_code == nada.status_code == 404 and r.content == nada.content
    assert [i["atividade_id"] for i in client.get(_url(ANA, "treinos"), headers=h).json()["itens"]] != [outro]


def test_semana_padrao_com_o_texto_de_atualizacao(client, session, com_ana):
    from app.servicos import semana_padrao as sp
    h = _h(client, "paulo")
    j = client.get(_url(ANA, "semana-padrao"), headers=h).json()
    assert j["vigente"] is None and j["atualizada_texto"] is None
    sp.gravar_vigencia(session, ANA, datetime(2026, 11, 10).date(), "atleta", [sp.ItemNovo(1, "corrida", "leve")])
    session.commit()
    j = client.get(_url(ANA, "semana-padrao"), headers=h).json()
    assert j["vigente"]["itens"][0]["modalidade"] == "corrida" and j["atualizada_texto"] == "Atualizada em 10/11/26"
    assert client.put(_url(ANA, "semana-padrao"), json={}, headers=h).status_code in (404, 405)  # so leitura


# ---------- quem NAO ve ----------

def _caso_fora(client, session, caso):
    """Prepara um aluno que o professor PAULO nao deve ver e devolve o id."""
    if caso == "inexistente":
        return 9999
    if caso == "de_outro_professor":
        _conectar(client, session, "bia", BIA, LIA)
        return BIA
    if caso == "sem_consentimento":
        session.add(VinculoProfessorAtleta(professor_id=PAULO, atleta_id=CAIO))
        session.commit()
        return CAIO
    if caso == "termo_0":
        session.add(VinculoProfessorAtleta(professor_id=PAULO, atleta_id=DUDA, consentimento_em=AGORA - timedelta(days=9), termo_versao="termo@0-provisorio"))
        session.commit()
        return DUDA
    if caso == "desfeito_pelo_professor":
        _conectar(client, session, "bia", BIA, PAULO)
        assert client.delete(f"/professores/{PAULO}/alunos/{BIA}", headers=_h(client, "paulo")).status_code == 204
        return BIA
    if caso == "desfeito_pelo_atleta":
        _conectar(client, session, "bia", BIA, PAULO)
        assert client.delete(f"/atletas/{BIA}/conexoes/{PAULO}", headers=_h(client, "bia")).status_code == 204
        return BIA
    raise AssertionError(caso)


@pytest.mark.parametrize("caso", ["inexistente", "de_outro_professor", "sem_consentimento", "termo_0", "desfeito_pelo_professor", "desfeito_pelo_atleta"])
def test_aluno_fora_do_filtro_da_o_mesmo_404_em_toda_rota_da_ficha(client, session, com_ana, caso):
    h = _h(client, "paulo")
    fora = _caso_fora(client, session, caso)
    ativ = _treino(session, fora, 1, f"f-{caso}") if caso != "inexistente" else 1
    esperado = None
    for suf in SUFIXOS:
        r = client.get(_url(fora, suf, a=ativ), headers=h)
        assert r.status_code == 404, (caso, suf)
        assert r.json()["detail"][0]["type"] == "atleta_nao_encontrado"
        inexistente = client.get(_url(98765, suf, a=1), headers=h)
        assert r.content == inexistente.content, (caso, suf)  # nao confirma que o id existe
        esperado = r.content
    assert esperado


def test_depois_de_desfazer_quem_estava_dentro_da_ficha_recebe_404(client, session, com_ana):
    h = _h(client, "paulo")
    ativ = client.get(_url(ANA, "treinos"), headers=h).json()["itens"][0]["atividade_id"]
    assert client.get(_url(ANA, "resumo"), headers=h).status_code == 200
    assert client.delete(f"/atletas/{ANA}/conexoes/{PAULO}", headers=_h(client, "ana")).status_code == 204
    for suf in SUFIXOS:
        assert client.get(_url(ANA, suf, a=ativ), headers=h).status_code == 404, suf


def test_o_professor_da_sessao_e_quem_vale_nao_o_do_caminho(client, session, com_ana):
    assert client.get(_url(ANA, "resumo", professor_id=LIA), headers=_h(client, "paulo")).status_code == 404
    assert client.get(_url(ANA, "resumo", professor_id=LIA), headers=_h(client, "lia")).status_code == 404  # Lia nao tem o aluno


def test_o_atleta_nao_le_a_ficha_e_o_professor_nao_le_as_rotas_do_atleta(client, session, com_ana):
    assert client.get(_url(ANA, "resumo"), headers=_h(client, "ana")).status_code == 404
    assert client.get(f"/atletas/{ANA}/atividades", headers=_h(client, "paulo")).status_code == 404
    assert client.get(f"/atletas/{ANA}/carga", headers=_h(client, "paulo")).status_code == 404
    assert client.get(_url(ANA, "resumo")).status_code == 401


def test_nao_ha_rota_de_evolucao_nem_de_conversas_do_atleta_para_o_professor(client, session, com_ana):
    h = _h(client, "paulo")
    for suf in ("evolucao/series", "evolucao/tiros-1km"):
        assert client.get(_url(ANA, suf), headers=h).status_code == 404, suf
    # o chat do professor (#706) e outro modulo (`chat_professor`, so as conversas DELE, `dono_papel = 'professor'`); a ficha nao tem rota de conversa
    # idem o feedback escrito pelo professor (#754, `feedback_professor`): grava o texto DELE, por contrato (ADR 0004, adendo 25)
    caminhos = [p for p in criar_app().openapi()["paths"] if p.startswith("/professores/{professor_id}/alunos/{atleta_id}/")
                and "conversas" not in p and "/chat/" not in p and "/feedbacks" not in p]  # a ficha (o DELETE do desfazer e outra rota)
    assert caminhos and not [p for p in caminhos if "evolucao" in p]
    assert all(m == "get" for p in caminhos for m in criar_app().openapi()["paths"][p])


def test_a_resposta_do_resumo_nao_traz_evolucao_nem_conversas(client, session, com_ana):
    corpo = client.get(_url(ANA, "resumo"), headers=_h(client, "paulo")).text
    assert "serie_id" not in corpo and "conversa" not in corpo and "evolucao" not in corpo


# ---------- tamanho das frases prontas novas e log ----------

def test_frases_prontas_novas_cabem_no_tamanho_maximo(client, session, com_ana):
    assert len(ficha.PERIODO_TEXTO) <= ficha.MAX_PERIODO_TEXTO
    assert len(ficha.SEM_TREINOS_TEXTO) <= ficha.MAX_SEM_TREINOS_TEXTO
    j = client.get(_url(ANA, "resumo"), headers=_h(client, "paulo")).json()
    assert len(j["conectado_texto"]) <= 32 and len(j["ultimo_treino_texto"]) <= 40
    from app.servicos import semana_padrao as sp
    sp.gravar_vigencia(session, ANA, datetime(2026, 11, 10).date(), "atleta", [sp.ItemNovo(1, "corrida", "leve")])
    session.commit()
    assert len(client.get(_url(ANA, "semana-padrao"), headers=_h(client, "paulo")).json()["atualizada_texto"]) <= ficha.MAX_ATUALIZADA_TEXTO


def test_nada_do_aluno_vai_ao_log(client, session, com_ana, caplog):
    from sqlalchemy import select
    from app.db.models import Conta
    conta_do_paulo = session.scalars(select(Conta).where(Conta.professor_id == PAULO)).one().id
    caplog.set_level("DEBUG")
    h = _h(client, "paulo")
    client.get(_url(ANA, "resumo"), headers=h)
    client.get(_url(ANA, "treinos"), headers=h)
    assert "Ana Modelo" not in caplog.text and "Perna pesada" not in caplog.text
    # nem o id do aluno nem o par professor/aluno (diria quem consultou quem): so a conta
    assert "atleta=" not in caplog.text and "professor=" not in caplog.text and f"alunos/{ANA}" not in caplog.text
    assert [r.getMessage() for r in caplog.records if r.name == "app.rotas.ficha"] == [f"ficha: resumo conta={conta_do_paulo}"]


def test_treino_do_aluno_nao_traz_sugestao_do_garmin(client, session):
    """#793: a sugestao do Garmin e so do atleta; para o professor a chave nem sai, mesmo havendo sugestao gravada."""
    _conectar(client, session, "ana", ANA, PAULO)
    a = _treino(session, ANA, 2, "sem-checkin")
    session.add(CheckinSugestaoGarmin(atividade_id=a, pse=7, sensacao=4, origem="fit", versao="esforco_garmin@1", lida_em=AGORA))
    session.commit()
    do_atleta = client.get(f"/atletas/{ANA}/atividades/{a}", headers=_h(client, "ana")).json()
    assert do_atleta["sugestao_garmin"]["pse"] == 7  # o atleta ve (confere o preparo do teste)
    r = client.get(_url(ANA, "treinos/{a}", a=a), headers=_h(client, "paulo"))
    assert r.status_code == 200 and "sugestao_garmin" not in r.json()
    assert "sugestao_garmin" not in client.get(_url(ANA, "treinos"), headers=_h(client, "paulo")).text
