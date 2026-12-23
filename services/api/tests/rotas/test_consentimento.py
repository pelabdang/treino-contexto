"""Consentimento registrado pelo atleta (issue #501, ADR 0016, item 7). Sessao de verdade; pessoas e e-mails FICTICIOS."""

from datetime import datetime, timedelta, timezone

import pytest
from app.db.models import Assessoria, Atividade, Atleta, ConsentimentoEvento, Professor, VinculoProfessorAtleta
from app.db.session import get_session
from app.main import criar_app
from app.servicos import conta as svc_conta
from app.servicos.consentimento import TERMO_ESCOPO, TERMO_TEXTO, TERMO_VIGENTE
from app.servicos.professor import agora_utc
from fastapi.testclient import TestClient
from sqlalchemy import select

SENHA = "senha-de-teste-123"
AGORA = datetime(2026, 11, 18, 12, 0, tzinfo=timezone.utc)
OBS = "obs-sintetica-do-treino"


@pytest.fixture
def app(session):
    a = criar_app("http://localhost:8081")
    a.dependency_overrides[get_session] = lambda: session
    a.dependency_overrides[agora_utc] = lambda: AGORA
    return a


@pytest.fixture
def client(app):
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture
def mundo(session):
    ass = Assessoria(nome="Assessoria Teste")
    session.add(ass)
    session.flush()
    ana, bia = (Atleta(nome=n, assessoria_id=ass.id) for n in ("Ana Teste", "Bia Teste"))
    paulo, lia = (Professor(nome=n, assessoria_id=ass.id) for n in ("Paulo Teste", "Lia Teste"))
    session.add_all([ana, bia, paulo, lia])
    session.flush()
    for a in (ana, bia):
        session.add(Atividade(atleta_id=a.id, fonte="t", fonte_id=str(a.id), modalidade="corrida", inicio=AGORA - timedelta(days=1),
                              duracao_s=1800, tipo_treino="leve", tipo_origem="semana_padrao", tipo_versao="tipo_treino@1",
                              tipo_divergencia="sem_esforco"))
    # vinculos criados pelo operador, SEM consentimento
    session.add_all([VinculoProfessorAtleta(professor_id=paulo.id, atleta_id=ana.id),
                     VinculoProfessorAtleta(professor_id=paulo.id, atleta_id=bia.id)])
    for email, kw in (("ana@exemplo.com", dict(atleta_id=ana.id)), ("bia@exemplo.com", dict(atleta_id=bia.id)),
                      ("paulo@exemplo.com", dict(professor_id=paulo.id)), ("lia@exemplo.com", dict(professor_id=lia.id))):
        svc_conta.criar_conta(session, email, SENHA, **kw)
    session.commit()
    return dict(ana=ana.id, bia=bia.id, paulo=paulo.id, lia=lia.id)


def _h(client, quem):
    r = client.post("/sessao", json={"email": f"{quem}@exemplo.com", "senha": SENHA})
    return {"Authorization": f"Bearer {r.json()['token']}"}


def _aceitar(client, mundo, quem="ana", prof="paulo", versao=TERMO_VIGENTE):
    return client.put(f"/atletas/{mundo[quem]}/professores/{mundo[prof]}/consentimento", json={"termo_versao": versao}, headers=_h(client, quem))


def _alunos(client, mundo):
    j = client.get(f"/professores/{mundo['paulo']}/caixa-do-dia", headers=_h(client, "paulo")).json()
    return sorted(a["atleta_id"] for a in j["alunos"]) + sorted(n["atleta_id"] for n in j["novos"])


# ---------- o termo ----------

def test_o_termo_vem_marcado_como_provisorio_e_so_com_sessao(client, mundo):
    assert client.get("/termo-de-consentimento").status_code == 401
    for quem in ("ana", "paulo"):
        r = client.get("/termo-de-consentimento", headers=_h(client, quem))
        assert r.status_code == 200
        assert r.json() == {"versao": TERMO_VIGENTE, "provisorio": True, "texto": TERMO_TEXTO, "escopo": TERMO_ESCOPO}
    assert TERMO_VIGENTE == "termo@2" and "provisório" in TERMO_TEXTO


# ---------- registrar ----------

def test_vinculo_sem_consentimento_aparece_como_aguardando_o_atleta(client, mundo):
    j = client.get(f"/atletas/{mundo['ana']}/professores", headers=_h(client, "ana")).json()
    assert j["termo_vigente"] == TERMO_VIGENTE
    assert [(p["professor_id"], p["nome"], p["consentimento"], p["termo_versao"]) for p in j["professores"]] == [
        (mundo["paulo"], "Paulo Teste", False, None)]


def test_aceitar_grava_data_e_versao_juntas_e_um_evento(client, session, mundo):
    r = _aceitar(client, mundo)
    assert r.status_code == 200
    j = r.json()
    assert j["consentimento"] is True and j["termo_versao"] == TERMO_VIGENTE and j["consentimento_revogado_em"] is None
    v = session.get(VinculoProfessorAtleta, (mundo["paulo"], mundo["ana"]))
    assert v.termo_versao == TERMO_VIGENTE and v.consentimento_em is not None
    ev = session.scalars(select(ConsentimentoEvento)).all()
    assert [(e.atleta_id, e.professor_id, e.acao, e.termo_versao) for e in ev] == [(mundo["ana"], mundo["paulo"], "aceito", TERMO_VIGENTE)]
    assert client.get(f"/atletas/{mundo['ana']}/professores", headers=_h(client, "ana")).json()["professores"][0]["consentimento"] is True


def test_aceitar_de_novo_nao_duplica_o_evento(client, session, mundo):
    _aceitar(client, mundo)
    assert _aceitar(client, mundo).status_code == 200
    assert len(session.scalars(select(ConsentimentoEvento)).all()) == 1


def test_versao_diferente_da_vigente_da_409_e_nao_grava(client, session, mundo):
    r = _aceitar(client, mundo, versao="termo@99")
    assert r.status_code == 409
    assert session.get(VinculoProfessorAtleta, (mundo["paulo"], mundo["ana"])).consentimento_em is None
    assert session.scalars(select(ConsentimentoEvento)).all() == []


def test_sem_vinculo_criado_pelo_operador_o_atleta_nao_se_vincula(client, mundo):
    r = _aceitar(client, mundo, prof="lia")  # lia nao tem vinculo com a ana
    assert r.status_code == 404


def test_corpo_invalido_da_422_sem_repetir_o_enviado(client, mundo):
    r = client.put(f"/atletas/{mundo['ana']}/professores/{mundo['paulo']}/consentimento", json={"termo_versao": ""}, headers=_h(client, "ana"))
    assert r.status_code == 422 and "input" not in r.text


# ---------- quem pode ----------

def test_so_o_atleta_dono_registra_e_retira(client, mundo):
    url = f"/atletas/{mundo['ana']}/professores/{mundo['paulo']}/consentimento"
    corpo = {"termo_versao": TERMO_VIGENTE}
    assert client.put(url, json=corpo).status_code == 401
    for quem in ("paulo", "bia", "lia"):
        h = _h(client, quem)
        assert client.put(url, json=corpo, headers=h).status_code == 404, quem
        assert client.delete(url, headers=h).status_code == 404, quem
        assert client.get(f"/atletas/{mundo['ana']}/professores", headers=h).status_code == 404, quem


def test_o_professor_nao_aceita_em_nome_do_atleta_e_nada_muda(client, session, mundo):
    client.put(f"/atletas/{mundo['ana']}/professores/{mundo['paulo']}/consentimento", json={"termo_versao": TERMO_VIGENTE}, headers=_h(client, "paulo"))
    assert session.get(VinculoProfessorAtleta, (mundo["paulo"], mundo["ana"])).consentimento_em is None
    assert _alunos(client, mundo) == []


# ---------- o efeito na caixa do professor ----------

def test_antes_do_aceite_o_professor_nao_ve_o_aluno_e_depois_ve(client, mundo):
    assert _alunos(client, mundo) == []
    _aceitar(client, mundo)
    assert mundo["ana"] in _alunos(client, mundo) and mundo["bia"] not in _alunos(client, mundo)


def test_retirar_tira_o_aluno_da_caixa_na_hora_apaga_o_vinculo_e_mantem_os_dados(client, session, mundo):
    """ADR 0018, item 3: desfazer apaga a conexao (antes mantinha o vinculo revogado). O DELETE antigo e o apelido."""
    _aceitar(client, mundo)
    assert mundo["ana"] in _alunos(client, mundo)
    r = client.delete(f"/atletas/{mundo['ana']}/professores/{mundo['paulo']}/consentimento", headers=_h(client, "ana"))
    assert r.status_code == 204
    assert _alunos(client, mundo) == []  # na mesma leitura seguinte
    corpo = client.get(f"/professores/{mundo['paulo']}/caixa-do-dia", headers=_h(client, "paulo")).text
    assert "Ana Teste" not in corpo
    assert session.get(VinculoProfessorAtleta, (mundo["paulo"], mundo["ana"])) is None  # a conexao some
    assert session.scalars(select(Atividade).where(Atividade.atleta_id == mundo["ana"])).first() is not None  # os dados ficam
    assert [e.acao for e in session.scalars(select(ConsentimentoEvento).order_by(ConsentimentoEvento.id))] == ["aceito", "revogado"]
    assert client.get(f"/atletas/{mundo['ana']}/professores", headers=_h(client, "ana")).json()["professores"] == []  # some da lista do atleta


def test_retirar_barra_o_put_em_lote_do_tipo_com_o_mesmo_404_de_inexistente(client, session, mundo):
    _aceitar(client, mundo)
    ativ = session.scalars(select(Atividade).where(Atividade.atleta_id == mundo["ana"])).one().id
    h = _h(client, "paulo")
    url = f"/professores/{mundo['paulo']}/tipos-de-treino"
    assert client.put(url, json=[{"atividade_id": ativ, "tipo_treino": "longo"}], headers=h).status_code == 200
    client.delete(f"/atletas/{mundo['ana']}/professores/{mundo['paulo']}/consentimento", headers=_h(client, "ana"))
    retirado = client.put(url, json=[{"atividade_id": ativ, "tipo_treino": "leve"}], headers=h)
    inexistente = client.put(url, json=[{"atividade_id": 999999, "tipo_treino": "leve"}], headers=h)
    assert retirado.status_code == 404 and retirado.content == inexistente.content
    session.expire_all()
    assert session.get(Atividade, ativ).tipo_treino == "longo"  # o que o professor confirmou antes continua


def test_retirar_nao_muda_a_caixa_dos_outros_alunos(client, mundo):
    _aceitar(client, mundo, "ana")
    _aceitar(client, mundo, "bia")
    assert {mundo["ana"], mundo["bia"]} <= set(_alunos(client, mundo))
    client.delete(f"/atletas/{mundo['ana']}/professores/{mundo['paulo']}/consentimento", headers=_h(client, "ana"))
    resto = _alunos(client, mundo)
    assert mundo["bia"] in resto and mundo["ana"] not in resto


def test_depois_de_retirar_o_aceite_de_novo_pede_codigo_novo(client, session, mundo):
    _aceitar(client, mundo)
    client.delete(f"/atletas/{mundo['ana']}/professores/{mundo['paulo']}/consentimento", headers=_h(client, "ana"))
    assert _aceitar(client, mundo).status_code == 404  # o vinculo acabou; reconectar e com codigo (#660)
    assert mundo["ana"] not in _alunos(client, mundo)


def test_retirar_duas_vezes_da_404_e_nao_grava_evento_novo(client, session, mundo):
    url = f"/atletas/{mundo['ana']}/professores/{mundo['paulo']}/consentimento"
    h = _h(client, "ana")
    assert client.delete(url, headers=h).status_code == 204  # vinculo do operador sem aceite: some, sem evento
    assert list(session.scalars(select(ConsentimentoEvento))) == []
    assert client.delete(url, headers=h).status_code == 404


def test_retirar_de_professor_sem_vinculo_da_404(client, mundo):
    assert client.delete(f"/atletas/{mundo['ana']}/professores/{mundo['lia']}/consentimento", headers=_h(client, "ana")).status_code == 404


# ---------- versao do termo ----------

def test_versao_antiga_do_termo_vale_como_sem_consentimento_ate_aceitar_de_novo(client, session, mundo):
    _aceitar(client, mundo)
    assert mundo["ana"] in _alunos(client, mundo)
    session.get(VinculoProfessorAtleta, (mundo["paulo"], mundo["ana"])).termo_versao = "termo@antigo"
    session.commit()
    assert mundo["ana"] not in _alunos(client, mundo)  # o filtro e o unico que decide
    j = client.get(f"/atletas/{mundo['ana']}/professores", headers=_h(client, "ana")).json()["professores"][0]
    assert j["consentimento"] is False and j["termo_desatualizado"] is True
    assert _aceitar(client, mundo).status_code == 200
    assert mundo["ana"] in _alunos(client, mundo)


def test_vinculo_aceito_na_termo_0_cai_para_termo_desatualizado_ate_o_novo_aceite(client, session, mundo):
    """#662: o `termo@1` derruba os vinculos da `termo@0-provisorio` (aprovado pelo Theo, ADR 0018, decisao 12)."""
    session.add(ConsentimentoEvento(atleta_id=mundo["ana"], professor_id=mundo["paulo"], acao="aceito", termo_versao="termo@0-provisorio",
                                    ocorrida_em=AGORA - timedelta(days=9)))
    v = session.get(VinculoProfessorAtleta, (mundo["paulo"], mundo["ana"]))
    v.consentimento_em, v.termo_versao = AGORA - timedelta(days=9), "termo@0-provisorio"
    session.commit()
    assert mundo["ana"] not in _alunos(client, mundo)  # o professor nao ve ate o novo aceite
    j = client.get(f"/atletas/{mundo['ana']}/professores", headers=_h(client, "ana")).json()["professores"][0]
    assert (j["estado"], j["consentimento"], j["termo_desatualizado"]) == ("termo_desatualizado", False, True)
    assert _aceitar(client, mundo, versao="termo@0-provisorio").status_code == 409  # a versao velha nao serve mais
    assert _aceitar(client, mundo).status_code == 200
    assert mundo["ana"] in _alunos(client, mundo)


def test_vinculo_aceito_na_termo_1_cai_para_sem_consentimento_ate_o_novo_aceite_na_termo_2(client, session, mundo):
    """#760: o `termo@2` derruba os vinculos da `termo@1` (ADR 0019, "Consequencias"); aceitar de novo a `@2` os traz de volta."""
    assert TERMO_VIGENTE == "termo@2"
    session.add(ConsentimentoEvento(atleta_id=mundo["ana"], professor_id=mundo["paulo"], acao="aceito", termo_versao="termo@1",
                                    ocorrida_em=AGORA - timedelta(days=9)))
    v = session.get(VinculoProfessorAtleta, (mundo["paulo"], mundo["ana"]))
    v.consentimento_em, v.termo_versao = AGORA - timedelta(days=9), "termo@1"
    session.commit()
    assert mundo["ana"] not in _alunos(client, mundo)  # o professor nao ve ate o novo aceite
    j = client.get(f"/atletas/{mundo['ana']}/professores", headers=_h(client, "ana")).json()["professores"][0]
    assert (j["estado"], j["consentimento"], j["termo_desatualizado"], j["termo_versao"]) == ("termo_desatualizado", False, True, "termo@1")
    assert _aceitar(client, mundo, versao="termo@1").status_code == 409  # a versao velha nao serve mais
    assert session.get(VinculoProfessorAtleta, (mundo["paulo"], mundo["ana"])).termo_versao == "termo@1"
    assert _aceitar(client, mundo).status_code == 200  # novo aceite, na versao vigente
    assert mundo["ana"] in _alunos(client, mundo)
    j = client.get(f"/atletas/{mundo['ana']}/professores", headers=_h(client, "ana")).json()["professores"][0]
    assert (j["estado"], j["consentimento"], j["termo_versao"]) == ("ativo", True, "termo@2")
    novos = session.scalars(select(ConsentimentoEvento).where(ConsentimentoEvento.termo_versao == "termo@2")).all()
    assert [(e.atleta_id, e.professor_id, e.acao) for e in novos] == [(mundo["ana"], mundo["paulo"], "aceito")]


def test_termo_2_texto_e_escopo_dizem_o_que_a_meta_17_faz_e_o_que_ainda_nao_existe():
    t = TERMO_TEXTO
    assert t.startswith("Termo de consentimento (provisório).") and t.endswith("você terá de aceitar de novo.")
    assert "hoje ele é gerado sozinho" not in t  # a frase da @1 sai: o da IA so nasce no toque
    for trecho in ("Gerar feedback da IA", "da IA", "editado em", "sem a parte do check-in", "quando o professor pede",
                   "Nenhuma rotina do aplicativo gera esse feedback sozinha",
                   "o professor pode escrever o resumo de uma semana ou de uma quinzena sua", "O resumo também leva o sono", "o valor típico das suas noites", "noites de antes do período", "não leva a data de nenhuma noite", "e você vê no aplicativo o que ele escreveu", "esse pedido é dele, não seu",
                   'Você também pode tocar em "Gerar feedback da IA" no resumo de uma semana ou de uma quinzena. Esse pedido é seu e só acontece quando você toca', "sem os textos do professor, e o texto volta marcado como \"da IA\". O professor pode ver esse texto.", "de cada semana e de cada quinzena (o que ele escreveu e o da IA",
                   "Junto de cada exemplo de treino vão a modalidade e o tipo daquele treino, de um aluno dele (que pode ser você), sem nome, sem identificação e sem data", "(de treino, de semana e de quinzena)", "você recebe um novo aviso e precisa aceitar de novo",
                   "os 10 últimos feedbacks", "500 caracteres", "nunca os de aluno desconectado", "(o do professor e o da IA)",
                   "variabilidade da frequência cardíaca e a frequência cardíaca de repouso"):
        assert trecho in t, trecho
    assert "opções rápidas" in t and "atalhos" not in t and "sem filtro de nomes" not in t
    assert "sem sono" not in t
    assert "poderá incluir" not in t and "Mais adiante o resumo" not in t and "Hoje o resumo leva" not in t  # #898: a recuperação no presente, sem números
    assert "esses resumos ainda não existem" not in t and "Ele pode incluir" not in t and "quando existirem" not in t  # a frase velha saiu
    assert "Hoje o aplicativo ainda não mostra esses resumos a você" not in t and "O pedido é do professor, não seu. Nesse caso o resumo do período" not in t  # #888: a frase saiu
    assert TERMO_ESCOPO["ve"][2] == "O feedback de cada treino, semana e quinzena, o escrito por ele e o da IA que você gerou"
    assert (len(TERMO_ESCOPO["ve"]), len(TERMO_ESCOPO["nao_ve"])) == (7, 4)


def test_o_termo_tem_texto_e_as_duas_listas_do_escopo_e_a_consulta_devolve_o_mesmo(client, session, mundo):
    from app.servicos import convite as svc_convite

    assert TERMO_ESCOPO["ve"] and TERMO_ESCOPO["nao_ve"] and (len(TERMO_ESCOPO["ve"]), len(TERMO_ESCOPO["nao_ve"])) == (7, 4)
    assert TERMO_TEXTO.startswith("Termo de consentimento (provisório).")
    codigo = svc_convite.criar(session, mundo["paulo"], None, AGORA).codigo
    session.commit()
    h = _h(client, "ana")
    do_get = client.get("/termo-de-consentimento", headers=h).json()
    da_consulta = client.post(f"/atletas/{mundo['ana']}/convites/consulta", json={"codigo": codigo}, headers=h).json()["termo"]
    assert da_consulta == do_get and do_get["escopo"] == TERMO_ESCOPO and do_get["versao"] == "termo@2"


def test_nada_do_texto_do_atleta_vai_ao_log(client, mundo, caplog):
    import logging

    caplog.set_level(logging.DEBUG)
    _aceitar(client, mundo)
    client.delete(f"/atletas/{mundo['ana']}/professores/{mundo['paulo']}/consentimento", headers=_h(client, "ana"))
    texto = " ".join(r.getMessage() for r in caplog.records)
    assert "Ana Teste" not in texto and "ana@exemplo.com" not in texto and SENHA not in texto and OBS not in texto
