"""PUT e DELETE de semana e quinzena do professor e `periodos_enviados` (#819; ADR 0019, item 6; ADR 0004, adendo 25). Tudo sintetico.

"Hoje" do aluno: segunda 14/12/2026 (fuso -180). Semana fechada mais recente: 07/12. Janela: a partir de 21/09/2026.
"""

import logging
import os
from datetime import date, datetime, timedelta, timezone

import pytest
from app.db.models import Assessoria, Atividade, Atleta, FeedbackProfessor, Professor, VinculoProfessorAtleta
from app.db.session import get_session
from app.main import criar_app
from app.servicos import conta as svc_conta
from app.servicos import feedback_professor as svc
from app.servicos.consentimento import TERMO_VIGENTE
from app.servicos.professor import agora_utc
from fastapi.testclient import TestClient
from sqlalchemy import select

SENHA = "senha-de-teste-123"
HOJE = datetime(2026, 12, 14, 15, 0, tzinfo=timezone.utc)
NEUTRO_404 = {"detail": [{"loc": ["path", "atleta_id"], "msg": "atleta não encontrado", "type": "atleta_nao_encontrado"}]}
SEMANA = "2026-12-07"  # fechada, dentro da janela
QUINZENA = "2026-11-30"
SEMANA_NA_BORDA = "2026-09-21"  # a 12a segunda para tras: ainda dentro
SEMANA_FORA = "2026-09-14"
QUINZENA_FORA = "2026-09-14"  # a 1a semana esta fora, a 2a dentro


@pytest.fixture
def client(session):
    a = criar_app("http://localhost:8081")
    a.dependency_overrides[get_session] = lambda: session
    a.dependency_overrides[agora_utc] = lambda: HOJE
    return TestClient(a, raise_server_exceptions=False)


@pytest.fixture
def m(session):
    ass = Assessoria(nome="Assessoria Teste")
    session.add(ass)
    session.flush()
    ana, bia = (Atleta(nome=n, assessoria_id=ass.id) for n in ("Ana Modelo", "Bia Modelo"))
    carlos, dora = (Professor(nome=n, assessoria_id=ass.id) for n in ("Carlos Exemplo", "Dora Exemplo"))
    session.add_all([ana, bia, carlos, dora])
    session.flush()
    session.add(Atividade(atleta_id=ana.id, fonte="t", fonte_id="1", modalidade="corrida", inicio=datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc),
                          fuso_min=-180, duracao_s=2820.0, distancia_m=8200.0, tipo_treino="leve"))
    for prof in (carlos, dora):
        for quem in (ana, bia):
            session.add(VinculoProfessorAtleta(professor_id=prof.id, atleta_id=quem.id, consentimento_em=HOJE - timedelta(days=400),
                                               termo_versao=TERMO_VIGENTE))
    for email, kw in (("carlos@exemplo.com", dict(professor_id=carlos.id)), ("dora@exemplo.com", dict(professor_id=dora.id)),
                      ("ana@exemplo.com", dict(atleta_id=ana.id))):
        svc_conta.criar_conta(session, email, SENHA, **kw)
    session.commit()
    return dict(ana=ana.id, bia=bia.id, carlos=carlos.id, dora=dora.id)


def _h(client, quem="carlos"):
    r = client.post("/sessao", json={"email": f"{quem}@exemplo.com", "senha": SENHA})
    return {"Authorization": f"Bearer {r.json()['token']}"}


def _url(m, aluno="ana", prof="carlos"):
    return f"/professores/{m[prof]}/alunos/{m[aluno]}/feedbacks"


def _put(client, m, texto, h, escopo="semana", inicio=SEMANA, aluno="ana", prof="carlos"):
    return client.put(_url(m, aluno, prof), json={"escopo": escopo, "periodo_inicio": inicio, "texto": texto}, headers=h)


def _del(client, m, h, escopo="semana", inicio=SEMANA, aluno="ana", prof="carlos"):
    return client.delete(_url(m, aluno, prof), params={"escopo": escopo, "periodo_inicio": inicio}, headers=h)


def _linhas(session):
    session.expire_all()
    return session.scalars(select(FeedbackProfessor)).all()


def _tipo(r):
    return r.json()["detail"][0]["type"]


# ------------------------------------------------------------------ escrever, editar, apagar
@pytest.mark.parametrize("escopo,inicio", [("semana", SEMANA), ("quinzena", QUINZENA)])
def test_escrever_editar_e_apagar(client, session, m, escopo, inicio):
    h = _h(client)
    r = _put(client, m, "  Semana boa.\r\nSegue assim.  ", h, escopo, inicio)
    assert r.status_code == 200, r.text
    assert r.headers["cache-control"] == "no-store"
    item = r.json()
    assert item["texto"] == "Semana boa.\nSegue assim." and item["origem_texto"] == "professor"
    assert item["autor_texto"] == "Carlos Exemplo · 14/12" and item["editado_texto"] is None
    (linha,) = _linhas(session)
    assert (linha.escopo, linha.periodo_inicio, linha.atividade_id) == (escopo, date.fromisoformat(inicio), None)

    assert _put(client, m, item["texto"], h, escopo, inicio).json()["editado_texto"] is None  # o mesmo texto nao muda nada
    antes = _linhas(session)[0].editado_em
    assert antes is None
    editado = _put(client, m, "Outro texto.", h, escopo, inicio).json()
    assert editado["editado_texto"] == "editado em 14/12" and editado["enviado_em"] == item["enviado_em"]
    assert len(_linhas(session)) == 1

    for _ in range(2):  # idempotente
        d = _del(client, m, h, escopo, inicio)
        assert d.status_code == 204 and d.headers["cache-control"] == "no-store"
    assert _linhas(session) == []


def test_apagar_sem_texto_e_204(client, m):
    assert _del(client, m, _h(client)).status_code == 204


def test_semana_e_quinzena_do_mesmo_inicio_sao_textos_separados(client, session, m):
    h = _h(client)
    assert _put(client, m, "Da semana.", h, "semana", "2026-11-30").status_code == 200
    assert _put(client, m, "Da quinzena.", h, "quinzena", "2026-11-30").status_code == 200
    assert _del(client, m, h, "semana", "2026-11-30").status_code == 204
    (linha,) = _linhas(session)
    assert linha.escopo == "quinzena" and linha.texto == "Da quinzena."


def test_treino_continua_a_funcionar_ao_lado(client, session, m):
    h = _h(client)
    ativ = session.scalar(select(Atividade.id))
    r = client.put(_url(m), json={"escopo": "treino", "atividade_id": ativ, "texto": "Do treino."}, headers=h)
    assert r.status_code == 200
    assert _put(client, m, "Da semana.", h).status_code == 200
    assert _del(client, m, h).status_code == 204
    assert [f.escopo for f in _linhas(session)] == ["treino"]


# ------------------------------------------------------------------ limite de 1.000
def test_1000_caracteres_cabem_e_1001_nao(client, session, m):
    h = _h(client)
    assert _put(client, m, "a" * 499 + "\r\n" + "b" * 500, h).status_code == 200  # a quebra conta 1
    r = _put(client, m, "x" * 1001, h, inicio="2026-11-30")
    assert r.status_code == 422 and _tipo(r) == "texto_longo"
    assert "xxxx" not in r.text and r.headers["cache-control"] == "no-store"
    assert len(_linhas(session)) == 1
    assert _put(client, m, "x" * 1000, h, "quinzena", QUINZENA).status_code == 200
    r = _put(client, m, "y" * 1001, h, "quinzena", QUINZENA)
    assert r.status_code == 422 and _tipo(r) == "texto_longo" and "yyyy" not in r.text  # a edicao tambem respeita o teto


def test_treino_segue_com_700(client, session, m):
    ativ = session.scalar(select(Atividade.id))
    r = client.put(_url(m), json={"escopo": "treino", "atividade_id": ativ, "texto": "z" * 701}, headers=_h(client))
    assert r.status_code == 422 and _tipo(r) == "texto_longo"


def test_texto_vazio_sem_gravar(client, session, m):
    r = _put(client, m, "  \n\r\n ", _h(client))
    assert r.status_code == 422 and _tipo(r) == "texto_vazio" and _linhas(session) == []


def test_422_de_validacao_nao_repete_o_texto(client, m):
    r = client.put(_url(m), json={"escopo": "semana", "periodo_inicio": "MARCA-SINTETICA", "texto": "MARCA-SINTETICA"}, headers=_h(client))
    assert r.status_code == 422 and "MARCA-SINTETICA" not in r.text


# ------------------------------------------------------------------ alvo e periodo invalidos
@pytest.mark.parametrize("corpo", [
    {"escopo": "semana"}, {"escopo": "quinzena"}, {"escopo": "semana", "periodo_inicio": SEMANA, "atividade_id": 1},
    {"escopo": "treino", "periodo_inicio": SEMANA}, {"escopo": "treino"},
], ids=["semana_sem_inicio", "quinzena_sem_inicio", "semana_misturada", "treino_com_periodo", "treino_sem_atividade"])
def test_alvo_invalido(client, session, m, corpo):
    h = _h(client)
    for r in (client.put(_url(m), json={**corpo, "texto": "Oi."}, headers=h), client.delete(_url(m), params=corpo, headers=h)):
        assert r.status_code == 422 and _tipo(r) == "alvo_invalido" and r.headers["cache-control"] == "no-store", r.text
    assert _linhas(session) == []


@pytest.mark.parametrize("escopo,inicio", [
    ("semana", "2026-12-08"),  # nao e segunda
    ("semana", "2026-12-14"),  # em curso
    ("semana", "2026-12-21"),  # futura
    ("quinzena", "2026-12-07"),  # a segunda semana ainda esta em curso
    ("quinzena", "2026-12-08"),
], ids=["nao_segunda", "em_curso", "futura", "quinzena_em_curso", "quinzena_nao_segunda"])
def test_periodo_invalido_em_todas_as_rotas(client, session, m, escopo, inicio):
    h = _h(client)
    for r in (_put(client, m, "Texto MARCA-SINTETICA.", h, escopo, inicio), _del(client, m, h, escopo, inicio)):
        assert r.status_code == 422 and _tipo(r) == "periodo_invalido" and "MARCA-SINTETICA" not in r.text, r.text
        assert r.headers["cache-control"] == "no-store"
    assert _linhas(session) == []


def test_data_fora_do_formato_e_422_sem_eco(client, m):
    r = _del(client, m, _h(client), inicio="ontem-MARCA")
    assert r.status_code == 422 and "MARCA" not in r.text


# ------------------------------------------------------------------ janela de 12 semanas
def test_primeiro_texto_dentro_da_janela_na_borda(client, m):
    h = _h(client)
    assert _put(client, m, "Na borda.", h, "semana", SEMANA_NA_BORDA).status_code == 200
    assert _put(client, m, "Quinzena na borda.", h, "quinzena", SEMANA_NA_BORDA).status_code == 200


@pytest.mark.parametrize("escopo,inicio", [("semana", SEMANA_FORA), ("quinzena", QUINZENA_FORA), ("semana", "2025-01-06")])
def test_primeiro_texto_fora_da_janela_recusa(client, session, m, escopo, inicio):
    r = _put(client, m, "Tarde demais.", _h(client), escopo, inicio)
    assert r.status_code == 422 and _tipo(r) == "periodo_invalido" and "Tarde" not in r.text
    assert _linhas(session) == []


def _guardar_antigo(session, m, escopo="semana", inicio=date(2026, 9, 14), texto="Texto antigo."):
    session.add(FeedbackProfessor(professor_id=m["carlos"], atleta_id=m["ana"], escopo=escopo, periodo_inicio=inicio, texto=texto,
                                  enviado_em=HOJE - timedelta(days=90), atualizado_em=HOJE - timedelta(days=90)))
    session.commit()


def test_editar_fora_da_janela_aceita_sem_prazo(client, session, m):
    _guardar_antigo(session, m)
    _guardar_antigo(session, m, "quinzena", date(2025, 3, 3), "Antiga da quinzena.")
    h = _h(client)
    r = _put(client, m, "Texto antigo corrigido.", h, "semana", SEMANA_FORA)
    assert r.status_code == 200 and r.json()["editado_texto"] == "editado em 14/12" and r.json()["enviado_em"].startswith("2026-09-15")
    assert _put(client, m, "Corrigida.", h, "quinzena", "2025-03-03").status_code == 200
    assert {f.texto for f in _linhas(session)} == {"Texto antigo corrigido.", "Corrigida."}


def test_apagar_fora_da_janela_e_nao_se_escreve_outro_no_lugar(client, session, m):
    _guardar_antigo(session, m)
    h = _h(client)
    assert _del(client, m, h, "semana", SEMANA_FORA).status_code == 204
    assert _linhas(session) == []
    r = _put(client, m, "Outro no lugar.", h, "semana", SEMANA_FORA)
    assert r.status_code == 422 and _tipo(r) == "periodo_invalido" and _linhas(session) == []
    assert _del(client, m, h, "semana", SEMANA_FORA).status_code == 204  # de novo: 204


def test_apagar_dentro_da_janela_permite_escrever_de_novo(client, m):
    h = _h(client)
    assert _put(client, m, "Um.", h).status_code == 200
    assert _del(client, m, h).status_code == 204
    assert _put(client, m, "Dois.", h).status_code == 200


def test_o_texto_de_outro_professor_nao_abre_a_janela(client, session, m):
    _guardar_antigo(session, m)  # e do carlos
    r = _put(client, m, "Da Dora.", _h(client, "dora"), "semana", SEMANA_FORA, prof="dora")
    assert r.status_code == 422 and _tipo(r) == "periodo_invalido"


# ------------------------------------------------------------------ vinculo, consentimento e outro professor
def test_outro_professor_nao_mexe_no_texto_do_carlos(client, session, m):
    assert _put(client, m, "Do Carlos.", _h(client)).status_code == 200
    hd = _h(client, "dora")
    assert _put(client, m, "Da Dora.", hd, prof="dora").status_code == 200
    assert {(f.professor_id, f.texto) for f in _linhas(session)} == {(m["carlos"], "Do Carlos."), (m["dora"], "Da Dora.")}
    assert _del(client, m, hd, prof="dora").status_code == 204
    assert [(f.professor_id, f.texto) for f in _linhas(session)] == [(m["carlos"], "Do Carlos.")]
    r = client.put(f"/professores/{m['carlos']}/alunos/{m['ana']}/feedbacks", json={"escopo": "semana", "periodo_inicio": SEMANA, "texto": "x"},
                   headers=hd)
    assert r.status_code in (401, 403, 404)  # o professor da rota e o da sessao
    assert [f.texto for f in _linhas(session)] == ["Do Carlos."]


@pytest.mark.parametrize("mudanca", ["sem_consentimento", "revogado", "termo_antigo", "sem_vinculo", "aluno_de_outro"])
def test_aluno_invisivel_e_o_404_uniforme(client, session, m, mudanca):
    v = session.get(VinculoProfessorAtleta, (m["carlos"], m["ana"]))
    if mudanca == "sem_consentimento":
        v.consentimento_em = v.termo_versao = None
    elif mudanca == "revogado":
        v.consentimento_revogado_em = HOJE
    elif mudanca == "termo_antigo":
        v.termo_versao = "termo@0"
    elif mudanca == "sem_vinculo":
        session.delete(v)
    else:
        session.delete(session.get(VinculoProfessorAtleta, (m["carlos"], m["bia"])))
    session.commit()
    h = _h(client)
    aluno = "bia" if mudanca == "aluno_de_outro" else "ana"
    # periodo invalido e texto invalido tambem dao o 404: o vinculo e checado primeiro
    for r in (_put(client, m, "Oi.", h, aluno=aluno), _put(client, m, "", h, inicio="2026-12-08", aluno=aluno), _del(client, m, h, aluno=aluno),
              _del(client, m, h, "quinzena", QUINZENA, aluno=aluno)):
        assert r.status_code == 404 and r.json() == NEUTRO_404, r.text
        assert r.headers["cache-control"] == "no-store"
    assert _linhas(session) == []


def test_atleta_e_anonimo_nao_entram(client, m):
    assert _put(client, m, "Oi.", _h(client, "ana")).status_code == 404
    assert _del(client, m, _h(client, "ana")).status_code == 404
    assert _put(client, m, "Oi.", {}).status_code == 401 and _del(client, m, {}).status_code == 401


# ------------------------------------------------------------------ reconexao e periodos_enviados
def test_desconectar_guarda_e_reconectar_devolve_o_texto_antigo(client, session, m):
    h = _h(client)
    assert _put(client, m, "Texto da semana.", h).status_code == 200
    assert _put(client, m, "Texto da quinzena.", h, "quinzena", QUINZENA).status_code == 200
    assert svc.periodos_enviados(session, m["carlos"], m["ana"], "semana") == [date(2026, 12, 7)]

    assert client.delete(f"/professores/{m['carlos']}/alunos/{m['ana']}", headers=h).status_code == 204
    assert _put(client, m, "Nao entra.", h).status_code == 404 and _del(client, m, h).status_code == 404
    assert len(_linhas(session)) == 2  # o texto segue guardado

    session.add(VinculoProfessorAtleta(professor_id=m["carlos"], atleta_id=m["ana"], consentimento_em=HOJE, termo_versao=TERMO_VIGENTE))
    session.commit()
    r = _put(client, m, "Texto da semana, revisto.", h)  # volta a editar o que escreveu antes
    assert r.status_code == 200 and r.json()["editado_texto"] == "editado em 14/12" and r.json()["enviado_em"].startswith("2026-12-14")
    assert svc.periodos_enviados(session, m["carlos"], m["ana"], "quinzena") == [date(2026, 11, 30)]
    assert _del(client, m, h, "quinzena", QUINZENA).status_code == 204
    assert svc.periodos_enviados(session, m["carlos"], m["ana"], "quinzena") == []


def test_periodos_enviados_de_qualquer_idade_do_mais_recente_ao_mais_antigo(session, m):
    for inicio in (date(2026, 11, 30), date(2024, 2, 5), date(2026, 12, 7), date(2026, 9, 14)):
        _guardar_antigo(session, m, "semana", inicio, "t")
    _guardar_antigo(session, m, "quinzena", date(2026, 11, 23), "q")
    session.add_all([  # outro professor e outro aluno nao entram
        FeedbackProfessor(professor_id=m["dora"], atleta_id=m["ana"], escopo="semana", periodo_inicio=date(2026, 12, 1), texto="d",
                          enviado_em=HOJE, atualizado_em=HOJE),
        FeedbackProfessor(professor_id=m["carlos"], atleta_id=m["bia"], escopo="semana", periodo_inicio=date(2026, 11, 2), texto="b",
                          enviado_em=HOJE, atualizado_em=HOJE)])
    session.commit()
    assert svc.periodos_enviados(session, m["carlos"], m["ana"], "semana") == [date(2026, 12, 7), date(2026, 11, 30), date(2026, 9, 14), date(2024, 2, 5)]
    assert svc.periodos_enviados(session, m["carlos"], m["ana"], "quinzena") == [date(2026, 11, 23)]
    assert svc.periodos_enviados(session, m["carlos"], m["ana"], "treino") == []
    assert svc.periodos_enviados(session, m["dora"], m["bia"], "semana") == []


# ------------------------------------------------------------------ log
def test_nada_do_texto_em_log_nem_na_saida(client, m, caplog, capsys):
    h = _h(client)
    caplog.set_level(logging.DEBUG)
    assert _put(client, m, "MARCADOR-PROFESSOR-819 texto do professor.", h).status_code == 200
    assert _put(client, m, "MARCADOR-EDITADO-819 outro texto.", h).status_code == 200
    assert _put(client, m, "MARCADOR-LONGO-819 " + "x" * 1000, h).status_code == 422
    assert _put(client, m, "MARCADOR-FORA-819", h, inicio=SEMANA_FORA).status_code == 422
    assert _del(client, m, h).status_code == 204
    saida = capsys.readouterr()
    tudo = caplog.text + saida.out + saida.err + " ".join(r.getMessage() for r in caplog.records)
    for marcador in ("MARCADOR-PROFESSOR-819", "MARCADOR-EDITADO-819", "MARCADOR-LONGO-819", "MARCADOR-FORA-819", "Ana Modelo", "2026-12-07"):
        assert marcador not in tudo, marcador
    for r in caplog.records:
        if r.name == "app.rotas.feedback_professor":
            assert "professor=" not in r.getMessage() and "atleta=" not in r.getMessage()
