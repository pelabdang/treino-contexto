"""`GET` da tela de semana e quinzena do professor (#820; ADR 0019, item 6; ADR 0004, adendo 25). Tudo sintetico.

"Hoje" do aluno: segunda 14/12/2026 (fuso -180). Semana fechada mais recente: 07/12. Janela: a partir de 21/09/2026.
"""

import logging
import re
from datetime import date, datetime, timedelta, timezone

import pytest
from app.db.models import Assessoria, Atividade, Atleta, FeedbackIaPeriodo, FeedbackProfessor, Professor, VinculoProfessorAtleta
from app.db.session import get_session
from app.explicacao.fatos_periodo import VERSAO as VERSAO_FATOS
from app.main import criar_app
from app.servicos import conta as svc_conta
from app.servicos import periodo as per
from app.servicos.consentimento import TERMO_VIGENTE
from app.servicos.fatos_periodo_banco import fatos_do_periodo
from app.servicos.feedback_ia import RODAPE_PROFESSOR, impressao_do_pacote
from app.servicos.professor import agora_utc
from fastapi.testclient import TestClient
from tests import noites_de_teste as nt

SENHA = "senha-de-teste-123"
HOJE = datetime(2026, 12, 14, 15, 0, tzinfo=timezone.utc)
SEMANA = "2026-12-07"  # tem um treino (08/12)
SEMANA_VAZIA = "2026-11-30"
QUINZENA = "2026-11-30"  # 30/11 a 13/12: o mesmo treino
SEMANA_FORA = "2026-09-14"  # 1 semana antes da janela
QUINZENA_FORA = "2026-09-07"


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
    for dia, fid in ((datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc), "1"), (datetime(2026, 9, 15, 12, 0, tzinfo=timezone.utc), "2")):
        session.add(Atividade(atleta_id=ana.id, fonte="t", fonte_id=fid, modalidade="corrida", inicio=dia, fuso_min=-180, duracao_s=2820.0,
                              distancia_m=8200.0, tipo_treino="leve"))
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


def _get(client, m, escopo="semana", inicio=SEMANA, aluno="ana", prof="carlos", **extra):
    params = {"escopo": escopo, **({} if inicio is None else {"periodo_inicio": inicio}), **extra}
    return client.get(f"/professores/{m[prof]}/alunos/{m[aluno]}/feedbacks", params=params, headers=_h(client, prof))


def _texto(session, m, inicio, escopo="semana", prof="carlos", texto="Texto do professor."):
    session.add(FeedbackProfessor(professor_id=m[prof], atleta_id=m["ana"], escopo=escopo, periodo_inicio=date.fromisoformat(inicio), texto=texto,
                                  enviado_em=HOJE, atualizado_em=HOJE))
    session.commit()


def _ia(session, m, inicio, escopo="semana", pacote_ok=True, **kw):
    pacote = fatos_do_periodo(session, m["ana"], escopo, date.fromisoformat(inicio))
    campos = dict(atleta_id=m["ana"], escopo=escopo, periodo_inicio=date.fromisoformat(inicio), estado="pronto", texto="Texto da IA sintetico.",
                  versao_fatos=VERSAO_FATOS, versao_prompt="p@1", versao_checagens="c@1", provedor="falso", modelo="m",
                  pacote_visto=impressao_do_pacote(pacote) if pacote_ok else "0" * 64, exibido_em=HOJE, tentado_em=HOJE)
    session.add(FeedbackIaPeriodo(**{**campos, **kw}))
    session.commit()


def _tipo(r):
    return r.json()["detail"][0]["type"]


# ------------------------------------------------------------------ a tela
def test_semana_com_treino(client, m):
    r = _get(client, m)
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store", r.text
    t = r.json()
    assert (t["escopo"], t["atividade_id"], t["periodo_inicio"], t["aluno_nome"]) == ("semana", None, SEMANA, "Ana Modelo")
    assert t["alvo_texto"] == "Semana de 07/12 a 13/12"
    assert t["limite_caracteres"] == 1000 and t["aviso_nomes"] and t["rascunho_disponivel"] is True
    assert t["resumo_periodo"]["frases"] and t["resumo_periodo"]["sem_treinos_texto"] is None
    assert t["feedback_professor"] == [] and t["feedback_ia"] is None and t["periodos_enviados"] == []
    assert len(t["periodos"]) == 12 and t["periodos"][0] == {"periodo_inicio": SEMANA, "periodo_texto": "Semana de 07/12 a 13/12"}
    assert t["periodos"][-1]["periodo_inicio"] == "2026-09-21"
    assert t["sem_exemplos_texto"]


def test_semana_sem_treino(client, m):
    t = _get(client, m, inicio=SEMANA_VAZIA).json()
    assert t["resumo_periodo"] == {"frases": [], "sem_treinos_texto": "Sem treinos nesta semana."}
    assert t["rascunho_disponivel"] is False


def test_quinzena(client, m):
    t = _get(client, m, "quinzena", QUINZENA).json()
    assert (t["escopo"], t["periodo_inicio"], t["alvo_texto"]) == ("quinzena", QUINZENA, "Quinzena de 30/11 a 13/12")
    assert t["resumo_periodo"]["frases"] and t["rascunho_disponivel"] is True and len(t["periodos"]) == 11


def test_quinzena_sem_treino(client, m):
    t = _get(client, m, "quinzena", "2026-10-26").json()
    assert t["resumo_periodo"] == {"frases": [], "sem_treinos_texto": "Sem treinos nesta quinzena."} and t["rascunho_disponivel"] is False


@pytest.mark.parametrize("escopo,esperado", [("semana", SEMANA), ("quinzena", QUINZENA)])
def test_sem_periodo_inicio_abre_o_ultimo_fechado(client, m, escopo, esperado):
    t = _get(client, m, escopo, None).json()
    assert t["periodo_inicio"] == esperado == t["periodos"][0]["periodo_inicio"]


def test_texto_so_do_professor_da_sessao(client, session, m):
    _texto(session, m, SEMANA, prof="dora", texto="Da Dora.")
    assert _get(client, m).json()["feedback_professor"] == []
    _texto(session, m, SEMANA, texto="Do Carlos.")
    (f,) = _get(client, m).json()["feedback_professor"]
    assert f["texto"] == "Do Carlos." and f["origem_texto"] == "professor" and f["enviado_texto"] == "Você enviou este feedback em 14/12."


def test_periodos_enviados_so_do_professor_e_de_qualquer_idade(client, session, m):
    _texto(session, m, SEMANA)
    _texto(session, m, SEMANA_FORA)
    _texto(session, m, "2026-11-23", prof="dora")
    _texto(session, m, SEMANA, escopo="quinzena")  # outro escopo
    t = _get(client, m).json()
    assert t["periodos_enviados"] == [{"periodo_inicio": SEMANA, "periodo_texto": "Semana de 07/12 a 13/12"},
                                      {"periodo_inicio": SEMANA_FORA, "periodo_texto": "Semana de 14/09 a 20/09"}]


# ------------------------------------------------------------------ fora da janela e erros
def test_fora_da_janela_sem_texto_e_422(client, m):
    r = _get(client, m, inicio=SEMANA_FORA)
    assert r.status_code == 422 and _tipo(r) == "periodo_invalido" and r.headers["cache-control"] == "no-store"
    assert SEMANA_FORA not in r.text
    assert _get(client, m, "quinzena", QUINZENA_FORA).status_code == 422


def test_fora_da_janela_com_texto_do_outro_professor_continua_422(client, session, m):
    _texto(session, m, SEMANA_FORA, prof="dora")
    assert _get(client, m, inicio=SEMANA_FORA).status_code == 422


def test_fora_da_janela_com_texto_abre_com_resumo_e_sem_rascunho(client, session, m):
    _texto(session, m, SEMANA_FORA)  # 14/09, o treino de 15/09 e dessa semana
    r = _get(client, m, inicio=SEMANA_FORA)
    assert r.status_code == 200, r.text
    t = r.json()
    assert t["rascunho_disponivel"] is False and t["resumo_periodo"]["frases"] and t["resumo_periodo"]["sem_treinos_texto"] is None
    assert t["feedback_professor"][0]["texto"] == "Texto do professor." and t["alvo_texto"] == "Semana de 14/09 a 20/09"
    assert [p["periodo_inicio"] for p in t["periodos_enviados"]] == [SEMANA_FORA]


def test_fora_da_janela_com_texto_e_sem_treino_tem_sem_treinos_texto(client, session, m):
    _texto(session, m, "2026-08-03")
    t = _get(client, m, inicio="2026-08-03").json()
    assert t["rascunho_disponivel"] is False and t["resumo_periodo"] == {"frases": [], "sem_treinos_texto": "Sem treinos nesta semana."}


@pytest.mark.parametrize("escopo,inicio", [("semana", "2026-12-14"), ("quinzena", "2026-12-07"), ("semana", "2026-12-08")],
                         ids=["em_curso", "quinzena_em_curso", "nao_e_segunda"])
def test_periodo_invalido(client, m, escopo, inicio):
    r = _get(client, m, escopo, inicio)
    assert r.status_code == 422 and _tipo(r) == "periodo_invalido", r.text


def test_em_curso_nao_abre_nem_com_texto(client, session, m):
    _texto(session, m, "2026-12-14")
    assert _get(client, m, inicio="2026-12-14").status_code == 422


def test_alvo_invalido(client, m):
    for extra in ({"atividade_id": 1}, ):
        r = _get(client, m, **extra)
        assert r.status_code == 422 and _tipo(r) == "alvo_invalido", r.text


def test_aluno_invisivel_e_404_uniforme(client, session, m):
    outro = Atleta(nome="Eva Modelo", assessoria_id=None)
    session.add(outro)
    session.commit()
    m["eva"] = outro.id
    r1, r2 = _get(client, m, aluno="eva"), client.get(f"/professores/{m['carlos']}/alunos/999999/feedbacks", params={"escopo": "semana"}, headers=_h(client))
    assert r1.status_code == r2.status_code == 404 and r1.json() == r2.json()
    for v in session.query(VinculoProfessorAtleta).all():
        v.consentimento_revogado_em = HOJE
    session.commit()
    assert _get(client, m).status_code == 404


def test_professor_de_outra_sessao_nao_abre(client, m):
    r = client.get(f"/professores/{m['dora']}/alunos/{m['ana']}/feedbacks", params={"escopo": "semana"}, headers=_h(client, "carlos"))
    assert r.status_code in (403, 404)


# ------------------------------------------------------------------ feedback_ia do periodo
def test_feedback_ia_pronto_em_dia_e_exibido(client, session, m):
    _ia(session, m, SEMANA)
    ia = _get(client, m).json()["feedback_ia"]
    assert ia["estado"] == "pronto" and ia["texto"] == "Texto da IA sintetico." and ia["origem_texto"] == "ia"
    assert "Texto de teste" in ia["rodape_texto"]  # provedor "falso"


def test_feedback_ia_rodape_do_professor(client, session, m):
    _ia(session, m, SEMANA, provedor="groq")
    assert _get(client, m).json()["feedback_ia"]["rodape_texto"] == RODAPE_PROFESSOR


@pytest.mark.parametrize("kw", [dict(exibido_em=None), dict(pacote_ok=False), dict(versao_fatos="fatos_periodo@0"),
                                dict(estado="sem_feedback", texto=None, motivo="provedor_erro", provedor=None, modelo=None)],
                         ids=["nao_exibido", "desatualizado", "versao_antiga", "sem_feedback"])
def test_feedback_ia_so_pronto_em_dia_e_exibido(client, session, m, kw):
    _ia(session, m, SEMANA, **kw)
    assert _get(client, m).json()["feedback_ia"] is None


def test_feedback_ia_em_periodo_sem_treino_e_null(client, session, m):
    session.add(FeedbackIaPeriodo(atleta_id=m["ana"], escopo="semana", periodo_inicio=date(2026, 11, 30), estado="pronto", texto="x", versao_fatos=VERSAO_FATOS,
                                  versao_prompt="p", versao_checagens="c", provedor="falso", modelo="m", pacote_visto="0" * 64, exibido_em=HOJE, tentado_em=HOJE))
    session.commit()
    assert _get(client, m, inicio=SEMANA_VAZIA).json()["feedback_ia"] is None


def test_feedback_ia_de_outro_escopo_nao_aparece(client, session, m):
    _ia(session, m, SEMANA, escopo="semana")
    assert _get(client, m, "quinzena", QUINZENA).json()["feedback_ia"] is None


# ------------------------------------------------------------------ comprimento e log
def test_periodo_texto_cabe_em_32_caracteres_em_todos_os_casos():
    """Dúvida P3 da Lia: o pior caso e "Quinzena de 29/12/25 a 11/01/26" (31 contados; o teto combinado e 32)."""
    pior = 0
    for dias in range(0, 3 * 366):
        hoje = date(2025, 1, 1) + timedelta(days=dias)
        for escopo in per.ESCOPOS:
            for p in per.periodos_fechados(escopo, hoje):
                pior = max(pior, len(per.periodo_texto(escopo, p.inicio, hoje)))
                assert len(per.alvo_texto(escopo, p.inicio, hoje)) <= 32
    assert pior == 31
    assert per.periodo_texto("quinzena", date(2025, 12, 29), date(2026, 1, 20)) == "Quinzena de 29/12/25 a 11/01/26"


def test_frases_do_resumo_tem_ate_90_caracteres(client, m):
    for escopo, inicio in (("semana", SEMANA), ("quinzena", QUINZENA)):
        frases = _get(client, m, escopo, inicio).json()["resumo_periodo"]["frases"]
        assert frases and all(0 < len(f) <= 90 for f in frases)


def test_nada_do_texto_vai_a_log(client, session, m, caplog):
    _texto(session, m, SEMANA, texto="MARCA-SINTETICA-LOG")
    with caplog.at_level(logging.DEBUG):
        assert _get(client, m).status_code == 200
        _get(client, m, inicio=SEMANA_FORA)
    assert "MARCA-SINTETICA-LOG" not in caplog.text and SEMANA not in caplog.text


# ------------------------------------------------------------------ a recuperacao nas frases (#896)
def _rec(frases):
    return [f for f in frases if f.split(":")[0] in ("Sono", "VFC", "FC de repouso")]


def test_frases_da_recuperacao_na_tela_do_professor(client, session, m):
    """Uma linha por medida com dado, na voz do professor (sem segunda pessoa), ate 90 caracteres; so as noites do proprio aluno."""
    seg = date.fromisoformat(SEMANA)
    nt.normal(session, m["ana"], seg)
    nt.periodo(session, m["ana"], seg, sono=nt.SONO_DENTRO, vfc=nt.VFC_ABAIXO, fc=nt.FC_ACIMA)
    nt.normal(session, m["bia"], seg, vfc=[100] * 14)  # outro aluno: nada disso aparece
    nt.periodo(session, m["bia"], seg, sono=[300] * 7, vfc=[10] * 7, fc=[90] * 7)
    frases = _get(client, m).json()["resumo_periodo"]["frases"]
    assert _rec(frases) == ["Sono: 7 h 3 min por noite, dentro do normal.", "VFC: 43 ms, 5 ms abaixo do normal de 48 ms.",
                            "FC de repouso: 60 bpm, 8 bpm acima do normal de 52 bpm."]
    assert all(0 < len(f) <= 90 for f in frases) and not any(re.search(r"(?<!\w)(você|seu|sua)(?!\w)", f, re.I) for f in frases)
    assert not any(re.search(r"\d{4}-\d{2}-\d{2}", f) for f in frases)


def test_frases_da_recuperacao_na_quinzena_e_sem_noite_sem_linha(client, session, m):
    assert _rec(_get(client, m, "quinzena", QUINZENA).json()["resumo_periodo"]["frases"]) == []  # sem noite: nenhuma linha, nenhum "falta"
    seg = date.fromisoformat(QUINZENA)
    nt.periodo(session, m["ana"], seg, vfc=[41, 43, 43, 44, 45, 45, 46])  # 7 de 14 noites: abaixo do minimo de 8
    assert _rec(_get(client, m, "quinzena", QUINZENA).json()["resumo_periodo"]["frases"]) == ["VFC: 7 de 14 noites com dado nesta quinzena; sem comparação com o normal."]
