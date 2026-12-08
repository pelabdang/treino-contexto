"""A leitura de cinco estados da linha de um check-in (issue #328, ADR 0013 item 2) e o que o GET deixou de mostrar (#755, adendo 25).

Desde a #755 o `feedback` do GET e sempre `null`: os estados sao conferidos na leitura (`feedback_leitura.feedback_lido`) e o GET so
prova que nada sai. O texto do feedback pronto e o G01 das fixtures da #323 (exemplo 1 da ADR). Tudo sintetico.
"""

import importlib.util
import sys
from dataclasses import asdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest
from app.db.models import Atividade, Atleta, CheckinTreino, FeedbackTreino
from app.db.session import get_session
from app.main import criar_app
from tests.acesso_de_teste import sem_login
from app.servicos import checkin as svc
from app.servicos import feedback_leitura as fl
from fastapi.testclient import TestClient
from sqlalchemy.orm import object_session

PASTA = Path(__file__).parents[4] / "tests" / "fixtures" / "meta9"
_spec = importlib.util.spec_from_file_location("textos_meta9_api", PASTA / "textos.py")
T = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = T
_spec.loader.exec_module(T)
TEXTO = T.BONS["G01"][1]

HOJE = date(2026, 11, 10)
AGORA = datetime(2026, 11, 10, 12, 0, tzinfo=timezone.utc)
V = "fatos_treino@3"
FRASES = {
    "sem_checkin": "Faça o check-in para ver o feedback.",
    "prazo": "O prazo do check-in deste treino acabou, então ele fica sem feedback.",
    "pendente": "O feedback deste treino ainda não foi gerado. Ele é preparado em lote; volte mais tarde.",
    "desatualizado": "Você editou o check-in. O feedback será refeito.",
    "desatualizado_versao": "O feedback será refeito.",
    "desatualizado_noite": "Os dados da noite anterior foram atualizados. O feedback será refeito.",
    "desatualizado_clima": "Os dados do clima foram atualizados. O feedback será refeito.",
    "desatualizado_noite_clima": "Os dados da noite anterior e do clima foram atualizados. O feedback será refeito.",
    "indisponivel": "Ainda não foi possível gerar o feedback deste treino. Uma nova tentativa será feita mais tarde.",
    "sem_provedor": "O feedback automático não está ligado neste app.",
}


@pytest.fixture(autouse=True)
def relogio(monkeypatch):
    monkeypatch.setattr(svc, "hoje_local", lambda: HOJE)


@pytest.fixture
def client(session):
    app = sem_login(criar_app("http://localhost:8081"))
    app.dependency_overrides[get_session] = lambda: session
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture
def atleta(session):
    a = Atleta(nome="Ana")
    session.add(a)
    session.commit()
    return a


def _atividade(session, atleta, dias_atras=1, subtipo=None, fid="1"):
    a = Atividade(atleta_id=atleta.id, fonte="t", fonte_id=fid, modalidade="corrida", subtipo=subtipo, fuso_min=0,
                  inicio=AGORA - timedelta(days=dias_atras), duracao_s=1800.0, distancia_m=5000.0)
    session.add(a)
    session.commit()
    return a


def _checkin(session, a, em=AGORA):
    c = CheckinTreino(atividade_id=a.id, pse=4, sensacao=4, nada_a_relatar=True, versao="checkin@1", registrado_em=em,
                      atualizado_em=em)
    session.add(c)
    session.commit()
    return c


def _feedback(session, c, **kw):
    campos = dict(atividade_id=c.atividade_id, checkin_id=c.id, estado="pronto", motivo=None, texto=TEXTO, versao_fatos=V, versao_prompt="feedback_prompt@1",
                  versao_checagens="checagens_feedback@1", provedor="groq", modelo="modelo-x", tentativas=1,
                  checkin_atualizado_em=c.atualizado_em, tentado_em=AGORA)
    campos.update(kw)
    session.add(FeedbackTreino(**campos))
    session.commit()


def _get(client, atleta, a):
    """O corpo do GET, com o `feedback` (que a API manda `null`) trocado pelo que a leitura diz da linha guardada."""
    r = client.get(f"/atletas/{atleta.id}/atividades/{a.id}")
    assert r.status_code == 200
    j = r.json()
    assert j["feedback"] is None and TEXTO.split("\n")[0] not in r.text
    session = object_session(a)
    session.expire_all()
    lido = fl.feedback_lido(session, a)
    j["feedback"] = None if lido is None else asdict(lido)
    return j


def test_sem_checkin_com_prazo_aberto(session, client, atleta):
    j = _get(client, atleta, _atividade(session, atleta))
    assert j["feedback"] == {"estado": "sem_checkin", "texto": None, "origem": None, "mensagem": FRASES["sem_checkin"],
                             "checkin_aberto": True, "motivo": None}


def test_sem_checkin_de_30_dias_atras_continua_aberto_e_traz_a_linha_de_apoio(session, client, atleta):
    """#727: o prazo de 7 dias acabou; o treino antigo aceita o check-in e a API manda a linha de apoio pronta."""
    j = _get(client, atleta, _atividade(session, atleta, dias_atras=30))
    assert j["feedback"]["estado"] == "sem_checkin" and j["feedback"]["checkin_aberto"] is True
    assert j["feedback"]["mensagem"] == FRASES["sem_checkin"] and j["checkin_aberto"] is True
    assert j["checkin_tardio"] is True and j["checkin_tardio_texto"].startswith("Este treino foi em ") and j["checkin_tardio_texto"].endswith("Responda pelo que você lembra.")


def test_sem_checkin_recente_nao_e_tardio(session, client, atleta):
    j = _get(client, atleta, _atividade(session, atleta, dias_atras=2))
    assert j["checkin_aberto"] is True and j["checkin_tardio"] is False and j["checkin_tardio_texto"] is None


def test_pendente_com_checkin_e_sem_linha(session, client, atleta):
    a = _atividade(session, atleta)
    _checkin(session, a)
    f = _get(client, atleta, a)["feedback"]
    assert f["estado"] == "pendente" and f["mensagem"] == FRASES["pendente"] and f["texto"] is None


def test_pronto_automatico(session, client, atleta):
    a = _atividade(session, atleta)
    _feedback(session, _checkin(session, a))
    f = _get(client, atleta, a)["feedback"]
    assert (f["estado"], f["texto"], f["origem"], f["mensagem"]) == ("pronto", TEXTO, "automatico", None)
    assert 3 <= len(f["texto"].splitlines()) <= 5


def test_pronto_do_provedor_falso_e_origem_teste(session, client, atleta):
    a = _atividade(session, atleta)
    _feedback(session, _checkin(session, a), provedor="falso", modelo="falso")
    f = _get(client, atleta, a)["feedback"]
    assert f["estado"] == "pronto" and f["origem"] == "teste"


def test_check_in_editado_deixa_desatualizado_e_nao_devolve_o_texto_antigo(session, client, atleta):
    a = _atividade(session, atleta)
    c = _checkin(session, a)
    _feedback(session, c)
    c.atualizado_em = AGORA + timedelta(minutes=5)  # ate um PUT identico muda `atualizado_em`
    session.commit()
    j = _get(client, atleta, a)
    assert j["feedback"]["estado"] == "desatualizado" and j["feedback"]["mensagem"] == FRASES["desatualizado"]
    assert j["feedback"]["texto"] is None and TEXTO not in str(j)


def test_versao_nova_dos_fatos_deixa_desatualizado(session, client, atleta):
    a = _atividade(session, atleta)
    _feedback(session, _checkin(session, a))
    f = fl.feedback_da_atividade(a, a.checkin, True, versao_fatos="fatos_treino@4")
    assert f.estado == "desatualizado" and f.texto is None
    assert f.mensagem == FRASES["desatualizado_versao"]  # #402: ninguem editou o check-in


def test_o_texto_do_fatos_2_com_checkin_continua_em_dia_no_fatos_3(session, atleta):
    """#755: o `@3` so acrescentou o caso sem check-in; o antigo aparece no toque sem nova chamada (decisao do Angelo, 29/11)."""
    a = _atividade(session, atleta)
    _feedback(session, _checkin(session, a), versao_fatos="fatos_treino@2")
    assert fl.feedback_da_atividade(a, a.checkin, True, versao_fatos="fatos_treino@3").estado == "pronto"


@pytest.mark.parametrize("motivo,frase", [
    ("texto_reprovado", "indisponivel"), ("provedor_erro", "indisponivel"), ("provedor_tempo_limite", "indisponivel"),
    ("limite_de_chamadas", "indisponivel"), ("provedor_nao_configurado", "sem_provedor"),
])
def test_indisponivel_por_qualquer_motivo(session, client, atleta, motivo, frase):
    a = _atividade(session, atleta)
    _feedback(session, _checkin(session, a), estado="sem_feedback", motivo=motivo, texto=None, provedor=None, modelo=None)
    f = _get(client, atleta, a)["feedback"]
    assert (f["estado"], f["mensagem"], f["motivo"], f["texto"]) == ("indisponivel", FRASES[frase], motivo, None)


@pytest.mark.parametrize("subtipo", ["multiesporte_pai", "troca"])
def test_nao_elegivel_tem_feedback_nulo(session, client, atleta, subtipo):
    assert _get(client, atleta, _atividade(session, atleta, subtipo=subtipo))["feedback"] is None


def test_a_api_nao_devolve_provedor_modelo_nem_versoes(session, client, atleta):
    a = _atividade(session, atleta)
    _feedback(session, _checkin(session, a), modelo="modelo-secreto-x")
    corpo = client.get(f"/atletas/{atleta.id}/atividades/{a.id}").text
    for nome in ("modelo-secreto-x", "groq", "versao_fatos", "versao_prompt", "versao_checagens", "tentativas", "checkin_atualizado_em"):
        assert nome not in corpo


def test_feedback_de_outro_atleta_da_404(session, client, atleta):
    a = _atividade(session, atleta)
    _feedback(session, _checkin(session, a))
    outro = Atleta(nome="Beto")
    session.add(outro)
    session.commit()
    assert client.get(f"/atletas/{outro.id}/atividades/{a.id}").status_code == 404


def test_nao_ha_feedback_nas_listas(session, client, atleta):
    a = _atividade(session, atleta)
    _feedback(session, _checkin(session, a))
    for url in (f"/atletas/{atleta.id}/checkins/pendentes", f"/atletas/{atleta.id}/treinos-de-transicao"):
        assert TEXTO not in client.get(url).text


# ---------- #396: a frase depende do motivo (check-in editado, noite nova, os dois) ----------

def _noite(session, atleta, quando=AGORA):
    from app.servicos import recuperacao_banco as banco

    banco.gravar_noite(session, atleta.id, date(2026, 11, 9), 25200, 48.0, 52, "fixture", quando)  # a noite do treino (dia local 09/11)
    session.commit()


def test_noite_que_chegou_diz_isso_e_nao_fala_do_check_in(session, client, atleta):
    a = _atividade(session, atleta)
    _feedback(session, _checkin(session, a))  # feedback gerado sem noite (recuperacao_importada_em nulo)
    _noite(session, atleta)  # a noite chega depois
    f = _get(client, atleta, a)["feedback"]
    assert f["estado"] == "desatualizado" and f["texto"] is None
    assert f["mensagem"] == FRASES["desatualizado_noite"] and "check-in" not in f["mensagem"]


def test_noite_alterada_diz_a_frase_da_noite(session, client, atleta):
    a = _atividade(session, atleta)
    _noite(session, atleta)
    _feedback(session, _checkin(session, a), recuperacao_importada_em=AGORA)  # gerado com a noite de AGORA
    assert _get(client, atleta, a)["feedback"]["estado"] == "pronto"
    from app.db.models import RecuperacaoDia

    n = session.query(RecuperacaoDia).one()
    n.importado_em = AGORA + timedelta(hours=3)  # o Garmin corrigiu a noite
    session.commit()
    f = _get(client, atleta, a)["feedback"]
    assert f["estado"] == "desatualizado" and f["mensagem"] == FRASES["desatualizado_noite"]


def test_check_in_editado_com_noite_igual_mantem_a_frase_do_check_in(session, client, atleta):
    a = _atividade(session, atleta)
    _noite(session, atleta)
    c = _checkin(session, a)
    _feedback(session, c, recuperacao_importada_em=AGORA)
    c.atualizado_em = AGORA + timedelta(minutes=5)
    session.commit()
    assert _get(client, atleta, a)["feedback"]["mensagem"] == FRASES["desatualizado"]


def test_check_in_editado_e_noite_nova_juntos_usam_a_frase_do_check_in(session, client, atleta):
    a = _atividade(session, atleta)
    c = _checkin(session, a)
    _feedback(session, c)
    c.atualizado_em = AGORA + timedelta(minutes=5)
    session.commit()
    _noite(session, atleta)
    f = _get(client, atleta, a)["feedback"]
    assert f["estado"] == "desatualizado" and f["mensagem"] == FRASES["desatualizado"]


def test_versao_dos_fatos_e_noite_nova_juntas_usam_a_frase_da_noite(session, atleta):
    a = _atividade(session, atleta)
    _feedback(session, _checkin(session, a))
    f = fl.feedback_da_atividade(a, a.checkin, True, versao_fatos="fatos_treino@4", recuperacao_hoje=AGORA)
    assert f.mensagem == FRASES["desatualizado_noite"]


def test_versao_dos_fatos_e_check_in_editado_juntos_usam_a_frase_do_check_in(session, atleta):
    a = _atividade(session, atleta)
    c = _checkin(session, a)
    _feedback(session, c)
    c.atualizado_em = AGORA + timedelta(minutes=5)
    session.commit()
    f = fl.feedback_da_atividade(a, a.checkin, True, versao_fatos="fatos_treino@4")
    assert f.mensagem == FRASES["desatualizado"]


# ---------- #409: o clima que chegou depois ----------

def _com_posicao(session, a):
    a.inicio_lat, a.inicio_lon = -10.0, -20.0
    session.commit()


def _linha_clima(session, a, estado="ok"):
    from app.db.models import ClimaAtividade
    from app.servicos.clima import entrada_de

    ok = estado == "ok"
    session.add(ClimaAtividade(atividade_id=a.id, entrada=entrada_de(a), estado=estado, tentativas=1,
                               temperatura_c=21.0 if ok else None, sensacao_c=20.0 if ok else None,
                               umidade_pct=60.0 if ok else None, vento_kmh=8.0 if ok else None))
    session.commit()


def _visto(a):
    from app.servicos.clima import assinatura_clima

    return assinatura_clima(a, None)  # o clima que o pacote viu: sem linha (pendente, ou indoor)


def test_clima_que_chegou_diz_isso_e_nao_fala_do_check_in(session, client, atleta):
    a = _atividade(session, atleta)
    _com_posicao(session, a)
    _feedback(session, _checkin(session, a), clima_visto=_visto(a))  # gerado com o clima pendente (sem linha)
    assert _get(client, atleta, a)["feedback"]["estado"] == "pronto"
    _linha_clima(session, a)
    f = _get(client, atleta, a)["feedback"]
    assert f["estado"] == "desatualizado" and f["texto"] is None
    assert f["mensagem"] == FRASES["desatualizado_clima"] and "check-in" not in f["mensagem"]


def test_clima_igual_indoor_ou_linha_antiga_nao_desatualiza(session, client, atleta):
    a = _atividade(session, atleta, fid="1")
    _com_posicao(session, a)
    _feedback(session, _checkin(session, a), clima_visto=_visto(a))
    assert _get(client, atleta, a)["feedback"]["estado"] == "pronto"  # nada mudou
    b = _atividade(session, atleta, subtipo="esteira", fid="2")
    _com_posicao(session, b)  # uma posicao solta nao muda: indoor e calculado na leitura
    _feedback(session, _checkin(session, b), clima_visto=_visto(b))
    _linha_clima(session, b)
    assert _get(client, atleta, b)["feedback"]["estado"] == "pronto"
    c = _atividade(session, atleta, fid="3")
    _com_posicao(session, c)
    _feedback(session, _checkin(session, c))  # clima_visto nulo: linha de antes da migracao 0015
    _linha_clima(session, c)
    assert _get(client, atleta, c)["feedback"]["estado"] == "pronto"


def test_clima_e_noite_juntos_tem_frase_propria(session, client, atleta):
    a = _atividade(session, atleta)
    _com_posicao(session, a)
    _feedback(session, _checkin(session, a), clima_visto=_visto(a))
    _linha_clima(session, a)
    _noite(session, atleta)
    assert _get(client, atleta, a)["feedback"]["mensagem"] == FRASES["desatualizado_noite_clima"]


def test_check_in_editado_e_clima_juntos_usam_a_frase_do_check_in(session, client, atleta):
    a = _atividade(session, atleta)
    _com_posicao(session, a)
    c = _checkin(session, a)
    _feedback(session, c, clima_visto=_visto(a))
    c.atualizado_em = AGORA + timedelta(minutes=5)
    _linha_clima(session, a)
    assert _get(client, atleta, a)["feedback"]["mensagem"] == FRASES["desatualizado"]
