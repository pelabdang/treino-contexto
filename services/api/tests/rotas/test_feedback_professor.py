"""Feedback de treino do professor e rascunho (#754; ADR 0019; ADR 0004, adendo 25). Sessao de verdade, provedor falso, tudo sintetico."""

import json
import logging
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from app.db.models import (Assessoria, Atividade, Atleta, CheckinTreino, Conta, FeedbackProfessor, FeedbackTreino, Professor, UsoIa,
                           VinculoProfessorAtleta)
from app.db.session import get_session
from app.llm.camada import ErroProvedor, LimiteDoProvedor, ProvedorFalso, Redator, TempoLimite
from app.main import criar_app
from app.rotas.chat import get_redator
from app.rotas.feedback_ia import get_redator as get_redator_do_botao
from app.servicos import conta as svc
from app.servicos import rascunho, uso_ia
from app.servicos.consentimento import TERMO_VIGENTE
from app.servicos.professor import agora_utc
from fastapi.testclient import TestClient
from sqlalchemy import event, select
from sqlalchemy.orm import Session

SENHA = "senha-de-teste-123"
TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "sqlite://")  # o mesmo do conftest
AGORA = datetime.now(timezone.utc)
NEUTRO_404 = {"detail": [{"loc": ["path", "atleta_id"], "msg": "atleta não encontrado", "type": "atleta_nao_encontrado"}]}
BOA = "Vi o seu leve de 8,20 km em 47 min."
RUIM = "MARCADOR-REPROVADO-754: descanse amanhã, foram 99 km."
CAMINHOS = json.loads((Path(__file__).parents[1] / "fixtures" / "feedback_professor" / "rascunho.json").read_text(encoding="utf-8"))["caminhos"]


class Roteiro(ProvedorFalso):
    """Responde na ordem do roteiro (texto ou excecao) e guarda o que recebeu."""

    def __init__(self, *respostas):
        super().__init__()
        self.respostas, self.pedidos, self.antes = list(respostas), [], None

    def completar(self, sistema, usuario, timeout_s):
        self.pedidos.append((sistema, usuario))
        if self.antes:
            self.antes()
        r = self.respostas.pop(0)
        if isinstance(r, BaseException):
            raise r
        return r


@pytest.fixture
def prov():
    return {"falso": Roteiro(BOA)}


@pytest.fixture
def relogio():
    return {"agora": None}


@pytest.fixture
def client(session, prov, relogio):
    a = criar_app("http://localhost:8081")
    a.dependency_overrides[get_session] = lambda: session
    a.dependency_overrides[get_redator] = lambda: Redator(prov["falso"], "falso", "falso-1")
    a.dependency_overrides[agora_utc] = lambda: relogio["agora"] or datetime.now(timezone.utc)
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
    inicio = datetime(2026, 11, 24, 12, 0, tzinfo=timezone.utc)  # terca
    ativs = {}
    for nome, quem, fid, subtipo in (("ana", ana, "1", None), ("bia", bia, "2", None), ("pai", ana, "3", "multiesporte_pai"),
                                     ("troca", ana, "4", "troca"), ("ana2", ana, "5", None)):
        a = Atividade(atleta_id=quem.id, fonte="t", fonte_id=fid, modalidade="corrida", subtipo=subtipo, inicio=inicio, fuso_min=-180,
                      duracao_s=2820.0, distancia_m=8200.0, fc_media=146.0, tipo_treino="leve")
        session.add(a)
        ativs[nome] = a
    for quem in (ana, bia):
        session.add(VinculoProfessorAtleta(professor_id=carlos.id, atleta_id=quem.id, consentimento_em=AGORA - timedelta(days=400),
                                           termo_versao=TERMO_VIGENTE))
    for email, kw in (("ana@exemplo.com", dict(atleta_id=ana.id)), ("bia@exemplo.com", dict(atleta_id=bia.id)),
                      ("carlos@exemplo.com", dict(professor_id=carlos.id)), ("dora@exemplo.com", dict(professor_id=dora.id))):
        svc.criar_conta(session, email, SENHA, **kw)
    session.commit()
    return dict(ana=ana.id, bia=bia.id, carlos=carlos.id, dora=dora.id, **{f"ativ_{k}": v.id for k, v in ativs.items()})


def _h(client, quem):
    r = client.post("/sessao", json={"email": f"{quem}@exemplo.com", "senha": SENHA})
    return {"Authorization": f"Bearer {r.json()['token']}"}


def _url(m, aluno="ana", prof="carlos"):
    return f"/professores/{m[prof]}/alunos/{m[aluno]}/feedbacks"


def _alvo(m, ativ="ana"):
    return {"escopo": "treino", "atividade_id": m[f"ativ_{ativ}"]}


def _put(client, m, texto, h, aluno="ana", ativ="ana"):
    return client.put(_url(m, aluno), json={**_alvo(m, ativ), "texto": texto}, headers=h)


def _rascunho(client, m, h, aluno="ana", ativ="ana"):
    return client.post(_url(m, aluno) + "/rascunho", json=_alvo(m, ativ), headers=h)


def _linhas(session):
    session.expire_all()
    return session.scalars(select(FeedbackProfessor)).all()


# ------------------------------------------------------------------ escrever, editar, apagar, ler
def test_tela_sem_nada_enviado(client, m):
    r = client.get(_url(m), params=_alvo(m), headers=_h(client, "carlos"))
    assert r.status_code == 200, r.text
    assert r.headers["cache-control"] == "no-store"
    assert r.json() == {
        "escopo": "treino", "atividade_id": m["ativ_ana"], "periodo_inicio": None, "aluno_nome": "Ana Modelo",
        "alvo_texto": "Corrida · ter, 24/11", "periodos": [], "aviso_nomes": "O seu texto vai à IA como exemplo; evite nomes.",
        "limite_caracteres": 700, "periodos_enviados": [], "rascunho_disponivel": True,
        "sem_exemplos_texto": "Você ainda não tem feedbacks enviados; o rascunho vem sem o seu estilo.", "resumo_periodo": None,
        "feedback_professor": [], "feedback_ia": None}


def test_enviar_editar_e_apagar(client, session, m, relogio):
    h = _h(client, "carlos")
    relogio["agora"] = datetime(2026, 11, 26, 1, 0, tzinfo=timezone.utc)  # 25/11 as 22h no fuso do aluno
    r = _put(client, m, "  Seu normal, você correu bem.\r\nAté mais.  ", h)
    assert r.status_code == 200, r.text
    assert r.headers["cache-control"] == "no-store"
    item = r.json()
    assert item["texto"] == "Seu normal, você correu bem.\nAté mais."  # como escrito, sem a reescrita neutra
    assert item["origem_texto"] == "professor" and item["autor_texto"] == "Carlos Exemplo · 25/11"
    assert item["enviado_texto"] == "Você enviou este feedback em 25/11." and item["editado_texto"] is None

    relogio["agora"] = datetime(2026, 11, 27, 15, 0, tzinfo=timezone.utc)
    assert _put(client, m, item["texto"], h).json()["editado_texto"] is None  # o mesmo texto nao muda nada
    editado = _put(client, m, "Outro texto.", h).json()
    assert editado["editado_texto"] == "editado em 27/11" and editado["enviado_em"] == item["enviado_em"]
    (linha,) = _linhas(session)
    assert linha.texto == "Outro texto." and linha.escopo == "treino"

    tela = client.get(_url(m), params=_alvo(m), headers=h).json()
    assert tela["feedback_professor"] == [editado] and tela["sem_exemplos_texto"] is None

    for _ in range(2):  # idempotente
        d = client.delete(_url(m), params=_alvo(m), headers=h)
        assert d.status_code == 204 and d.headers["cache-control"] == "no-store"
    assert _linhas(session) == []


@pytest.mark.parametrize("texto,tipo", [("   \n ", "texto_vazio"), ("x" * 701, "texto_longo")])
def test_texto_recusado_sem_eco_e_sem_gravar(client, session, m, texto, tipo):
    r = _put(client, m, texto, _h(client, "carlos"))
    assert r.status_code == 422 and r.json()["detail"][0]["type"] == tipo
    assert "xxxx" not in r.text and r.headers["cache-control"] == "no-store" and _linhas(session) == []


def test_700_caracteres_com_quebra_de_linha_cabem(client, m):
    assert _put(client, m, "a" * 349 + "\r\n" + "b" * 350, _h(client, "carlos")).status_code == 200


def test_422_de_validacao_nao_repete_o_texto(client, m):
    r = client.put(_url(m), json={"escopo": "MARCA-SINTETICA", "texto": "MARCA-SINTETICA"}, headers=_h(client, "carlos"))
    assert r.status_code == 422 and "MARCA-SINTETICA" not in r.text


@pytest.mark.parametrize("alvo", [
    {"escopo": "treino"}, {"escopo": "treino", "atividade_id": 1, "periodo_inicio": "2026-11-16"},
], ids=["incompleto", "misturado"])
def test_alvo_invalido_em_todas_as_rotas(client, m, prov, alvo):
    h = _h(client, "carlos")
    for r in (client.get(_url(m), params=alvo, headers=h), client.delete(_url(m), params=alvo, headers=h),
              client.put(_url(m), json={**alvo, "texto": "Oi."}, headers=h), client.post(_url(m) + "/rascunho", json=alvo, headers=h)):
        assert r.status_code == 422 and r.json()["detail"][0]["type"] == "alvo_invalido", r.text
    assert prov["falso"].pedidos == []


@pytest.mark.parametrize("ativ", ["pai", "troca"])
def test_treino_nao_elegivel_escreve_a_mao_sem_rascunho(client, session, m, prov, ativ):
    h = _h(client, "carlos")
    tela = client.get(_url(m), params=_alvo(m, ativ), headers=h).json()
    assert tela["rascunho_disponivel"] is False and tela["feedback_ia"] is None
    assert _put(client, m, "Escrito à mão.", h, ativ=ativ).status_code == 200
    assert _put(client, m, "Editado à mão.", h, ativ=ativ).json()["editado_texto"]
    r = _rascunho(client, m, h, ativ=ativ)
    assert r.status_code == 422 and r.json()["detail"][0]["type"] == "atividade_sem_rascunho" and prov["falso"].pedidos == []
    assert client.delete(_url(m), params=_alvo(m, ativ), headers=h).status_code == 204 and _linhas(session) == []


def test_treino_de_outro_aluno_e_404_sem_gravar_nem_chamar(client, session, m, prov):
    h = _h(client, "carlos")
    for r in (client.get(_url(m), params=_alvo(m, "bia"), headers=h), _put(client, m, "Oi.", h, ativ="bia"), _rascunho(client, m, h, ativ="bia"),
              client.delete(_url(m), params=_alvo(m, "bia"), headers=h),
              client.get(_url(m), params={"escopo": "treino", "atividade_id": 10**12}, headers=h)):
        assert r.status_code == 404 and r.json() == {"detail": "atividade não encontrada"}, r.text
    assert _linhas(session) == [] and prov["falso"].pedidos == []


def _quatro(client, m, h, prof="carlos"):
    url = _url(m, prof=prof)
    return (client.get(url, params=_alvo(m), headers=h), client.put(url, json={**_alvo(m), "texto": "Oi."}, headers=h),
            client.delete(url, params=_alvo(m), headers=h), client.post(url + "/rascunho", json=_alvo(m), headers=h))


@pytest.mark.parametrize("mudanca", ["outro_professor", "sem_consentimento", "revogado", "termo_antigo", "sem_vinculo"])
def test_aluno_invisivel_e_o_404_uniforme(client, session, m, prov, mudanca):
    prof = "carlos"
    v = session.get(VinculoProfessorAtleta, (m["carlos"], m["ana"]))
    if mudanca == "outro_professor":
        prof = "dora"
    elif mudanca == "sem_consentimento":
        v.consentimento_em = v.termo_versao = None
    elif mudanca == "revogado":
        v.consentimento_revogado_em = AGORA
    elif mudanca == "termo_antigo":
        v.termo_versao = "termo@0"
    else:
        session.delete(v)
    session.commit()
    for r in _quatro(client, m, _h(client, prof), prof):
        assert r.status_code == 404 and r.json() == NEUTRO_404, r.text
    assert _linhas(session) == [] and prov["falso"].pedidos == []


def test_atleta_e_anonimo_nao_entram(client, m):
    assert all(r.status_code == 404 for r in _quatro(client, m, _h(client, "ana")))
    assert all(r.status_code == 401 for r in _quatro(client, m, {}))


def test_desconectar_guarda_o_texto_e_reconectar_devolve_a_leitura_mas_nao_o_exemplo(client, session, m, prov):
    h = _h(client, "carlos")
    assert _put(client, m, "MARCADOR-ANA-754 texto antigo.", h).status_code == 200
    assert client.delete(f"/professores/{m['carlos']}/alunos/{m['ana']}", headers=h).status_code == 204
    assert client.get(_url(m), params=_alvo(m), headers=h).status_code == 404
    assert len(_linhas(session)) == 1  # segue guardado para o aluno

    assert _rascunho(client, m, h, aluno="bia", ativ="bia").json()["texto"] == BOA
    assert "MARCADOR-ANA-754" not in "".join(prov["falso"].pedidos[-1])

    session.add(VinculoProfessorAtleta(professor_id=m["carlos"], atleta_id=m["ana"], consentimento_em=datetime.now(timezone.utc),
                                       termo_versao=TERMO_VIGENTE))
    session.commit()
    assert client.get(_url(m), params=_alvo(m), headers=h).json()["feedback_professor"][0]["texto"] == "MARCADOR-ANA-754 texto antigo."
    prov["falso"] = Roteiro(BOA)
    assert _rascunho(client, m, h, aluno="bia", ativ="bia").status_code == 200
    assert "MARCADOR-ANA-754" not in "".join(prov["falso"].pedidos[-1])
    assert _put(client, m, "MARCADOR-ANA-754 editado depois.", h).status_code == 200  # editar nao muda o `enviado_em`
    prov["falso"] = Roteiro(BOA)
    assert _rascunho(client, m, h, aluno="bia", ativ="bia").status_code == 200
    assert "MARCADOR-ANA-754" not in "".join(prov["falso"].pedidos[-1])


def test_desconectado_pelo_atleta_nao_chega_ao_provedor(client, m, prov):
    h = _h(client, "carlos")
    assert _put(client, m, "MARCADOR-ALUNO-DESCONECTADO-123 sobre a Ana.", h).status_code == 200
    assert _put(client, m, "MARCADOR-BIA-754 sobre a Bia.", h, aluno="bia", ativ="bia").status_code == 200
    assert client.delete(f"/atletas/{m['ana']}/conexoes/{m['carlos']}", headers=_h(client, "ana")).status_code == 204
    assert _rascunho(client, m, h, aluno="bia", ativ="bia").status_code == 200
    ((_, usuario),) = prov["falso"].pedidos
    assert "MARCADOR-ALUNO-DESCONECTADO-123" not in usuario and "MARCADOR-BIA-754" in usuario
    assert json.loads(usuario)["exemplos"] == [{"escopo": "treino", "modalidade": "corrida", "tipo": "leve", "texto": "MARCADOR-BIA-754 sobre a Bia."}]


# ------------------------------------------------------------------ rascunho
RESPOSTA_DO_ROTEIRO = {"boa": BOA, "ruim": RUIM, "erro": ErroProvedor(), "tempo": TempoLimite(), "limite": LimiteDoProvedor(), "vazio": ""}


@pytest.mark.parametrize("caso", CAMINHOS, ids=[c["id"] for c in CAMINHOS])
def test_caminhos_do_rascunho(client, session, m, prov, caso, monkeypatch):
    h = _h(client, "carlos")
    prov["falso"] = Roteiro(*(RESPOSTA_DO_ROTEIRO[x] for x in caso["respostas_provedor"]))
    aluno, ativ = "ana", "ana"
    if caso["id"] == "RC08":
        monkeypatch.setattr(rascunho, "pacote_do_rascunho", lambda s, a: {"enchimento": "x" * 4000})
    if caso["id"] == "RC09":
        for _ in range(caso["usos_na_ultima_hora"]):
            assert _rascunho_com(client, m, h, prov) == 200
        prov["falso"] = Roteiro()
    if caso["id"] == "RC11":
        v = session.get(VinculoProfessorAtleta, (m["carlos"], m["ana"]))
        v.consentimento_revogado_em = AGORA
        session.commit()
    if caso["id"] == "RC12":
        ativ = "bia"
    if caso["id"] == "RC13":
        ativ = "pai"
    r = _rascunho(client, m, h, aluno, ativ)
    assert r.headers["cache-control"] == "no-store"
    assert len(prov["falso"].pedidos) == caso["chamadas"]
    if caso["estado"] == "ok":
        assert r.json()["texto"] == BOA and r.json()["mensagem"] is None and r.json()["motivo"] is None
        if caso.get("exemplos") == 0:
            assert r.json()["sem_exemplos_texto"] and json.loads(prov["falso"].pedidos[0][1])["exemplos"] == []
    elif caso["estado"] == "sem_rascunho":
        assert r.status_code == 200
        assert r.json() == {"texto": None, "motivo": caso["motivo"], "mensagem": "Não foi possível gerar o rascunho agora. Escreva o seu texto.",
                            "sem_exemplos_texto": "Você ainda não tem feedbacks enviados; o rascunho vem sem o seu estilo."}
    elif caso["estado"] == "limite_de_uso":
        assert r.status_code == 429
        corpo = r.json()
        assert 3500 < corpo["espere_s"] <= 3601 and r.headers["retry-after"] == str(corpo["espere_s"])
        assert corpo["espere_texto"].startswith("Tente de novo em ") and len(corpo["espere_texto"]) <= 40
    elif caso["estado"] == "nao_encontrado":
        assert r.status_code == 404
    else:
        assert r.status_code == 422
    assert _linhas(session) == []  # o rascunho nunca e gravado
    assert session.scalars(select(FeedbackTreino)).all() == []


def _rascunho_com(client, m, h, prov):
    prov["falso"] = Roteiro(BOA)
    return _rascunho(client, m, h).status_code


def test_um_uso_por_toque_mesmo_com_duas_chamadas_e_nenhum_sem_chamada(client, session, m, prov, monkeypatch):
    h = _h(client, "carlos")
    prov["falso"] = Roteiro(RUIM, BOA)
    assert _rascunho(client, m, h).json()["texto"] == BOA
    assert [u.tipo for u in session.scalars(select(UsoIa))] == ["rascunho"]
    monkeypatch.setattr(rascunho, "pacote_do_rascunho", lambda s, a: {"enchimento": "x" * 4000})
    _rascunho(client, m, h)
    assert len(session.scalars(select(UsoIa)).all()) == 1


def test_sem_provedor_configurado(client, session, m):
    client.app.dependency_overrides[get_redator] = lambda: Redator(None, None, None)
    r = _rascunho(client, m, _h(client, "carlos"))
    assert r.json()["motivo"] == "provedor_nao_configurado" and r.json()["texto"] is None
    assert session.scalars(select(UsoIa)).all() == []


def test_segunda_tentativa_leva_so_os_codigos(client, m, prov):
    prov["falso"] = Roteiro(RUIM, RUIM)
    r = _rascunho(client, m, _h(client, "carlos"))
    assert r.json()["motivo"] == "texto_reprovado" and "MARCADOR-REPROVADO-754" not in r.text
    primeiro, segundo = (json.loads(u) for _, u in prov["falso"].pedidos)
    assert "reprovado_antes_por" not in primeiro
    assert {"numero_fora_do_pacote", "linguagem_conselho"} <= set(segundo["reprovado_antes_por"])
    assert "MARCADOR-REPROVADO-754" not in prov["falso"].pedidos[1][1]


def test_o_texto_do_provedor_falso_passa_com_e_sem_checkin(client, session, m, prov):
    """`LLM_PROVIDER=falso` serve para ver o fluxo do app: o texto fixo tem de passar nas checagens do rascunho."""
    prov["falso"] = ProvedorFalso()
    assert _rascunho(client, m, _h(client, "carlos")).json()["texto"] == ProvedorFalso.TEXTO_BOM


def test_rascunho_com_nome_de_aluno_no_comeco_reprova(client, m, prov):
    prov["falso"] = Roteiro("Bia fez 8,20 km.", "Ana, vi o seu leve.")
    assert _rascunho(client, m, _h(client, "carlos")).json()["motivo"] == "texto_reprovado"


def test_o_pedido_nao_leva_nome_id_data_nem_observacao(client, session, m, prov):
    a = session.get(Atividade, m["ativ_ana"])
    session.add(CheckinTreino(atividade_id=a.id, pse=4, sensacao=4, nada_a_relatar=False, texto="OBSERVACAO-SINTETICA-754", versao="checkin@1",
                              registrado_em=a.inicio, atualizado_em=a.inicio))
    session.commit()
    assert _rascunho(client, m, _h(client, "carlos")).json()["texto"] == BOA
    tudo = "".join(prov["falso"].pedidos[0])
    for proibido in ("Ana Modelo", "Carlos Exemplo", "ana@exemplo.com", "OBSERVACAO-SINTETICA-754", "2026-11-24", "24/11", "atleta_id", "atividade_id"):
        assert proibido not in tudo, proibido


@pytest.mark.parametrize("durante", ["primeira", "segunda"])
def test_conexao_desfeita_durante_a_chamada_descarta(client, session, m, prov, durante):
    h = _h(client, "carlos")
    prov["falso"] = Roteiro(*([BOA] if durante == "primeira" else [RUIM, BOA]))

    def desfazer():
        v = session.get(VinculoProfessorAtleta, (m["carlos"], m["ana"]))
        if len(prov["falso"].pedidos) == (1 if durante == "primeira" else 2):
            v.consentimento_revogado_em = datetime.now(timezone.utc)
            session.commit()

    prov["falso"].antes = desfazer
    r = _rascunho(client, m, h)
    assert r.status_code == 404 and r.json() == NEUTRO_404 and BOA not in r.text


def test_o_exemplo_do_aluno_que_saiu_entre_as_tentativas_nao_volta(client, session, m, prov):
    h = _h(client, "carlos")
    assert _put(client, m, "MARCADOR-BIA-754 sobre a Bia.", h, aluno="bia", ativ="bia").status_code == 200
    prov["falso"] = Roteiro(RUIM, BOA)

    def desfazer():
        if len(prov["falso"].pedidos) == 1:
            session.get(VinculoProfessorAtleta, (m["carlos"], m["bia"])).consentimento_revogado_em = datetime.now(timezone.utc)
            session.commit()

    prov["falso"].antes = desfazer
    assert _rascunho(client, m, h).json()["texto"] == BOA
    assert "MARCADOR-BIA-754" in prov["falso"].pedidos[0][1] and "MARCADOR-BIA-754" not in prov["falso"].pedidos[1][1]


@pytest.mark.parametrize("respostas", [
    ("MARCADOR-RESPOSTA-754 vi o seu leve.",), (RUIM, RUIM), (RuntimeError("MARCADOR-EXCECAO-754"),),
], ids=["sucesso", "reprovacao", "erro"])
def test_nada_do_texto_em_log_nem_na_saida(client, m, prov, caplog, capsys, respostas):
    h = _h(client, "carlos")
    caplog.set_level(logging.DEBUG)
    assert _put(client, m, "MARCADOR-PROFESSOR-754 texto do professor.", h).status_code == 200
    prov["falso"] = Roteiro(*respostas)
    assert _rascunho(client, m, h).status_code == 200
    assert client.get(_url(m), params=_alvo(m), headers=h).status_code == 200
    assert client.delete(_url(m), params=_alvo(m), headers=h).status_code == 204
    saida = capsys.readouterr()
    tudo = caplog.text + saida.out + saida.err + " ".join(r.getMessage() for r in caplog.records)
    for marcador in ("MARCADOR-PROFESSOR-754", "MARCADOR-RESPOSTA-754", "MARCADOR-REPROVADO-754", "MARCADOR-EXCECAO-754", "Ana Modelo"):
        assert marcador not in tudo, marcador
    for r in caplog.records:
        if r.name == "app.rotas.feedback_professor":
            assert "professor=" not in r.getMessage() and "atleta=" not in r.getMessage()


def test_erro_inesperado_nao_repete_nada(client, m, caplog, monkeypatch):
    def estoura(*a, **k):
        raise RuntimeError("MARCADOR-EXCECAO-754")

    monkeypatch.setattr(rascunho, "gerar_rascunho", estoura)
    caplog.set_level(logging.DEBUG)
    r = _rascunho(client, m, _h(client, "carlos"))
    assert r.status_code == 500 and r.headers["cache-control"] == "no-store"
    assert "MARCADOR-EXCECAO-754" not in r.text + caplog.text


# ------------------------------------------------------------------ limite por hora (`uso_ia.reservar`)
def _usos(session, conta_id, quando, n):
    session.add_all([UsoIa(conta_id=conta_id, tipo="rascunho", ocorrida_em=quando) for _ in range(n)])
    session.commit()


def _conta_do_carlos(session, m):
    return session.scalar(select(Conta.id).where(Conta.professor_id == m["carlos"]))


def test_429_do_rascunho_tem_o_corpo_do_adendo_25(client, session, m, prov, relogio):
    h = _h(client, "carlos")
    relogio["agora"] = agora = datetime.now(timezone.utc).replace(microsecond=0)
    _usos(session, _conta_do_carlos(session, m), agora - timedelta(minutes=48, seconds=30), 10)
    r = _rascunho(client, m, h)
    # 60 min - 48 min 30 s = 690 s -> 11,5 min -> para cima, 12
    assert r.status_code == 429 and r.headers["retry-after"] == "690" and r.headers["cache-control"] == "no-store"
    assert r.json() == {"detail": "Você pediu 10 rascunhos na última hora.", "espere_s": 690,
                        "espere_texto": "Tente de novo em 12 minutos."}
    assert prov["falso"].pedidos == [] and len(session.scalars(select(UsoIa)).all()) == 10


def test_o_uso_e_reservado_antes_da_chamada_ao_provedor(client, session, m, prov, engine):
    vistos = []

    def contar():
        with Session(engine) as outra:  # o que outro pedido enxergaria durante a chamada
            vistos.append(len(outra.scalars(select(UsoIa)).all()))

    prov["falso"].antes = contar
    assert _rascunho(client, m, _h(client, "carlos")).status_code == 200
    assert vistos == [1]


@pytest.mark.skipif(not TEST_DATABASE_URL.startswith("postgresql"), reason="a trava da linha da conta so existe no Postgres")
def test_pedidos_simultaneos_da_mesma_conta_nao_passam_do_limite(session, m, engine):
    conta_id, agora = _conta_do_carlos(session, m), datetime.now(timezone.utc)
    _usos(session, conta_id, agora - timedelta(minutes=1), 9)  # cabe mais um
    largada = threading.Barrier(10)

    def pedir(_):
        with Session(engine) as s:
            # alarga a janela entre contar e gravar: sem a trava, todos contariam 9 e passariam
            event.listen(s, "before_flush", lambda *_: time.sleep(0.3))
            largada.wait(timeout=30)
            try:
                uso_ia.reservar(s, conta_id, "rascunho", agora)
            except uso_ia.LimiteDeUso:
                return False
            return True

    with ThreadPoolExecutor(max_workers=10) as fios:
        assert sorted(fios.map(pedir, range(10))) == [False] * 9 + [True]
    session.expire_all()
    assert len(session.scalars(select(UsoIa)).all()) == 10


# ------------------------------------------------------------------ o "da IA" na tela do professor
def test_tela_mostra_o_feedback_da_ia_so_depois_que_o_aluno_pede(client, m):
    client.app.dependency_overrides[get_redator_do_botao] = lambda: Redator(ProvedorFalso(), "falso", "falso-1")
    prof = _h(client, "carlos")
    assert client.get(_url(m), params=_alvo(m), headers=prof).json()["feedback_ia"] is None
    pedido = client.post(f"/atletas/{m['ana']}/feedback-ia", json=_alvo(m), headers=_h(client, "ana"))
    assert pedido.status_code == 200 and pedido.json()["estado"] == "pronto", pedido.text
    lido = client.get(_url(m), params=_alvo(m), headers=prof).json()["feedback_ia"]
    assert lido["estado"] == "pronto" and lido["origem_texto"] == "ia" and lido["texto"] == pedido.json()["texto"]


@pytest.mark.parametrize("conteudo", [
    "Vi o seu treino, não foi nada MARCA-SINTETICA-856".encode("cp1252"),  # texto em cp1252: bytes invalidos em UTF-8
    b'{"escopo": "treino", "texto": "MARCA-SINTETICA-856"',  # JSON malformado
    b"",  # corpo vazio
], ids=["bytes_invalidos", "json_malformado", "corpo_vazio"])
@pytest.mark.parametrize("metodo,sufixo", [("put", ""), ("post", "/rascunho")])
def test_corpo_ilegivel_responde_400_ou_422_e_nao_500(client, m, caplog, capsys, conteudo, metodo, sufixo):
    """#856: corpo ilegivel nao e erro inesperado. Sem eco do corpo, `no-store` mantido e nada do corpo em log."""
    caplog.set_level(logging.DEBUG)
    h = {**_h(client, "carlos"), "Content-Type": "application/json"}
    r = getattr(client, metodo)(_url(m) + sufixo, content=conteudo, headers=h)
    assert r.status_code in (400, 422)  # nunca 500
    assert "MARCA-SINTETICA-856" not in r.text and "MARCA-SINTETICA-856" not in caplog.text
    assert r.headers["Cache-Control"] == "no-store"
    assert "erro ao processar o pedido" not in r.text
    assert "erro inesperado" not in caplog.text
    saida = capsys.readouterr()
    assert "MARCA-SINTETICA-856" not in saida.out + saida.err
