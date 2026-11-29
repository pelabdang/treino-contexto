"""Consulta e aceite do codigo de convite (#660, ADR 0018, itens 2 e 5). Contas, nomes e codigos SINTETICOS, com sessao de verdade."""

from __future__ import annotations

import logging
import threading
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Assessoria, Atleta, ConsentimentoEvento, Convite, Professor, TentativaConvite, VinculoProfessorAtleta
from app.db.session import get_session
from app.main import criar_app
from app.servicos import conexao as svc_conexao
from app.servicos import consentimento as cons
from app.servicos import conta as svc_conta
from app.servicos import convite as svc_convite
from app.servicos import professor as svc_prof

from tests.rotas.conftest import TEST_DATABASE_URL

AGORA = datetime(2026, 11, 29, 15, 0, tzinfo=timezone.utc)
SENHA = "uma-senha-longa-de-teste-9"
TERMO = cons.TERMO_VIGENTE


@pytest.fixture
def tempo():
    return {"agora": AGORA}


@pytest.fixture
def mundo(session):
    session.add(Assessoria(id=1, nome="Assessoria Teste"))
    session.add_all([Professor(id=1, assessoria_id=1, nome="Paulo Teste"), Professor(id=2, assessoria_id=1, nome="Lia Teste")])
    session.add_all([Atleta(id=1, assessoria_id=1, nome="Ana Teste"), Atleta(id=2, assessoria_id=1, nome="Bia Teste")])
    session.flush()
    for email, kw in (("ana@exemplo.com", dict(atleta_id=1)), ("bia@exemplo.com", dict(atleta_id=2)),
                      ("paulo@exemplo.com", dict(professor_id=1)), ("lia@exemplo.com", dict(professor_id=2))):
        svc_conta.criar_conta(session, email, SENHA, **kw)
    session.commit()


@pytest.fixture
def client(session, mundo, tempo):
    app = criar_app("http://localhost:8081")
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[svc_prof.agora_utc] = lambda: tempo["agora"]
    return TestClient(app, raise_server_exceptions=False)


def _h(client, quem):
    r = client.post("/sessao", json={"email": f"{quem}@exemplo.com", "senha": SENHA})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture
def ana(client):
    return _h(client, "ana")


@pytest.fixture
def bia(client):
    return _h(client, "bia")


def _convite(session, professor_id=1, etiqueta="Ana", agora=AGORA) -> str:
    """Cria pelo servico (o mesmo da rota) e devolve o codigo."""
    c = svc_convite.criar(session, professor_id, etiqueta, agora)
    session.commit()
    return c.codigo


def _consulta(client, h, codigo, atleta=1):
    return client.post(f"/atletas/{atleta}/convites/consulta", json={"codigo": codigo}, headers=h)


def _aceita(client, h, codigo, atleta=1, termo=TERMO):
    return client.post(f"/atletas/{atleta}/conexoes", json={"codigo": codigo, "termo_versao": termo}, headers=h)


def _falhas(session):
    return session.scalar(select(func.count()).select_from(TentativaConvite))


# ---------- caminho feliz ----------

def test_consulta_devolve_professor_e_termo_com_escopo_sem_consumir(client, session, ana):
    codigo = _convite(session)
    r = _consulta(client, ana, codigo.lower().replace("-", " "))  # hifen, espaco e caixa nao importam
    assert r.status_code == 200
    j = r.json()
    assert j["professor"] == {"nome": "Paulo Teste"}
    assert j["termo"]["versao"] == TERMO and j["termo"]["texto"] and j["termo"]["escopo"]["ve"] and j["termo"]["escopo"]["nao_ve"]
    session.expire_all()
    assert session.scalars(select(Convite)).one().usado_em is None
    assert session.scalars(select(VinculoProfessorAtleta)).first() is None
    assert _falhas(session) == 0


def test_aceite_cria_vinculo_consentimento_evento_e_gasta_o_convite(client, session, ana):
    codigo = _convite(session)
    r = _aceita(client, ana, codigo)
    assert r.status_code == 201
    assert r.json() == {"professor_id": 1, "nome": "Paulo Teste", "consentimento_em": "2026-11-29T15:00:00Z", "termo_versao": TERMO}
    session.expire_all()
    c = session.scalars(select(Convite)).one()
    v = session.scalars(select(VinculoProfessorAtleta)).one()
    e = session.scalars(select(ConsentimentoEvento)).one()
    assert (c.atleta_id, c.etiqueta) == (1, None) and c.usado_em is not None
    assert (v.professor_id, v.atleta_id, v.termo_versao, v.convite_id, v.consentimento_revogado_em) == (1, 1, TERMO, c.id, None)
    assert cons.ativo(v, AGORA)
    assert (e.acao, e.atleta_id, e.professor_id, e.convite_id, e.termo_versao) == ("aceito", 1, 1, c.id, TERMO)
    # o codigo morreu: de novo e o mesmo 404
    assert _aceita(client, _h(client, "bia"), codigo, atleta=2).status_code == 404


def test_aceite_preenche_o_vinculo_antigo_do_operador_sem_consentimento(client, session, ana):
    session.add(VinculoProfessorAtleta(professor_id=1, atleta_id=1))
    session.commit()
    assert _aceita(client, ana, _convite(session)).status_code == 201
    session.expire_all()
    v = session.scalars(select(VinculoProfessorAtleta)).one()
    assert cons.ativo(v, AGORA) and v.convite_id is not None


def test_aceite_depois_de_revogar_ou_termo_antigo_religa(client, session, ana):
    session.add(VinculoProfessorAtleta(professor_id=1, atleta_id=1, consentimento_em=AGORA - timedelta(days=3), termo_versao="termo@antigo"))
    session.commit()
    assert _aceita(client, ana, _convite(session)).status_code == 201


def test_atleta_com_dois_professores(client, session, ana):
    assert _aceita(client, ana, _convite(session, 1)).status_code == 201
    assert _aceita(client, ana, _convite(session, 2)).status_code == 201
    assert session.scalar(select(func.count()).select_from(VinculoProfessorAtleta)) == 2


# ---------- erros: formato e uniformidade ----------

def test_404_convite_invalido_tem_os_mesmos_bytes_em_todos_os_casos(client, session, tempo, ana, bia):
    usado = _convite(session)
    assert _aceita(client, bia, usado, atleta=2).status_code == 201
    cancelado = _convite(session, etiqueta="x")
    session.get(Convite, session.scalars(select(Convite).order_by(Convite.id.desc())).first().id).cancelado_em = AGORA
    vencido = _convite(session, agora=AGORA - timedelta(hours=49))
    sem_conta = _convite(session, professor_id=2)
    from app.db.models import Conta
    session.scalars(select(Conta).where(Conta.professor_id == 2)).one().ativa = False
    session.commit()
    respostas = [_aceita(client, ana, c) for c in (usado, cancelado, vencido, sem_conta, "ZZZZ-ZZZZ")]  # 5 falhas: o limite so pega na sexta
    assert {r.status_code for r in respostas} == {404}
    assert len({r.content for r in respostas}) == 1
    assert respostas[0].json() == {"detail": [{"loc": ["body", "codigo"], "msg": "código inválido", "type": "convite_invalido"}]}
    # a consulta tem o mesmo corpo (conta nova, sem falhas)
    assert _consulta(client, bia, "ZZZZ-ZZZZ", atleta=2).content == respostas[0].content
    assert session.scalars(select(VinculoProfessorAtleta).where(VinculoProfessorAtleta.atleta_id == 1)).first() is None


def test_ja_conectado_nao_gasta_o_codigo(client, session, ana):
    assert _aceita(client, ana, _convite(session)).status_code == 201
    outro = _convite(session, etiqueta="y")
    r = _aceita(client, ana, outro)
    assert r.status_code == 409
    assert r.json()["detail"][0]["type"] == "ja_conectado" and set(r.json()["detail"][0]) == {"loc", "msg", "type"}
    session.expire_all()
    assert session.scalars(select(Convite).order_by(Convite.id.desc())).first().usado_em is None
    assert session.scalar(select(func.count()).select_from(ConsentimentoEvento)) == 1


def test_termo_desatualizado_e_409_e_nao_gasta_o_codigo(client, session, ana):
    codigo = _convite(session)
    r = _aceita(client, ana, codigo, termo="termo@0")
    assert r.status_code == 409 and r.json()["detail"][0]["type"] == "termo_desatualizado"
    session.expire_all()
    assert session.scalars(select(Convite)).one().usado_em is None
    assert session.scalars(select(VinculoProfessorAtleta)).first() is None
    assert _aceita(client, ana, codigo).status_code == 201  # com o termo certo, o mesmo codigo serve


def test_papel_errado_e_atleta_de_outro_dao_o_404_de_sempre(client, session, ana):
    codigo = _convite(session)
    prof = _h(client, "paulo")
    for h, atleta in ((prof, 1), (ana, 2)):
        for r in (_consulta(client, h, codigo, atleta), _aceita(client, h, codigo, atleta)):
            assert r.status_code == 404 and r.json() == {"detail": "atleta não encontrado"}
    session.expire_all()
    assert session.scalars(select(Convite)).one().usado_em is None and _falhas(session) == 0


def test_sem_sessao_e_401(client, session):
    assert client.post("/atletas/1/conexoes", json={"codigo": "AAAA-AAAA", "termo_versao": TERMO}).status_code == 401


def test_corpo_invalido_e_422_sem_eco(client, ana):
    r = client.post("/atletas/1/conexoes", json={"codigo": "SEGREDO-X" * 10, "termo_versao": TERMO}, headers=ana)
    assert r.status_code == 422 and "SEGREDO" not in r.text
    assert client.post("/atletas/1/conexoes", json={"codigo": "AAAA-AAAA"}, headers=ana).status_code == 422


# ---------- forca bruta ----------

def test_cinco_falhas_em_15_minutos_bloqueiam_ate_com_o_codigo_certo(client, session, tempo, ana):
    certo = _convite(session)
    for i in range(5):
        assert _aceita(client, ana, f"AAAA-AAA{i + 2}").status_code == 404
    assert _falhas(session) == 5
    for r in (_aceita(client, ana, certo), _consulta(client, ana, certo)):
        assert r.status_code == 429
        j = r.json()
        assert j["espere_s"] == 15 * 60 + 1 and r.headers["Retry-After"] == str(j["espere_s"])
        assert j["espere_texto"] == "Você pode tentar de novo em 16 min."
    assert _falhas(session) == 5  # o bloqueio nao soma falha
    tempo["agora"] = AGORA + timedelta(minutes=15, seconds=1)
    assert _aceita(client, ana, certo).status_code == 201


def test_consulta_e_aceite_somam_na_mesma_janela(client, session, ana):
    for i in range(3):
        _consulta(client, ana, f"AAAA-AAA{i + 2}")
    for i in range(2):
        _aceita(client, ana, f"BBBB-BBB{i + 2}")
    assert _aceita(client, ana, "CCCC-CCC2").status_code == 429


def test_o_limite_e_por_conta(client, session, ana, bia):
    for i in range(5):
        _aceita(client, ana, f"AAAA-AAA{i + 2}")
    assert _aceita(client, ana, "AAAA-AAA9").status_code == 429
    assert _aceita(client, bia, "AAAA-AAA9", atleta=2).status_code == 404


def test_cinco_falhas_antigas_nao_bloqueiam(client, session, tempo, ana):
    for i in range(5):
        _aceita(client, ana, f"AAAA-AAA{i + 2}")
    tempo["agora"] = AGORA + timedelta(minutes=16)
    assert _aceita(client, ana, "AAAA-AAA9").status_code == 404


def test_409_e_sucesso_nao_contam_como_falha(client, session, ana):
    _aceita(client, ana, _convite(session))
    for _ in range(6):
        assert _aceita(client, ana, _convite(session, etiqueta="z")).status_code == 409
    assert _falhas(session) == 0


# ---------- dois aceites ao mesmo tempo ----------

def test_o_update_condicional_decide_quando_a_leitura_ja_estava_velha(client, session, ana, bia, monkeypatch):
    """Simula a corrida: o segundo aceite ainda ve o convite como aberto, mas o UPDATE condicional nao muda linha."""
    codigo = _convite(session)
    assert _aceita(client, ana, codigo).status_code == 201
    monkeypatch.setattr(svc_conexao, "estado_de", lambda c, agora: "aberto")
    r = _aceita(client, bia, codigo, atleta=2)
    assert r.status_code == 404 and r.json()["detail"][0]["type"] == "convite_invalido"
    session.expire_all()
    assert session.scalars(select(Convite)).one().atleta_id == 1
    assert [v.atleta_id for v in session.scalars(select(VinculoProfessorAtleta))] == [1]
    assert session.scalar(select(func.count()).select_from(ConsentimentoEvento)) == 1


@pytest.mark.skipif(TEST_DATABASE_URL.startswith("sqlite"), reason="concorrencia de verdade so no Postgres")
def test_dois_aceites_simultaneos_so_um_ganha(engine, session, mundo):
    codigo = _convite(session)
    h = {}
    resultados: list[int] = []
    barreira = threading.Barrier(2)

    def tenta(atleta_id: int, conta_id: int):
        with Session(engine) as s:
            barreira.wait()
            try:
                svc_conexao.aceitar(s, atleta_id, conta_id, codigo, TERMO, AGORA)
                s.commit()
                resultados.append(201)
            except svc_conexao.ConviteInvalido:
                s.commit()
                resultados.append(404)
    from app.db.models import Conta
    contas = {c.atleta_id: c.id for c in session.scalars(select(Conta).where(Conta.atleta_id.is_not(None)))}
    ts = [threading.Thread(target=tenta, args=(a, contas[a])) for a in (1, 2)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert sorted(resultados) == [201, 404]
    session.expire_all()
    assert session.scalar(select(func.count()).select_from(VinculoProfessorAtleta)) == 1
    assert session.scalar(select(func.count()).select_from(ConsentimentoEvento)) == 1


# ---------- o codigo nao vaza ----------

def test_o_codigo_nao_aparece_em_log(client, session, ana, caplog):
    caplog.set_level(logging.DEBUG)
    codigo = _convite(session)
    sem_hifen = codigo.replace("-", "")
    _consulta(client, ana, codigo)
    _aceita(client, ana, "ZZZZ-ZZZ2")
    _aceita(client, ana, codigo, termo="termo@0")
    assert _aceita(client, ana, codigo).status_code == 201
    assert codigo not in caplog.text and sem_hifen not in caplog.text and "ZZZZ" not in caplog.text
    assert "Paulo Teste" not in caplog.text


def test_o_codigo_nunca_vai_no_caminho_nem_na_query():
    for caminho, ops in criar_app().openapi()["paths"].items():
        if "conexoes" in caminho or "consulta" in caminho:
            assert "codigo" not in caminho
            assert all(p["name"] != "codigo" for op in ops.values() for p in op.get("parameters", []))
