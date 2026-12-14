"""`sugestao_garmin` no GET da atividade (#793, P16 da #786; adendo 2 da ADR 0012, itens 3 e 6, e adendo 26 da ADR 0004).

Valores INVENTADOS. A sugestao so vem sem check-in e fora de multiesporte (pai, troca e parte); nunca um valor sem o seu texto;
nunca em lista nem em pendentes. Os comprimentos sao o contrato com a tela (spec de `design/telas/checkin`): o app nao corta.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

import pytest
from app.db.models import Atividade, Atleta, CheckinSugestaoGarmin, CheckinTreino
from app.db.session import get_session
from app.main import criar_app
from app.rotas.atividades import SUGESTAO_GARMIN_TEXTO
from app.servicos import checkin as svc
from fastapi.testclient import TestClient
from tests.acesso_de_teste import sem_login

AGORA = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)
LIMITES = {"texto": 24, "pse_texto": 16, "sensacao_texto": 10}


@pytest.fixture(autouse=True)
def relogio(monkeypatch):
    monkeypatch.setattr(svc, "hoje_local", lambda: AGORA.date())


@pytest.fixture
def client(session):
    app = sem_login(criar_app("http://localhost:8081"))
    app.dependency_overrides[get_session] = lambda: session
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture
def atleta(session):
    a = Atleta(nome="Ana Teste")
    session.add(a)
    session.flush()
    return a.id


def _ativ(session, atleta, fonte_id, *, subtipo=None, inicio=None, duracao_s=1800, pse=None, sensacao=None, checkin=False):
    a = Atividade(atleta_id=atleta, fonte="t", fonte_id=fonte_id, modalidade="corrida", subtipo=subtipo,
                  inicio=inicio or AGORA - timedelta(days=1), duracao_s=duracao_s, distancia_m=5000.0, fuso_min=-180)
    session.add(a)
    session.flush()
    if pse is not None or sensacao is not None:
        session.add(CheckinSugestaoGarmin(atividade_id=a.id, pse=pse, sensacao=sensacao, origem="fit", versao="esforco_garmin@1", lida_em=AGORA))
    if checkin:
        session.add(CheckinTreino(atividade_id=a.id, pse=3, sensacao=3, nada_a_relatar=True, dor=False, cansaco=False, sono_ruim=False,
                                  calor=False, trabalho_estresse=False, texto=None, versao="checkin@1", registrado_em=AGORA, atualizado_em=AGORA))
    session.commit()
    return a.id


def _get(client, atleta, ativ):
    r = client.get(f"/atletas/{atleta}/atividades/{ativ}")
    assert r.status_code == 200, r.text
    return r.json()


def test_com_sugestao_traz_valores_e_textos_prontos(client, session, atleta):
    a = _ativ(session, atleta, "x1", pse=7, sensacao=4)
    assert _get(client, atleta, a)["sugestao_garmin"] == {
        "pse": 7, "pse_texto": "muito difícil", "sensacao": 4, "sensacao_texto": "bem", "texto": "do Garmin"}


def test_sem_sugestao_vem_null(client, session, atleta):
    assert _get(client, atleta, _ativ(session, atleta, "x2"))["sugestao_garmin"] is None


def test_com_checkin_vem_null_mesmo_com_sugestao_gravada(client, session, atleta):
    a = _ativ(session, atleta, "x3", pse=7, sensacao=4, checkin=True)
    assert _get(client, atleta, a)["sugestao_garmin"] is None


def test_apagar_o_checkin_devolve_a_sugestao(client, session, atleta):
    a = _ativ(session, atleta, "x4", pse=5, sensacao=2, checkin=True)
    assert _get(client, atleta, a)["sugestao_garmin"] is None
    assert client.delete(f"/atletas/{atleta}/atividades/{a}/checkin").status_code in (200, 204)
    assert _get(client, atleta, a)["sugestao_garmin"] == {
        "pse": 5, "pse_texto": "difícil", "sensacao": 2, "sensacao_texto": "mal", "texto": "do Garmin"}


@pytest.mark.parametrize("subtipo", ["multiesporte_pai", "troca"])
def test_multiesporte_pai_e_troca_vem_null(client, session, atleta, subtipo):
    a = _ativ(session, atleta, "x5", subtipo=subtipo, pse=7, sensacao=4)  # linha gravada a mais de proposito
    assert _get(client, atleta, a)["sugestao_garmin"] is None


def test_parte_de_multiesporte_vem_null(client, session, atleta):
    inicio = AGORA - timedelta(days=1)
    _ativ(session, atleta, "pai", subtipo="multiesporte_pai", inicio=inicio, duracao_s=3600)
    parte = _ativ(session, atleta, "parte", inicio=inicio + timedelta(minutes=10), duracao_s=900, pse=6, sensacao=3)
    assert _get(client, atleta, parte)["sugestao_garmin"] is None
    fora = _ativ(session, atleta, "fora", inicio=inicio + timedelta(hours=3), pse=6, sensacao=3)  # depois do pai
    assert _get(client, atleta, fora)["sugestao_garmin"]["pse"] == 6


def test_so_pse_vem_com_o_texto_e_sem_sensacao(client, session, atleta):
    s = _get(client, atleta, _ativ(session, atleta, "x6", pse=8))["sugestao_garmin"]
    assert s == {"pse": 8, "pse_texto": "8", "sensacao": None, "sensacao_texto": None, "texto": "do Garmin"}  # 8 nao tem ancora: so o numero


def test_so_sensacao_vem_com_o_texto_e_sem_pse(client, session, atleta):
    s = _get(client, atleta, _ativ(session, atleta, "x7", sensacao=1))["sugestao_garmin"]
    assert s == {"pse": None, "pse_texto": None, "sensacao": 1, "sensacao_texto": "muito mal", "texto": "do Garmin"}


def test_nunca_valor_sem_texto_e_texto_sempre_presente(client, session, atleta):
    for i, (pse, sens) in enumerate([(p, None) for p in range(0, 11)] + [(None, n) for n in range(1, 6)] + [(0, 1), (10, 5)]):
        s = _get(client, atleta, _ativ(session, atleta, f"v{i}", pse=pse, sensacao=sens))["sugestao_garmin"]
        assert s["texto"] == SUGESTAO_GARMIN_TEXTO
        assert (s["pse"] is None) == (s["pse_texto"] is None) and (s["sensacao"] is None) == (s["sensacao_texto"] is None)
        assert s["pse"] is not None or s["sensacao"] is not None


def test_textos_sao_os_do_checkin_de_hoje(client, session, atleta):
    for i, p in enumerate(range(0, 11)):
        s = _get(client, atleta, _ativ(session, atleta, f"p{i}", pse=p))["sugestao_garmin"]
        assert s["pse_texto"] == svc.PSE_ANCORA.get(p, str(p))
    for n in range(1, 6):
        s = _get(client, atleta, _ativ(session, atleta, f"s{n}", sensacao=n))["sugestao_garmin"]
        assert s["sensacao_texto"] == svc.SENSACAO_TEXTO[n]


def test_comprimentos_sem_emoji_quebra_de_linha_nem_ponto_final(client, session, atleta):
    for i, (p, n) in enumerate([(p, n) for p in range(0, 11) for n in range(1, 6)]):
        s = _get(client, atleta, _ativ(session, atleta, f"c{i}", pse=p, sensacao=n))["sugestao_garmin"]
        for campo, maximo in LIMITES.items():
            v = s[campo]
            assert 0 < len(v) <= maximo, campo
            assert "\n" not in v and "\r" not in v and not v.endswith("."), campo
            assert re.fullmatch(r"[0-9A-Za-zÀ-ÿ ]+", v), campo  # letras, digitos e espaco: nada de emoji nem pontuacao


def test_nao_aparece_na_lista_nem_nos_pendentes(client, session, atleta):
    _ativ(session, atleta, "l1", pse=7, sensacao=4)
    lista = client.get(f"/atletas/{atleta}/atividades")
    pend = client.get(f"/atletas/{atleta}/checkins/pendentes")
    assert lista.status_code == 200 and pend.status_code == 200
    assert lista.json()["itens"] and pend.json()["pendentes"]
    assert "sugestao_garmin" not in lista.text and "sugestao_garmin" not in pend.text
    assert "do Garmin" not in lista.text and "do Garmin" not in pend.text


def test_sugestao_de_outro_atleta_nao_vaza(client, session, atleta):
    outro = Atleta(nome="Beto Teste")
    session.add(outro)
    session.flush()
    a = _ativ(session, outro.id, "o1", pse=7, sensacao=4)
    assert client.get(f"/atletas/{atleta}/atividades/{a}").status_code == 404
