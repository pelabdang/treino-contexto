"""`POST /atletas/{id}/feedback-ia` de semana e quinzena (#822, P1.9; adendo 25 da ADR 0004; ADR 0019, itens 2, 8 e 9). Provedor falso, sem rede, tudo sintético.

Relógio injetado: hoje é quarta 20/03/2030 (última semana fechada: segunda 11/03; a em curso começa em 18/03; a janela começa em 24/12/2029).
Nenhuma chamada ao Groq: a rodada real é a #836.
"""

import json
import logging
import re
from datetime import date, datetime, timedelta, timezone

import pytest
from app.db.models import (Assessoria, Atividade, Atleta, Conta, FeedbackIaPeriodo, UsoIa)
from app.db.session import get_session
from app.llm.camada import ErroProvedor, ProvedorFalso, Redator
from app.main import criar_app
from app.rotas.feedback_ia import get_redator, relogio
from app.servicos import conta as svc
from app.servicos.consentimento import TERMO_TEXTO
from app.servicos.exclusao import excluir_atleta
from app.servicos.fatos_periodo_banco import fatos_do_periodo
from app.servicos.feedback_ia import impressao_do_pacote
from app.servicos.professor import agora_utc
from app.servicos.uso_ia import USOS_POR_HORA
from fastapi.testclient import TestClient
from sqlalchemy import select
from tests import noites_de_teste as nt

SENHA = "senha-de-teste-123"
HOJE = datetime(2030, 3, 20, 15, 0, tzinfo=timezone.utc)
S04, S11, S18 = date(2030, 3, 4), date(2030, 3, 11), date(2030, 3, 18)
FORA = date(2029, 12, 17)
MARCA = "MARCA-SINTETICA-822"
TEXTO = "Este é um texto de teste do provedor falso.\nEsta linha foi escrita só para os testes.\nNenhum dado real é usado aqui."


class Contador(ProvedorFalso):
    def __init__(self, *respostas):
        super().__init__()
        self.respostas, self.pedidos = list(respostas), []

    def completar(self, sistema, usuario, timeout_s):
        self.pedidos.append((sistema, usuario))
        r = self.respostas.pop(0) if self.respostas else TEXTO
        if isinstance(r, BaseException):
            raise r
        return r


@pytest.fixture
def estado():
    return {"agora": HOJE, "prov": Contador(), "redator": None}


@pytest.fixture
def client(session, estado):
    a = criar_app("http://localhost:8081")
    a.dependency_overrides[get_session] = lambda: session
    a.dependency_overrides[relogio] = lambda: estado["agora"]
    a.dependency_overrides[agora_utc] = lambda: estado["agora"]
    a.dependency_overrides[get_redator] = lambda: estado["redator"] or Redator(estado["prov"], "falso", "falso-1")
    return TestClient(a, raise_server_exceptions=False)


@pytest.fixture
def m(session):
    ass = Assessoria(nome="Assessoria Teste")
    session.add(ass)
    session.flush()
    ana, bia, cris = (Atleta(nome=n, assessoria_id=ass.id) for n in ("Ana Modelo", "Bia Modelo", "Cris Modelo"))
    session.add_all([ana, bia, cris])
    session.flush()
    for quem, fid, dia in ((ana, "1", datetime(2030, 3, 12, 12, tzinfo=timezone.utc)), (ana, "2", datetime(2030, 3, 5, 12, tzinfo=timezone.utc)),
                           (ana, "3", datetime(2029, 12, 18, 12, tzinfo=timezone.utc)), (bia, "4", datetime(2030, 3, 12, 12, tzinfo=timezone.utc))):
        session.add(Atividade(atleta_id=quem.id, fonte="t", fonte_id=fid, modalidade="corrida", inicio=dia, fuso_min=-180, duracao_s=2820.0,
                              distancia_m=8200.0, tipo_treino="leve"))
    for email, a in (("ana@exemplo.com", ana), ("bia@exemplo.com", bia), ("cris@exemplo.com", cris)):
        svc.criar_conta(session, email, SENHA, atleta_id=a.id)
    session.commit()
    return dict(ana=ana.id, bia=bia.id, cris=cris.id)


def _h(client, quem="ana"):
    return {"Authorization": f"Bearer {client.post('/sessao', json={'email': f'{quem}@exemplo.com', 'senha': SENHA}).json()['token']}"}


def _pedir(client, m, escopo="semana", inicio=S11, quem="ana", atleta="ana", **extra):
    corpo = {"escopo": escopo, "periodo_inicio": str(inicio), **extra}
    return client.post(f"/atletas/{m[atleta]}/feedback-ia", json=corpo, headers=_h(client, quem))


def _linhas(session):
    return session.scalars(select(FeedbackIaPeriodo)).all()


def _usos(session):
    return len(session.scalars(select(UsoIa)).all())


def _encher_limite(session, m, tipo="feedback_ia", quem="ana"):
    conta = session.scalars(select(Conta).where(Conta.email == f"{quem}@exemplo.com")).one()
    for k in range(USOS_POR_HORA):
        session.add(UsoIa(conta_id=conta.id, tipo=tipo, ocorrida_em=HOJE - timedelta(minutes=10 + k)))
    session.commit()


# ------------------------------------------------------------------ o toque
def test_o_toque_gera_grava_e_conta_um_uso(client, session, m, estado):
    r = _pedir(client, m)
    assert r.status_code == 200 and r.headers["Cache-Control"] == "no-store"
    j = r.json()
    assert (j["estado"], j["texto"], j["origem_texto"]) == ("pronto", TEXTO, "ia") and j["rodape_texto"] and j["mensagem"] is None
    assert len(estado["prov"].pedidos) == 1 and _usos(session) == 1
    (fb,) = _linhas(session)
    assert (fb.atleta_id, fb.escopo, fb.periodo_inicio, fb.estado, fb.tentativas) == (m["ana"], "semana", S11, "pronto", 1)
    assert fb.exibido_em is not None and fb.pacote_visto == impressao_do_pacote(fatos_do_periodo(session, m["ana"], "semana", S11))


def test_quinzena_tambem(client, session, m):
    r = _pedir(client, m, "quinzena", S04)
    assert r.status_code == 200 and r.json()["estado"] == "pronto"
    assert [f.escopo for f in _linhas(session)] == ["quinzena"]


def test_o_guardado_em_dia_volta_sem_chamar_e_sem_gastar_o_contador(client, session, m, estado):
    _pedir(client, m)
    r = _pedir(client, m)
    assert r.status_code == 200 and r.json()["texto"] == TEXTO
    assert len(estado["prov"].pedidos) == 1 and _usos(session) == 1
    _encher_limite(session, m)  # mesmo no limite, o guardado volta
    assert _pedir(client, m).status_code == 200 and len(estado["prov"].pedidos) == 1


def test_o_get_dos_resumos_ve_o_texto_depois_do_toque(client, m):
    _pedir(client, m)
    ia = client.get(f"/atletas/{m['ana']}/resumos/semana/{S11}", headers=_h(client)).json()["feedback_ia"]
    assert ia["estado"] == "pronto" and ia["texto"] == TEXTO


def test_pacote_que_mudou_gera_de_novo_e_gasta_outro_uso(client, session, m, estado):
    _pedir(client, m)
    session.add(Atividade(atleta_id=m["ana"], fonte="t", fonte_id="novo", modalidade="corrida", inicio=datetime(2030, 3, 14, 12, tzinfo=timezone.utc),
                          fuso_min=-180, duracao_s=1800.0))
    session.commit()
    assert _pedir(client, m).status_code == 200
    assert len(estado["prov"].pedidos) == 2 and _usos(session) == 2 and len(_linhas(session)) == 1


def test_a_falha_do_provedor_e_200_indisponivel_e_deixa_a_linha(client, session, m, estado):
    estado["prov"] = Contador(ErroProvedor(MARCA))
    r = _pedir(client, m)
    j = r.json()
    assert r.status_code == 200 and (j["estado"], j["motivo"], j["texto"]) == ("indisponivel", "provedor_erro", None) and "período" in j["mensagem"]
    assert MARCA not in r.text
    (fb,) = _linhas(session)
    assert (fb.estado, fb.motivo, fb.tentativas) == ("sem_feedback", "provedor_erro", 1) and _usos(session) == 1
    # o GET seguinte volta a nao_pedido
    assert client.get(f"/atletas/{m['ana']}/resumos/semana/{S11}", headers=_h(client)).json()["feedback_ia"]["estado"] == "nao_pedido"


def test_sem_provedor_nao_reserva_o_contador(client, session, m, estado):
    estado["redator"] = Redator(None, None, None)
    j = _pedir(client, m).json()
    assert (j["estado"], j["motivo"]) == ("indisponivel", "provedor_nao_configurado") and _usos(session) == 0
    assert _linhas(session)[0].tentativas == 0


# ------------------------------------------------------------------ 429
def test_o_429_grava_sem_feedback_com_tentativas_zero_e_nao_chama(client, session, m, estado):
    _encher_limite(session, m)  # o mesmo contador do treino: tipo `feedback_ia` da conta
    r = _pedir(client, m)
    assert r.status_code == 429 and r.headers["Cache-Control"] == "no-store"
    j = r.json()
    assert j["espere_s"] >= 1 and j["espere_texto"].startswith("Tente de novo em ") and r.headers["Retry-After"] == str(j["espere_s"])
    assert estado["prov"].pedidos == [] and _usos(session) == USOS_POR_HORA
    (fb,) = _linhas(session)
    assert (fb.estado, fb.motivo, fb.tentativas, fb.texto, fb.provedor) == ("sem_feedback", "limite_de_chamadas", 0, None, None)
    # o pedido que falhou continua na lista dos resumos
    itens = client.get(f"/atletas/{m['ana']}/resumos", headers=_h(client)).json()["itens"]
    assert [(i["escopo"], i["periodo_inicio"]) for i in itens] == [("semana", "2030-03-11")]


def test_o_429_nao_muda_uma_linha_que_ja_existe(client, session, m, estado):
    estado["prov"] = Contador(ErroProvedor())
    _pedir(client, m)  # sem_feedback provedor_erro, tentativas 1
    antes = [(f.motivo, f.tentativas, f.provedor) for f in _linhas(session)]
    _encher_limite(session, m)
    assert _pedir(client, m).status_code == 429
    assert [(f.motivo, f.tentativas, f.provedor) for f in _linhas(session)] == antes


def test_o_429_com_pronto_desatualizado_nao_apaga_o_texto(client, session, m):
    _pedir(client, m)
    session.add(Atividade(atleta_id=m["ana"], fonte="t", fonte_id="novo", modalidade="corrida", inicio=datetime(2030, 3, 14, 12, tzinfo=timezone.utc),
                          fuso_min=-180, duracao_s=1800.0))
    session.commit()
    _encher_limite(session, m)
    assert _pedir(client, m).status_code == 429
    (fb,) = _linhas(session)
    assert (fb.estado, fb.texto) == ("pronto", TEXTO)


def test_o_limite_e_por_conta_e_o_rascunho_nao_conta(client, session, m, estado):
    _encher_limite(session, m, tipo="rascunho")
    assert _pedir(client, m).status_code == 200
    _encher_limite(session, m, quem="bia")
    assert _pedir(client, m, quem="ana").status_code == 200  # o limite da Bia não é o da Ana


# ------------------------------------------------------------------ erros
def test_periodo_sem_treino(client, session, m, estado):
    r = _pedir(client, m, atleta="cris", quem="cris")
    assert r.status_code == 422 and r.json()["detail"][0]["type"] == "periodo_sem_treino" and r.headers["Cache-Control"] == "no-store"
    assert estado["prov"].pedidos == [] and _usos(session) == 0 and _linhas(session) == []


@pytest.mark.parametrize("escopo,inicio", [("semana", S18), ("semana", date(2030, 3, 12)), ("quinzena", S11), ("semana", FORA)],
                         ids=["em_curso", "nao_e_segunda", "quinzena_em_curso", "fora_da_janela_sem_texto"])
def test_periodo_invalido(client, session, m, estado, escopo, inicio):
    r = _pedir(client, m, escopo, inicio)
    assert r.status_code == 422 and r.json()["detail"][0]["type"] == "periodo_invalido" and r.headers["Cache-Control"] == "no-store"
    assert str(inicio) not in r.text and estado["prov"].pedidos == [] and _usos(session) == 0 and _linhas(session) == []


def test_fora_da_janela_com_texto_guardado_em_dia_so_mostra(client, session, m, estado):
    pacote = impressao_do_pacote(fatos_do_periodo(session, m["ana"], "semana", FORA))
    session.add(FeedbackIaPeriodo(atleta_id=m["ana"], escopo="semana", periodo_inicio=FORA, estado="pronto", texto="Foi 1 treino.", versao_fatos="fatos_periodo@2",
                                  versao_prompt="feedback_periodo_prompt@1", versao_checagens="checagens_periodo@1", provedor="falso", modelo="m",
                                  tentativas=1, pacote_visto=pacote, exibido_em=HOJE, tentado_em=HOJE))
    session.commit()
    r = _pedir(client, m, "semana", FORA)
    assert r.status_code == 200 and r.json()["texto"] == "Foi 1 treino." and estado["prov"].pedidos == [] and _usos(session) == 0


@pytest.mark.parametrize("corpo", [{"escopo": "semana"}, {"escopo": "semana", "periodo_inicio": "2030-03-11", "atividade_id": 1},
                                   {"escopo": "quinzena", "atividade_id": 1}, {"escopo": "treino", "atividade_id": 1, "periodo_inicio": "2030-03-11"},
                                   {"escopo": "treino"}])
def test_alvo_incompleto_ou_misturado(client, session, m, estado, corpo):
    r = client.post(f"/atletas/{m['ana']}/feedback-ia", json=corpo, headers=_h(client))
    assert r.status_code == 422 and r.json()["detail"][0]["type"] == "alvo_invalido" and r.headers["Cache-Control"] == "no-store"
    assert estado["prov"].pedidos == [] and _usos(session) == 0


def test_data_ou_escopo_ilegiveis_sao_422_sem_eco(client, m):
    for corpo in ({"escopo": "semana", "periodo_inicio": MARCA}, {"escopo": MARCA, "periodo_inicio": "2030-03-11"}):
        r = client.post(f"/atletas/{m['ana']}/feedback-ia", json=corpo, headers=_h(client))
        assert r.status_code == 422 and MARCA not in r.text and r.headers["Cache-Control"] == "no-store"


@pytest.mark.parametrize("conteudo", [f"Vi o seu treino {MARCA}".encode("cp1252") + b"\xe7\xe3", b'{"escopo": "semana", "x": "' + MARCA.encode(), b""],
                         ids=["bytes", "json", "vazio"])
def test_corpo_ilegivel_nao_e_500(client, m, caplog, capsys, conteudo):
    """#856: 400 (ou 422), sem eco do corpo, `no-store`, nada em log."""
    caplog.set_level(logging.DEBUG)
    r = client.post(f"/atletas/{m['ana']}/feedback-ia", content=conteudo, headers={**_h(client), "Content-Type": "application/json"})
    assert r.status_code in (400, 422) and MARCA not in r.text and MARCA not in caplog.text and r.headers["Cache-Control"] == "no-store"
    assert "erro ao processar" not in r.text and "erro inesperado" not in caplog.text
    fora = capsys.readouterr()
    assert MARCA not in fora.out + fora.err


def test_o_atleta_so_pede_o_proprio_e_o_404_e_uniforme(client, session, m, estado):
    r = _pedir(client, m, quem="bia", atleta="ana")
    assert r.status_code == 404 and r.json() == {"detail": "atleta não encontrado"} and r.headers["Cache-Control"] == "no-store"
    assert estado["prov"].pedidos == [] and _usos(session) == 0 and _linhas(session) == []
    assert client.post(f"/atletas/{m['ana']}/feedback-ia", json={"escopo": "semana", "periodo_inicio": str(S11)}).status_code == 401


# ------------------------------------------------------------------ a recuperacao do periodo (#895)
def _noites_da_semana(session, m, vfc=(41, 43, 43, 44, 45)):
    nt.normal(session, m["ana"], S11)
    nt.periodo(session, m["ana"], S11, sono=nt.SONO_DENTRO, vfc=list(vfc), fc=nt.FC_ACIMA)


def test_o_pedido_do_botao_leva_o_bloco_da_recuperacao_e_nada_proibido(client, session, m, estado):
    """O pedido leva `recuperacao` so com estado, `n`, total e `*_texto`; nenhum valor cru, mediana, desvio, `z`, data nem noite individual."""
    assert "poderá incluir" not in TERMO_TEXTO  # #898: a frase da recuperacao esta no presente; sem isso a recuperacao nao vai ao pedido
    _noites_da_semana(session, m)
    assert _pedir(client, m).status_code == 200
    sistema, usuario = estado["prov"].pedidos[0]
    fatos = json.loads(usuario)["fatos"]
    assert fatos == fatos_do_periodo(session, m["ana"], "semana", S11) and fatos["versao"] == "fatos_periodo@2"
    assert list(fatos)[-1] == "recuperacao"
    assert fatos["recuperacao"]["estado"] == "ok"
    assert [(x["medida"], x["estado"], x["n"], x["total"]) for x in fatos["recuperacao"]["medidas"]] == [
        ("sono", "dentro", 6, 7), ("vfc", "abaixo", 5, 7), ("fc_repouso", "acima", 6, 7)]
    assert fatos["recuperacao"]["medidas"][1] == {"medida": "vfc", "estado": "abaixo", "n": 5, "total": 7, "valor_texto": "43 ms",
                                                  "normal_texto": "48 ms", "diferenca_texto": "5 ms abaixo"}
    for x in fatos["recuperacao"]["medidas"]:
        assert set(x) <= {"medida", "estado", "n", "total", "valor_texto", "normal_texto", "diferenca_texto"}
    assert not re.search(r"sono_s|vfc_ms|fc_repouso_bpm|\"z\"|\"valor\"|observa|\d{4}-\d{2}-\d{2}", sistema + usuario, re.I)
    assert not re.search(r"mediana|desvio|noite", usuario, re.I)  # o prompt `@3` (#897) fala de "mediana de N noites"; o pacote nunca
    assert not re.search(r"(segunda|terça|quarta|quinta|sexta|sábado|domingo)", usuario, re.I)


def test_sem_nenhuma_noite_o_pedido_leva_so_o_estado_sem_dado(client, session, m, estado):
    assert _pedir(client, m).status_code == 200
    assert json.loads(estado["prov"].pedidos[0][1])["fatos"]["recuperacao"] == {"estado": "sem_dado", "medidas": []}


def test_a_noite_que_chega_depois_deixa_o_da_ia_desatualizado(client, session, m, estado):
    """A noite de quinta chega depois do fim da semana (busca do Garmin): o `n` da VFC muda, o pacote muda e o texto guardado fica `desatualizado`."""
    _noites_da_semana(session, m)
    assert _pedir(client, m).json()["estado"] == "pronto"
    resumo = lambda: client.get(f"/atletas/{m['ana']}/resumos/semana/{S11}", headers=_h(client)).json()["feedback_ia"]  # noqa: E731
    assert resumo()["estado"] == "pronto"
    antes = impressao_do_pacote(fatos_do_periodo(session, m["ana"], "semana", S11))
    nt.gravar(session, m["ana"], S11 + timedelta(days=6), vfc=44)  # a noite de domingo, chegou na segunda
    depois = fatos_do_periodo(session, m["ana"], "semana", S11)
    assert [x["n"] for x in depois["recuperacao"]["medidas"] if x["medida"] == "vfc"] == [6]
    assert impressao_do_pacote(depois) != antes
    ia = resumo()
    assert ia["estado"] == "desatualizado" and ia["texto"] is None
    assert _pedir(client, m).json()["estado"] == "pronto" and len(estado["prov"].pedidos) == 2  # gera de novo, com o pacote novo
    assert resumo()["estado"] == "pronto"


def test_noite_do_periodo_seguinte_ou_de_outro_atleta_nao_desatualiza(client, session, m, estado):
    _noites_da_semana(session, m)
    _pedir(client, m)
    nt.gravar(session, m["ana"], S18, vfc=10)  # a noite de segunda e do periodo seguinte
    nt.gravar(session, m["bia"], S11 + timedelta(days=2), vfc=10, sono_min=300)  # outro atleta
    assert client.get(f"/atletas/{m['ana']}/resumos/semana/{S11}", headers=_h(client)).json()["feedback_ia"]["estado"] == "pronto"


# ------------------------------------------------------------------ pedido, log, exclusão
def test_o_pedido_nao_leva_dado_pessoal_e_nada_vai_a_log(client, session, m, estado, caplog, capsys):
    caplog.set_level(logging.DEBUG)
    _pedir(client, m)
    sistema, usuario = estado["prov"].pedidos[0]
    assert "Ana" not in sistema + usuario and "ana@" not in sistema + usuario and "2030" not in usuario  # nem nome, nem e-mail, nem data
    registros = " ".join(x.getMessage() for x in caplog.records if x.name.startswith("app"))
    assert TEXTO not in registros and "Ana Modelo" not in registros
    fora = capsys.readouterr()
    assert TEXTO not in fora.out + fora.err


def test_excluir_a_conta_apaga_o_pedido_e_o_uso(client, session, m):
    _pedir(client, m)
    excluir_atleta(session, m["ana"])
    session.commit()
    assert _linhas(session) == []
