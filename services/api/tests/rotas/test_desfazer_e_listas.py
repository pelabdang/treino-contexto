"""Desfazer pelos dois lados e as listas das conexoes vivas (#661, ADR 0018, itens 3 e 8). Tudo SINTETICO, com sessao de verdade."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.db.models import (
    Assessoria, Atividade, Atleta, ConsentimentoEvento, Conta, Conversa, Convite, Mensagem, Professor, VinculoProfessorAtleta,
)
from app.db.session import get_session
from app.main import criar_app
from app.servicos import consentimento as cons
from app.servicos import conta as svc_conta
from app.servicos import convite as svc_convite
from app.servicos import professor as svc_prof

AGORA = datetime(2026, 11, 29, 15, 0, tzinfo=timezone.utc)  # domingo
SENHA = "uma-senha-longa-de-teste-9"
TERMO = cons.TERMO_VIGENTE
ANA, BIA, DUDU = 1, 2, 3
PAULO, LIA, DAVI = 1, 2, 3


@pytest.fixture
def tempo():
    return {"agora": AGORA}


@pytest.fixture
def client(session, tempo):
    session.add(Assessoria(id=1, nome="Assessoria Teste"))
    session.add_all([Professor(id=PAULO, assessoria_id=1, nome="Carlos Exemplo"), Professor(id=LIA, assessoria_id=1, nome="Marina Teste"),
                     Professor(id=DAVI, assessoria_id=1, nome="Davi Ficticio")])
    session.add_all([Atleta(id=ANA, assessoria_id=1, nome="Ana Modelo"), Atleta(id=BIA, assessoria_id=1, nome="Bruno Exemplo"),
                     Atleta(id=DUDU, assessoria_id=1, nome="Aline Teste")])
    session.flush()
    for email, kw in (("ana@exemplo.com", dict(atleta_id=ANA)), ("bia@exemplo.com", dict(atleta_id=BIA)),
                      ("dudu@exemplo.com", dict(atleta_id=DUDU)), ("paulo@exemplo.com", dict(professor_id=PAULO)),
                      ("lia@exemplo.com", dict(professor_id=LIA)), ("davi@exemplo.com", dict(professor_id=DAVI))):
        svc_conta.criar_conta(session, email, SENHA, **kw)
    session.commit()
    app = criar_app("http://localhost:8081")
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[svc_prof.agora_utc] = lambda: tempo["agora"]
    return TestClient(app, raise_server_exceptions=False)


def _h(client, quem):
    r = client.post("/sessao", json={"email": f"{quem}@exemplo.com", "senha": SENHA})
    return {"Authorization": f"Bearer {r.json()['token']}"}


def _conectar(client, session, quem, atleta_id, professor_id):
    """O caminho de verdade: o professor gera o codigo e o atleta aceita."""
    c = svc_convite.criar(session, professor_id, None, AGORA - timedelta(minutes=5))
    session.commit()
    r = client.post(f"/atletas/{atleta_id}/conexoes", json={"codigo": c.codigo, "termo_versao": TERMO}, headers=_h(client, quem))
    assert r.status_code == 201, r.text


def _treino(session, atleta_id, dias_atras, fonte_id="a", fuso_min=-180):
    session.add(Atividade(atleta_id=atleta_id, fonte="t", fonte_id=f"{fonte_id}{atleta_id}{dias_atras}", modalidade="corrida",
                          inicio=AGORA - timedelta(days=dias_atras), duracao_s=1800, fuso_min=fuso_min))
    session.commit()


def _alunos(client, quem="paulo", professor_id=PAULO):
    return client.get(f"/professores/{professor_id}/alunos", headers=_h(client, quem))


def _caixa_ids(client):
    j = client.get(f"/professores/{PAULO}/caixa-do-dia", headers=_h(client, "paulo")).json()
    return sorted(a["atleta_id"] for a in j["alunos"]) + sorted(n["atleta_id"] for n in j["novos"])


# ---------- GET /professores/{id}/alunos ----------

def test_lista_direta_ordenada_por_nome_com_texto_do_ultimo_treino_sempre_preenchido(client, session):
    for quem, a in (("ana", ANA), ("bia", BIA), ("dudu", DUDU)):
        _conectar(client, session, quem, a, PAULO)
    _treino(session, ANA, 4)  # 25/11, terca
    _treino(session, BIA, 20)  # ha mais de 14 dias
    r = _alunos(client)
    assert r.status_code == 200
    j = r.json()
    assert isinstance(j, list)  # lista direta, sem envelope
    assert [x["nome"] for x in j] == ["Aline Teste", "Ana Modelo", "Bruno Exemplo"]
    assert all(set(x) == {"atleta_id", "nome", "conectado_desde", "conectado_texto", "ultimo_treino_texto"} for x in j)
    textos = {x["atleta_id"]: x["ultimo_treino_texto"] for x in j}
    assert textos[ANA] == "Último treino: qua, 25/11"
    assert textos[BIA] == "Sem treino nos últimos 14 dias"  # treino antigo
    assert textos[DUDU] == "Sem treino nos últimos 14 dias"  # nenhum treino
    assert all(x["ultimo_treino_texto"] for x in j)
    assert j[0]["conectado_desde"].startswith("2026-11-29T15:00:00")
    assert all(x["conectado_texto"] == "Conectado desde 29/11/26" for x in j)


def test_texto_do_ultimo_treino_usa_a_data_local_e_o_dia_da_semana(client, session):
    _conectar(client, session, "ana", ANA, PAULO)
    _treino(session, ANA, 4)  # 2026-11-25 15:00 UTC = quarta, em Sao Paulo
    assert _alunos(client).json()[0]["ultimo_treino_texto"] == "Último treino: qua, 25/11"


def test_o_limite_dos_14_dias(client, session):
    _conectar(client, session, "ana", ANA, PAULO)
    _treino(session, ANA, 13)
    assert _alunos(client).json()[0]["ultimo_treino_texto"].startswith("Último treino")
    session.query(Atividade).delete()
    session.commit()
    _treino(session, ANA, 14)
    assert _alunos(client).json()[0]["ultimo_treino_texto"] == "Sem treino nos últimos 14 dias"


def test_so_as_conexoes_vivas_do_proprio_professor(client, session):
    _conectar(client, session, "ana", ANA, PAULO)
    _conectar(client, session, "bia", BIA, LIA)  # aluno de outro professor
    session.add(VinculoProfessorAtleta(professor_id=PAULO, atleta_id=DUDU))  # vinculo do operador, sem aceite
    session.commit()
    assert [x["atleta_id"] for x in _alunos(client).json()] == [ANA]
    assert _alunos(client, "paulo", LIA).status_code == 404  # professor do caminho que nao e o da sessao


def test_lista_vazia_e_uma_lista(client):
    assert _alunos(client).json() == []


# ---------- desfazer pelo professor ----------

def test_professor_desfaz_e_o_aluno_some_de_tudo_na_leitura_seguinte(client, session):
    for quem, a in (("ana", ANA), ("bia", BIA)):
        _conectar(client, session, quem, a, PAULO)
    _treino(session, ANA, 1)
    antes = _caixa_ids(client)
    assert {ANA, BIA} <= set(antes)
    r = client.delete(f"/professores/{PAULO}/alunos/{ANA}", headers=_h(client, "paulo"))
    assert r.status_code == 204 and r.content == b""
    # nenhuma resposta traz o atleta nem conta com ele
    assert [x["atleta_id"] for x in _alunos(client).json()] == [BIA]
    assert _caixa_ids(client) == [i for i in antes if i != ANA]
    assert "Ana Modelo" not in client.get(f"/professores/{PAULO}/caixa-do-dia", headers=_h(client, "paulo")).text
    ativ = session.scalars(select(Atividade)).one().id
    put = client.put(f"/professores/{PAULO}/tipos-de-treino", json=[{"atividade_id": ativ, "tipo_treino": "longo"}], headers=_h(client, "paulo"))
    inexistente = client.put(f"/professores/{PAULO}/tipos-de-treino", json=[{"atividade_id": 99999, "tipo_treino": "longo"}], headers=_h(client, "paulo"))
    assert put.status_code == 404 and put.content == inexistente.content
    # some da lista do atleta; os dados dele ficam
    assert client.get(f"/atletas/{ANA}/professores", headers=_h(client, "ana")).json()["professores"] == []
    assert session.get(Atividade, ativ) is not None
    # a linha do vinculo foi apagada; so o evento guarda quem desfez
    assert session.get(VinculoProfessorAtleta, (PAULO, ANA)) is None
    eventos = list(session.scalars(select(ConsentimentoEvento).where(ConsentimentoEvento.atleta_id == ANA).order_by(ConsentimentoEvento.id)))
    assert [e.acao for e in eventos] == ["aceito", "desfeito_pelo_professor"]
    assert eventos[1].convite_id == eventos[0].convite_id is not None and eventos[1].professor_id == PAULO


def test_desfazer_aluno_inexistente_ou_fora_do_filtro_tem_o_mesmo_404(client, session):
    _conectar(client, session, "bia", BIA, LIA)  # aluno de outro professor
    session.add(VinculoProfessorAtleta(professor_id=PAULO, atleta_id=DUDU))  # sem aceite
    session.commit()
    h = _h(client, "paulo")
    respostas = [client.delete(f"/professores/{PAULO}/alunos/{i}", headers=h) for i in (BIA, DUDU, 999)]
    assert {r.status_code for r in respostas} == {404} and len({r.content for r in respostas}) == 1
    assert respostas[0].json()["detail"][0]["type"] == "atleta_nao_encontrado"
    assert session.get(VinculoProfessorAtleta, (LIA, BIA)) is not None and session.get(VinculoProfessorAtleta, (PAULO, DUDU)) is not None
    assert session.scalar(select(func.count()).select_from(ConsentimentoEvento).where(ConsentimentoEvento.acao == "desfeito_pelo_professor")) == 0


def test_repetir_o_desfazer_do_professor_da_404(client, session):
    _conectar(client, session, "ana", ANA, PAULO)
    h = _h(client, "paulo")
    assert client.delete(f"/professores/{PAULO}/alunos/{ANA}", headers=h).status_code == 204
    assert client.delete(f"/professores/{PAULO}/alunos/{ANA}", headers=h).status_code == 404
    assert session.scalar(select(func.count()).select_from(ConsentimentoEvento).where(ConsentimentoEvento.acao == "desfeito_pelo_professor")) == 1


def test_o_atleta_nao_usa_a_rota_do_professor_e_o_contrario(client, session):
    _conectar(client, session, "ana", ANA, PAULO)
    assert client.delete(f"/professores/{PAULO}/alunos/{ANA}", headers=_h(client, "ana")).status_code == 404
    assert client.get(f"/professores/{PAULO}/alunos", headers=_h(client, "ana")).status_code == 404
    assert client.delete(f"/atletas/{ANA}/conexoes/{PAULO}", headers=_h(client, "paulo")).status_code == 404
    assert session.get(VinculoProfessorAtleta, (PAULO, ANA)) is not None


def test_desfazer_apaga_as_conversas_do_professor_sobre_o_aluno_e_so_elas(client, session):
    _conectar(client, session, "ana", ANA, PAULO)
    _conectar(client, session, "bia", BIA, PAULO)
    conta = {c.professor_id or -c.atleta_id: c.id for c in session.scalars(select(Conta))}

    def conversa(atleta, papel, dono):
        c = Conversa(atleta_id=atleta, dono_papel=papel, dono_conta_id=dono, titulo="pergunta sintetica")
        session.add(c)
        session.flush()
        session.add(Mensagem(conversa_id=c.id, ordem=1, pergunta="p", resposta="r", estado="respondida", versao_checagens="v", versao_prompt="v"))
        return c.id

    do_prof_ana = conversa(ANA, "professor", conta[PAULO])
    do_prof_bia = conversa(BIA, "professor", conta[PAULO])
    de_outro_prof_ana = conversa(ANA, "professor", conta[LIA])
    do_atleta_ana = conversa(ANA, "atleta", conta[-ANA])
    session.commit()
    assert client.delete(f"/professores/{PAULO}/alunos/{ANA}", headers=_h(client, "paulo")).status_code == 204
    session.expire_all()
    restam = {c.id for c in session.scalars(select(Conversa))}
    assert restam == {do_prof_bia, de_outro_prof_ana, do_atleta_ana}
    assert session.scalar(select(func.count()).select_from(Mensagem)) == 3
    # o desfazer do atleta tambem apaga as conversas do professor sobre ele
    assert client.delete(f"/atletas/{BIA}/conexoes/{PAULO}", headers=_h(client, "bia")).status_code == 204
    session.expire_all()
    assert {c.id for c in session.scalars(select(Conversa))} == {de_outro_prof_ana, do_atleta_ana}


def test_reconectar_e_com_codigo_novo_e_com_o_termo_vigente(client, session):
    _conectar(client, session, "ana", ANA, PAULO)
    client.delete(f"/professores/{PAULO}/alunos/{ANA}", headers=_h(client, "paulo"))
    assert _alunos(client).json() == []
    _conectar(client, session, "ana", ANA, PAULO)
    assert [x["atleta_id"] for x in _alunos(client).json()] == [ANA]
    assert [e.acao for e in session.scalars(select(ConsentimentoEvento).order_by(ConsentimentoEvento.id))] == ["aceito", "desfeito_pelo_professor", "aceito"]
    assert session.scalar(select(func.count()).select_from(Convite).where(Convite.atleta_id == ANA)) == 2


# ---------- desfazer pelo atleta ----------

def test_atleta_desconecta_pelo_caminho_novo_e_pelo_apelido_antigo(client, session):
    _conectar(client, session, "ana", ANA, PAULO)
    _conectar(client, session, "ana", ANA, LIA)
    h = _h(client, "ana")
    assert client.delete(f"/atletas/{ANA}/conexoes/{PAULO}", headers=h).status_code == 204
    assert [x["atleta_id"] for x in _alunos(client).json()] == []
    assert client.delete(f"/atletas/{ANA}/professores/{LIA}/consentimento", headers=h).status_code == 204  # apelido
    assert client.get(f"/atletas/{ANA}/professores", headers=h).json()["professores"] == []
    assert [e.acao for e in session.scalars(select(ConsentimentoEvento).where(ConsentimentoEvento.acao != "aceito"))] == ["revogado", "revogado"]
    assert session.scalar(select(func.count()).select_from(VinculoProfessorAtleta)) == 0
    assert client.delete(f"/atletas/{ANA}/conexoes/{PAULO}", headers=h).status_code == 404


def test_atleta_de_outro_e_sem_conexao_dao_404(client, session):
    _conectar(client, session, "ana", ANA, PAULO)
    assert client.delete(f"/atletas/{ANA}/conexoes/{PAULO}", headers=_h(client, "bia")).status_code == 404
    assert client.delete(f"/atletas/{BIA}/conexoes/{PAULO}", headers=_h(client, "bia")).status_code == 404
    assert session.get(VinculoProfessorAtleta, (PAULO, ANA)) is not None


# ---------- GET /atletas/{id}/professores ----------

def test_lista_do_atleta_com_estado_e_a_linha_pronta_seu_professor(client, session):
    h = _h(client, "ana")
    j = client.get(f"/atletas/{ANA}/professores", headers=h).json()
    assert j["professores"] == [] and j["seu_professor"] == {
        "texto": "Tem um código do seu professor?", "rotulo_falado": "Tem um código do seu professor? Digitar o código.",
        "quantidade": 0, "acao": "Digitar"}
    _conectar(client, session, "ana", ANA, PAULO)
    j = client.get(f"/atletas/{ANA}/professores", headers=h).json()
    assert [p["estado"] for p in j["professores"]] == ["ativo"]
    assert j["seu_professor"] == {"texto": "Carlos vê seus treinos e check-ins", "quantidade": 1, "acao": None,
                                  "rotulo_falado": "Carlos Exemplo vê seus treinos e check-ins. Abre suas conexões."}
    _conectar(client, session, "ana", ANA, LIA)
    j = client.get(f"/atletas/{ANA}/professores", headers=h).json()
    assert [p["nome"] for p in j["professores"]] == ["Carlos Exemplo", "Marina Teste"]  # ordem de nome, a mesma da linha
    assert j["seu_professor"]["texto"] == "Carlos e mais 1 veem seus treinos e check-ins"
    assert j["seu_professor"]["rotulo_falado"] == "Carlos Exemplo e Marina Teste veem seus treinos e check-ins. Abre suas conexões."
    _conectar(client, session, "ana", ANA, DAVI)
    j = client.get(f"/atletas/{ANA}/professores", headers=h).json()
    assert [p["nome"] for p in j["professores"]] == ["Carlos Exemplo", "Davi Ficticio", "Marina Teste"]
    assert j["seu_professor"]["texto"] == "Carlos e mais 2 veem seus treinos e check-ins" and j["seu_professor"]["quantidade"] == 3
    assert j["seu_professor"]["rotulo_falado"] == "Carlos Exemplo, Davi Ficticio e Marina Teste veem seus treinos e check-ins. Abre suas conexões."


def test_o_estado_de_cada_conexao(client, session):
    _conectar(client, session, "ana", ANA, PAULO)
    session.add(VinculoProfessorAtleta(professor_id=LIA, atleta_id=ANA))  # operador, sem aceite
    session.add(VinculoProfessorAtleta(professor_id=DAVI, atleta_id=ANA, consentimento_em=AGORA - timedelta(days=9), termo_versao="termo@antigo"))
    session.commit()
    j = client.get(f"/atletas/{ANA}/professores", headers=_h(client, "ana")).json()
    assert {p["nome"]: p["estado"] for p in j["professores"]} == {"Carlos Exemplo": "ativo", "Marina Teste": "aguardando", "Davi Ficticio": "termo_desatualizado"}
    # o texto pronto da data so existe na conexao ativa
    assert {p["nome"]: p["conectado_texto"] for p in j["professores"]} == {
        "Carlos Exemplo": "Conectado desde 29/11/26", "Marina Teste": None, "Davi Ficticio": None}
    # so quem de fato ve os dados entra na linha
    assert j["seu_professor"]["quantidade"] == 1 and j["seu_professor"]["texto"] == "Carlos vê seus treinos e check-ins"


def test_nada_do_desfazer_vai_ao_log(client, session, caplog):
    _conectar(client, session, "ana", ANA, PAULO)
    client.get(f"/professores/{PAULO}/alunos", headers=_h(client, "paulo"))
    client.delete(f"/professores/{PAULO}/alunos/{ANA}", headers=_h(client, "paulo"))
    assert "Ana Modelo" not in caplog.text and "Carlos Exemplo" not in caplog.text


# ---------- exclusao da conta ----------

def test_excluir_o_atleta_apaga_convites_usados_tentativas_e_eventos(client, session):
    from app.db.models import TentativaConvite
    from app.servicos import exclusao

    _conectar(client, session, "ana", ANA, PAULO)
    client.post(f"/atletas/{ANA}/conexoes", json={"codigo": "ZZZZ-ZZZ2", "termo_versao": TERMO}, headers=_h(client, "ana"))  # uma falha
    aberto = svc_convite.criar(session, PAULO, "Bia", AGORA)
    session.commit()
    assert session.scalar(select(func.count()).select_from(TentativaConvite)) == 1
    exclusao.excluir_atleta(session, ANA)
    assert session.scalar(select(func.count()).select_from(TentativaConvite)) == 0
    assert session.scalars(select(Convite).where(Convite.atleta_id == ANA)).first() is None
    assert session.scalar(select(func.count()).select_from(ConsentimentoEvento)) == 0
    assert session.get(Convite, aberto.convite_id) is not None  # convite aberto do professor nao e do atleta


def test_conectado_texto_usa_a_data_local_e_dois_digitos_de_ano(client, session):
    _conectar(client, session, "ana", ANA, PAULO)
    v = session.get(VinculoProfessorAtleta, (PAULO, ANA))
    v.consentimento_em = datetime(2026, 11, 10, 1, 30, tzinfo=timezone.utc)  # 09/11 22:30 em Sao Paulo
    session.commit()
    assert client.get(f"/atletas/{ANA}/professores", headers=_h(client, "ana")).json()["professores"][0]["conectado_texto"] == "Conectado desde 09/11/26"
    assert _alunos(client).json()[0]["conectado_texto"] == "Conectado desde 09/11/26"
