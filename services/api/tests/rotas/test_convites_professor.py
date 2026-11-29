"""Convites do professor (#659, ADR 0018, item 8). Professores e codigos SINTETICOS."""

from __future__ import annotations

import logging
import re
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db.models import Assessoria, Atleta, Convite, Professor
from app.db.session import get_session
from app.main import criar_app
from app.servicos import convite as svc
from app.servicos import professor as svc_prof
from tests.acesso_de_teste import sem_login

AGORA = datetime(2026, 11, 29, 15, 0, tzinfo=timezone.utc)
PROF, OUTRO = 1, 2
URL = f"/professores/{PROF}/convites"
PADRAO = re.compile(r"^[23456789ABCDEFGHJKMNPQRSTUVWXYZ]{4}-[23456789ABCDEFGHJKMNPQRSTUVWXYZ]{4}$")


@pytest.fixture
def tempo():
    return {"agora": AGORA}


@pytest.fixture
def client(session, tempo):
    session.add(Assessoria(id=1, nome="Assessoria Teste"))
    session.add_all([Professor(id=PROF, assessoria_id=1, nome="Professor Um"), Professor(id=OUTRO, assessoria_id=1, nome="Professor Dois")])
    session.add(Atleta(id=1, assessoria_id=1, nome="Atleta Um"))
    session.commit()
    app = sem_login(criar_app("http://localhost:8081"))
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[svc_prof.agora_utc] = lambda: tempo["agora"]
    return TestClient(app, raise_server_exceptions=False)


def test_criar_devolve_codigo_formatado_e_grava_so_o_hash(client, session):
    r = client.post(URL, json={"etiqueta": "Ana"})
    assert r.status_code == 201
    corpo = r.json()
    assert set(corpo) == {"convite_id", "codigo", "expira_em", "expira_texto"}
    assert PADRAO.match(corpo["codigo"])
    assert datetime.fromisoformat(corpo["expira_em"]) == AGORA + timedelta(hours=48)
    c = session.scalars(select(Convite)).one()
    assert c.codigo_hash == svc.hash_do_codigo(corpo["codigo"]) and len(c.codigo_hash) == 64
    assert corpo["codigo"].replace("-", "") not in c.codigo_hash and c.etiqueta == "Ana"
    assert c.professor_id == PROF and c.usado_em is None and c.cancelado_em is None


def test_texto_pronto_da_validade_no_horario_de_sao_paulo(client):
    r = client.post(URL)
    assert r.json()["expira_texto"] == "Vale até 01/12, 12:00"  # 29/11 15:00 UTC + 48 h = 01/12 15:00 UTC = 12:00 em Sao Paulo
    assert client.get(URL).json()[0]["expira_texto"] == "Vale até 01/12, 12:00"


def test_criar_sem_corpo_e_com_etiqueta_vazia(client, session):
    assert client.post(URL).status_code == 201
    assert client.post(URL, json={"etiqueta": "   "}).status_code == 201
    assert [c.etiqueta for c in session.scalars(select(Convite).order_by(Convite.id))] == [None, None]


def test_etiqueta_com_mais_de_40_caracteres_e_422_sem_eco(client, session):
    r = client.post(URL, json={"etiqueta": "Zé" * 21})
    assert r.status_code == 422 and "Zé" not in r.text
    assert session.scalars(select(Convite)).first() is None


def test_normalizacao_ignora_hifen_espaco_e_caixa():
    assert svc.hash_do_codigo("abcd-efgh") == svc.hash_do_codigo(" ABCD EFGH ") == svc.hash_do_codigo("ABCDEFGH")
    assert svc.hash_do_codigo("ABCD-EFG0") != svc.hash_do_codigo("ABCD-EFGO")  # nao corrige 0 em O


def test_o_alfabeto_nao_tem_simbolos_ambiguos():
    assert len(svc.ALFABETO) == 31 and not set("01OIL") & set(svc.ALFABETO)
    assert all(set(svc.gerar_codigo()) <= set(svc.ALFABETO) and len(svc.gerar_codigo()) == 8 for _ in range(200))


def test_codigos_diferentes_a_cada_convite(client):
    codigos = {client.post(URL).json()["codigo"] for _ in range(5)}
    assert len(codigos) == 5


def test_lista_nao_traz_codigo_e_so_a_etiqueta_dos_abertos(client, session, tempo):
    a = client.post(URL, json={"etiqueta": "Aberto"}).json()
    b = client.post(URL, json={"etiqueta": "Cancelado"}).json()
    c = client.post(URL, json={"etiqueta": "Usado"}).json()
    d = client.post(URL, json={"etiqueta": "Vencido"}).json()
    assert client.delete(f"{URL}/{b['convite_id']}").status_code == 204
    session.get(Convite, c["convite_id"]).usado_em = AGORA
    session.get(Convite, c["convite_id"]).atleta_id = 1
    session.get(Convite, d["convite_id"]).expira_em = AGORA - timedelta(seconds=1)
    session.commit()
    r = client.get(URL)
    assert r.status_code == 200
    por_id = {i["convite_id"]: i for i in r.json()}
    assert {k: v["estado"] for k, v in por_id.items()} == {a["convite_id"]: "aberto", b["convite_id"]: "cancelado",
                                                           c["convite_id"]: "usado", d["convite_id"]: "vencido"}
    assert por_id[a["convite_id"]]["etiqueta"] == "Aberto"
    assert all(por_id[x["convite_id"]]["etiqueta"] is None for x in (b, c, d))
    assert por_id[d["convite_id"]]["expira_texto"] == "Venceu em 29/11, 11:59"
    assert por_id[b["convite_id"]]["expira_texto"] is None and por_id[c["convite_id"]]["expira_texto"] is None
    assert "codigo" not in r.text and a["codigo"] not in r.text
    assert [i["estado"] for i in client.get(URL, params={"estado": "aberto"}).json()] == ["aberto"]
    assert client.get(URL, params={"estado": "qualquer"}).status_code == 422


def test_lista_so_dos_convites_do_proprio_professor(client, session):
    client.post(URL)
    session.add(Convite(professor_id=OUTRO, codigo_hash="a" * 64, criado_em=AGORA, expira_em=AGORA + timedelta(hours=48)))
    session.commit()
    assert len(client.get(URL).json()) == 1


def test_vence_em_48_horas_exatas(client, tempo):
    client.post(URL)
    tempo["agora"] = AGORA + timedelta(hours=48) - timedelta(seconds=1)
    assert client.get(URL).json()[0]["estado"] == "aberto"
    tempo["agora"] = AGORA + timedelta(hours=48)
    assert client.get(URL).json()[0]["estado"] == "vencido"


def test_cancelar_apaga_a_etiqueta_e_o_segundo_cancelamento_e_409(client, session):
    i = client.post(URL, json={"etiqueta": "Ana"}).json()["convite_id"]
    assert client.delete(f"{URL}/{i}").status_code == 204
    session.expire_all()
    c = session.get(Convite, i)
    assert c.cancelado_em is not None and c.etiqueta is None
    r = client.delete(f"{URL}/{i}")
    assert r.status_code == 409 and r.json()["detail"][0]["type"] == "convite_nao_aberto"


def test_cancelar_convite_de_outro_ou_inexistente_tem_o_mesmo_404(client, session):
    session.add(Convite(professor_id=OUTRO, codigo_hash="b" * 64, criado_em=AGORA, expira_em=AGORA + timedelta(hours=48)))
    session.commit()
    alheio = client.delete(f"{URL}/1")
    nada = client.delete(f"{URL}/999")
    assert alheio.status_code == nada.status_code == 404
    assert alheio.content == nada.content
    assert session.get(Convite, 1).cancelado_em is None


def test_cancelar_convite_vencido_ou_usado_e_409(client, session):
    i = client.post(URL).json()["convite_id"]
    session.get(Convite, i).expira_em = AGORA - timedelta(hours=1)
    session.commit()
    assert client.delete(f"{URL}/{i}").status_code == 409


def test_professor_do_caminho_que_nao_existe_e_404(client):
    assert client.post("/professores/99/convites").status_code == 404
    assert client.get("/professores/99/convites").status_code == 404


def test_vinte_abertos_o_proximo_e_409_e_cancelar_libera(client, session, tempo):
    # 20 abertos, espalhados por mais de uma hora para nao cair no limite por hora
    for i in range(20):
        tempo["agora"] = AGORA + timedelta(minutes=7 * i)
        assert client.post(URL).status_code == 201
    tempo["agora"] = AGORA + timedelta(minutes=7 * 20)
    r = client.post(URL)
    assert r.status_code == 409 and r.json()["detail"][0]["type"] == "limite_de_convites_abertos"
    assert session.scalar(select(__import__("sqlalchemy").func.count()).select_from(Convite)) == 20
    assert client.delete(f"{URL}/1").status_code == 204
    assert client.post(URL).status_code == 201


def test_vencidos_e_usados_nao_contam_como_abertos(client, session, tempo):
    for i in range(20):
        tempo["agora"] = AGORA + timedelta(minutes=7 * i)
        client.post(URL)
    tempo["agora"] = AGORA + timedelta(hours=48, minutes=7)  # os primeiros vencem
    assert client.post(URL).status_code == 201


def test_dez_por_hora_o_onze_e_429_com_espera(client, tempo):
    ids = []
    for i in range(10):
        tempo["agora"] = AGORA + timedelta(minutes=i)
        r = client.post(URL)
        assert r.status_code == 201
        ids.append(r.json()["convite_id"])
    for i in ids[:5]:
        client.delete(f"{URL}/{i}")  # cancelar nao zera a criacao por hora
    tempo["agora"] = AGORA + timedelta(minutes=10)
    r = client.post(URL)
    assert r.status_code == 429
    corpo = r.json()
    assert corpo["espere_s"] == 50 * 60 + 1 and r.headers["Retry-After"] == str(corpo["espere_s"])
    assert corpo["espere_texto"] == "Você pode gerar outro código em 51 min."
    tempo["agora"] = AGORA + timedelta(hours=1, seconds=1)
    assert client.post(URL).status_code == 201


def test_o_limite_por_hora_e_por_professor(client, tempo, session):
    for _ in range(10):
        client.post(URL)
    assert client.post(URL).status_code == 429
    assert client.post(f"/professores/{OUTRO}/convites").status_code == 201


def test_o_codigo_nao_aparece_em_log_nem_no_banco_em_claro(client, session, caplog):
    caplog.set_level(logging.DEBUG)
    r = client.post(URL, json={"etiqueta": "Ana"})
    codigo = r.json()["codigo"]
    sem_hifen = codigo.replace("-", "")
    client.get(URL)
    client.delete(f"{URL}/{r.json()['convite_id']}")
    saida = caplog.text
    assert codigo not in saida and sem_hifen not in saida and "Ana" not in saida
    c = session.scalars(select(Convite)).one()
    assert sem_hifen not in (c.codigo_hash, str(c.etiqueta))
    assert codigo not in client.get(URL).text


def test_nenhuma_rota_de_convite_leva_o_codigo_no_caminho_ou_na_query():
    for caminho, ops in criar_app().openapi()["paths"].items():
        if "convites" in caminho:
            assert "codigo" not in caminho
            for op in ops.values():
                assert all(p["name"] != "codigo" for p in op.get("parameters", []))
