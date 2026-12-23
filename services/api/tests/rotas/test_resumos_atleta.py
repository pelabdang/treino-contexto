"""Resumos do atleta (#824; adendo 25 da ADR 0004; ADR 0019, item 6): lista, `resumo_novo`, um período e o "visto". Sessão de verdade, tudo sintético.

Relógio injetado: hoje é quarta 20/03/2030 (a semana em curso começa na segunda 18/03; a última semana fechada, 11/03; a quinzena que termina nela,
04/03; a janela de 12 semanas começa na segunda 24/12/2029).
"""

import json
import logging
import os
import re
from datetime import date, datetime, timedelta, timezone

import pytest
from app.db.models import (Assessoria, Atividade, Atleta, FeedbackIaPeriodo, FeedbackProfessor, Professor, ResumoVisto,
                           VinculoProfessorAtleta)
from app.db.session import get_session
from app.llm.camada import Redator
from app.main import criar_app
from app.servicos import conta as svc
from app.servicos.consentimento import TERMO_VIGENTE
from app.servicos.exclusao import excluir_atleta
from app.servicos.fatos_periodo_banco import fatos_do_periodo
from app.servicos.feedback_ia import impressao_do_pacote
from app.servicos.professor import agora_utc
from fastapi.testclient import TestClient
from sqlalchemy import select

SENHA = "senha-de-teste-123"
HOJE = datetime(2030, 3, 20, 15, 0, tzinfo=timezone.utc)
S04, S11, S18 = date(2030, 3, 4), date(2030, 3, 11), date(2030, 3, 18)
FORA = date(2029, 12, 17)  # a semana anterior à janela
NEUTRO_404 = {"detail": "atleta não encontrado"}  # o uniforme das rotas do atleta (`atleta_da_sessao`)
MARCA = "MARCA-SINTETICA-824"


@pytest.fixture
def relogio():
    return {"agora": HOJE}


@pytest.fixture
def client(session, relogio):
    a = criar_app("http://localhost:8081")
    a.dependency_overrides[get_session] = lambda: session
    a.dependency_overrides[agora_utc] = lambda: relogio["agora"]
    return TestClient(a, raise_server_exceptions=False)


@pytest.fixture
def m(session):
    ass = Assessoria(nome="Assessoria Teste")
    session.add(ass)
    session.flush()
    ana, bia, cris = (Atleta(nome=n, assessoria_id=ass.id) for n in ("Ana Modelo", "Bia Modelo", "Cris Modelo"))
    carlos, dora = (Professor(nome=n, assessoria_id=ass.id) for n in ("Carlos Exemplo", "Dora Exemplo"))
    session.add_all([ana, bia, cris, carlos, dora])
    session.flush()
    for nome, quem, fid, dia in (("a1", ana, "1", datetime(2030, 3, 12, 12, tzinfo=timezone.utc)), ("a2", ana, "2", datetime(2030, 3, 5, 12, tzinfo=timezone.utc)),
                                 ("a3", ana, "3", datetime(2029, 12, 18, 12, tzinfo=timezone.utc)), ("b1", bia, "4", datetime(2030, 3, 12, 12, tzinfo=timezone.utc))):
        session.add(Atividade(atleta_id=quem.id, fonte="t", fonte_id=fid, modalidade="corrida", inicio=dia, fuso_min=-180, duracao_s=2820.0,
                              distancia_m=8200.0, tipo_treino="leve"))
    session.add(VinculoProfessorAtleta(professor_id=carlos.id, atleta_id=ana.id, consentimento_em=HOJE - timedelta(days=400), termo_versao=TERMO_VIGENTE))
    for email, kw in (("ana@exemplo.com", dict(atleta_id=ana.id)), ("bia@exemplo.com", dict(atleta_id=bia.id)), ("cris@exemplo.com", dict(atleta_id=cris.id))):
        svc.criar_conta(session, email, SENHA, **kw)
    session.commit()
    return dict(ana=ana.id, bia=bia.id, cris=cris.id, carlos=carlos.id, dora=dora.id)


def _h(client, quem="ana"):
    r = client.post("/sessao", json={"email": f"{quem}@exemplo.com", "senha": SENHA})
    return {"Authorization": f"Bearer {r.json()['token']}"}


def _prof(session, m, escopo, inicio, quem="carlos", atleta="ana", texto="Texto sintético do professor.", enviado=None, editado=None):
    enviado = enviado or HOJE - timedelta(days=1)
    session.add(FeedbackProfessor(professor_id=m[quem], atleta_id=m[atleta], escopo=escopo, periodo_inicio=inicio, texto=texto, enviado_em=enviado,
                                  editado_em=editado, atualizado_em=editado or enviado))
    session.commit()


def _ia(session, m, escopo, inicio, atleta="ana", pronto=False, exibido=True, pacote_visto=None):
    """Uma linha de `feedback_ia_periodo`: `sem_feedback` ou `pronto` (em dia, com a impressão do pacote de hoje, a menos que se dê outra)."""
    if pronto:
        p = pacote_visto or impressao_do_pacote(fatos_do_periodo(session, m[atleta], escopo, inicio))
        extra = dict(estado="pronto", texto="Foram 1 treino.", provedor="falso", modelo="m", exibido_em=HOJE if exibido else None, pacote_visto=p)
    else:
        extra = dict(estado="sem_feedback", motivo="provedor_erro", pacote_visto="0" * 64)
    session.add(FeedbackIaPeriodo(atleta_id=m[atleta], escopo=escopo, periodo_inicio=inicio, versao_fatos="fatos_periodo@1",
                                  versao_prompt="feedback_periodo_prompt@1", versao_checagens="checagens_periodo@1", tentativas=1, tentado_em=HOJE, **extra))
    session.commit()


def _lista(client, quem="ana", m_=None, atleta="ana", m=None):
    return client.get(f"/atletas/{m[atleta]}/resumos", headers=_h(client, quem))


def _chaves(itens):
    return [(i["escopo"], i["periodo_inicio"]) for i in itens]


# ------------------------------------------------------------------ acesso e cabeçalhos
def test_so_o_dono_le_e_o_404_e_uniforme(client, m):
    ok = client.get(f"/atletas/{m['ana']}/resumos", headers=_h(client, "ana"))
    assert ok.status_code == 200 and ok.headers["Cache-Control"] == "no-store"
    for url, metodo in ((f"/atletas/{m['ana']}/resumos", "get"), (f"/atletas/{m['ana']}/resumos/semana/{S11}", "get"),
                        (f"/atletas/{m['ana']}/resumos/semana/{S11}/visto", "put"), (f"/atletas/{m['ana']}/resumos/semana/{S11}", "get")):
        r = getattr(client, metodo)(url, headers=_h(client, "bia"))
        assert (r.status_code, r.json()) == (404, NEUTRO_404), url
        assert r.headers["Cache-Control"] == "no-store"
    assert client.get(f"/atletas/{m['ana']}/resumos").status_code == 401


def test_o_404_do_resumo_tem_no_store_e_o_tipo(client, m):
    r = client.get(f"/atletas/{m['ana']}/resumos/semana/{S18}", headers=_h(client))  # em curso
    assert r.status_code == 404 and r.headers["Cache-Control"] == "no-store"
    assert r.json()["detail"][0]["type"] == "resumo_nao_encontrado"


@pytest.mark.parametrize("conteudo", [f"Vi o seu treino {MARCA}".encode("cp1252") + b"\xe7\xe3", b'{"a": "' + MARCA.encode(), b""], ids=["bytes", "json", "vazio"])
def test_corpo_ilegivel_no_visto_nao_e_500(client, m, caplog, capsys, conteudo):
    """#856: o `PUT` do visto não lê corpo; um corpo ilegível não vira 500, não vai ao eco nem ao log, e o `no-store` fica."""
    caplog.set_level(logging.DEBUG)
    h = {**_h(client), "Content-Type": "application/json"}
    r = client.put(f"/atletas/{m['ana']}/resumos/semana/{S11}/visto", content=conteudo, headers=h)
    assert r.status_code in (204, 400, 422)
    assert MARCA not in r.text and MARCA not in caplog.text and r.headers["Cache-Control"] == "no-store"
    assert "erro ao processar" not in r.text and "erro inesperado" not in caplog.text
    fora = capsys.readouterr()
    assert MARCA not in fora.out + fora.err


def test_data_ou_escopo_malformados_sao_422_sem_eco_e_com_no_store(client, m):
    for caminho in (f"semana/{MARCA}", "treino/2030-03-11", "semana/2030-13-45"):
        r = client.get(f"/atletas/{m['ana']}/resumos/{caminho}", headers=_h(client))
        assert r.status_code == 422 and MARCA not in r.text and r.headers["Cache-Control"] == "no-store"


# ------------------------------------------------------------------ itens
def test_sem_nada_a_lista_e_vazia_e_a_ultima_semana_com_treino_e_o_resumo_novo(client, m):
    corpo = client.get(f"/atletas/{m['ana']}/resumos", headers=_h(client)).json()
    assert corpo["itens"] == []  # o período sem pedido e sem texto de professor não entra
    assert corpo["resumo_novo"] == {"escopo": "semana", "periodo_inicio": "2030-03-11", "periodo_texto": "Semana de 11/03 a 17/03", "do_professor": False}


def test_sem_treino_na_ultima_semana_nao_ha_resumo_novo(client, m):
    r = client.get(f"/atletas/{m['cris']}/resumos", headers=_h(client, "cris")).json()
    assert r == {"resumo_novo": None, "itens": []}


def test_itens_do_que_termina_mais_tarde_ao_mais_antigo_e_a_quinzena_primeiro_no_empate(client, session, m):
    _prof(session, m, "semana", S04)
    _prof(session, m, "quinzena", S04)  # termina em 17/03, junto com a semana de 11/03
    _ia(session, m, "semana", S11)  # pedido que falhou continua na lista
    corpo = client.get(f"/atletas/{m['ana']}/resumos", headers=_h(client)).json()
    assert _chaves(corpo["itens"]) == [("quinzena", "2030-03-04"), ("semana", "2030-03-11"), ("semana", "2030-03-04")]
    assert [i["do_professor"] for i in corpo["itens"]] == [True, False, True]
    assert corpo["itens"][0]["periodo_texto"] == "Quinzena de 04/03 a 17/03"
    assert {tuple(i) for i in corpo["itens"]} == {("escopo", "periodo_inicio", "periodo_texto", "do_professor")}  # sem o nome do professor (#867)


def test_o_pedido_que_falhou_e_o_429_continuam_na_lista_dentro_da_janela(client, session, m):
    _ia(session, m, "semana", S04)  # sem_feedback
    assert _chaves(client.get(f"/atletas/{m['ana']}/resumos", headers=_h(client)).json()["itens"]) == [("semana", "2030-03-04")]


def test_periodo_em_curso_nunca_entra(client, session, m):
    _prof(session, m, "semana", S18)
    _ia(session, m, "semana", S18)
    assert client.get(f"/atletas/{m['ana']}/resumos", headers=_h(client)).json()["itens"] == []


def test_fora_da_janela_so_fica_o_texto_do_professor_ou_o_da_ia_em_dia(client, session, m):
    antes = FORA - timedelta(weeks=1)
    # pedido que falhou, fora da janela, sem professor: sai
    _ia(session, m, "semana", antes)
    assert client.get(f"/atletas/{m['ana']}/resumos", headers=_h(client)).json()["itens"] == []
    # texto da IA pronto e em dia: fica
    _ia(session, m, "semana", FORA, pronto=True)
    assert _chaves(client.get(f"/atletas/{m['ana']}/resumos", headers=_h(client)).json()["itens"]) == [("semana", "2029-12-17")]
    # pronto mas desatualizado (o pacote mudou): sai
    session.scalars(select(FeedbackIaPeriodo).where(FeedbackIaPeriodo.periodo_inicio == FORA)).one().pacote_visto = "1" * 64
    session.commit()
    assert client.get(f"/atletas/{m['ana']}/resumos", headers=_h(client)).json()["itens"] == []
    # texto de professor, fora da janela: fica
    _prof(session, m, "semana", antes)
    assert _chaves(client.get(f"/atletas/{m['ana']}/resumos", headers=_h(client)).json()["itens"]) == [("semana", "2029-12-10")]


def test_professor_desconectado_continua_na_lista(client, session, m):
    _prof(session, m, "semana", S04, quem="dora")  # Dora não tem vínculo com a Ana
    assert _chaves(client.get(f"/atletas/{m['ana']}/resumos", headers=_h(client)).json()["itens"]) == [("semana", "2030-03-04")]


def test_o_texto_dos_outros_atletas_nao_aparece(client, session, m):
    _prof(session, m, "semana", S04, atleta="bia")
    _ia(session, m, "semana", S11, atleta="bia")
    assert client.get(f"/atletas/{m['ana']}/resumos", headers=_h(client)).json()["itens"] == []


# ------------------------------------------------------------------ resumo_novo
def test_texto_de_professor_nunca_aberto_e_resumo_novo_e_o_visto_o_apaga(client, session, m):
    _prof(session, m, "semana", S04)
    url = f"/atletas/{m['ana']}/resumos"
    assert client.get(url, headers=_h(client)).json()["resumo_novo"]["periodo_inicio"] == "2030-03-11"  # (b) termina mais tarde que (a)
    assert client.put(f"{url}/semana/{S11}/visto", headers=_h(client)).status_code == 204
    novo = client.get(url, headers=_h(client)).json()["resumo_novo"]
    assert (novo["escopo"], novo["periodo_inicio"], novo["do_professor"]) == ("semana", "2030-03-04", True)
    assert client.put(f"{url}/semana/{S04}/visto", headers=_h(client)).status_code == 204
    assert client.get(url, headers=_h(client)).json()["resumo_novo"] is None


def test_texto_editado_depois_do_visto_volta_a_ser_novo(client, session, m, relogio):
    _prof(session, m, "semana", S04)
    url = f"/atletas/{m['ana']}/resumos"
    for s in (S04, S11):
        client.put(f"{url}/semana/{s}/visto", headers=_h(client))
    assert client.get(url, headers=_h(client)).json()["resumo_novo"] is None
    f = session.scalars(select(FeedbackProfessor)).one()
    f.editado_em = HOJE + timedelta(hours=1)
    session.commit()
    assert client.get(url, headers=_h(client)).json()["resumo_novo"]["periodo_inicio"] == "2030-03-04"
    # visto depois da edição: some
    relogio["agora"] = HOJE + timedelta(hours=2)
    client.put(f"{url}/semana/{S04}/visto", headers=_h(client))
    assert client.get(url, headers=_h(client)).json()["resumo_novo"] is None


def test_no_empate_a_quinzena_vence(client, session, m):
    _prof(session, m, "quinzena", S04)  # termina em 17/03, como a semana de 11/03 (b)
    novo = client.get(f"/atletas/{m['ana']}/resumos", headers=_h(client)).json()["resumo_novo"]
    assert (novo["escopo"], novo["periodo_inicio"]) == ("quinzena", "2030-03-04")


def test_ultima_semana_aberta_uma_vez_nao_e_mais_novidade_mesmo_sem_texto(client, m):
    url = f"/atletas/{m['ana']}/resumos"
    assert client.get(url, headers=_h(client)).json()["resumo_novo"] is not None
    client.put(f"{url}/semana/{S11}/visto", headers=_h(client))
    assert client.get(url, headers=_h(client)).json()["resumo_novo"] is None


def test_texto_de_professor_de_outro_periodo_antigo_nunca_aberto_tambem_e_novo(client, session, m):
    _prof(session, m, "semana", S04)
    client.put(f"/atletas/{m['ana']}/resumos/semana/{S11}/visto", headers=_h(client))
    assert client.get(f"/atletas/{m['ana']}/resumos", headers=_h(client)).json()["resumo_novo"]["do_professor"] is True


def test_o_resumo_novo_segue_o_relogio(client, m, relogio):
    relogio["agora"] = HOJE + timedelta(days=7)  # 27/03: a última semana fechada passa a ser a de 18/03, sem treino
    assert client.get(f"/atletas/{m['ana']}/resumos", headers=_h(client)).json()["resumo_novo"] is None


# ------------------------------------------------------------------ um período
def _um(client, m, escopo, inicio, quem="ana", atleta="ana"):
    return client.get(f"/atletas/{m[atleta]}/resumos/{escopo}/{inicio}", headers=_h(client, quem))


def test_periodo_com_treino_sem_nada_pedido_tem_botao(client, m):
    r = _um(client, m, "semana", S11)
    assert r.status_code == 200 and r.headers["Cache-Control"] == "no-store"
    assert r.json() == {"escopo": "semana", "periodo_inicio": "2030-03-11", "periodo_texto": "Semana de 11/03 a 17/03", "sem_treinos_texto": None,
                        "feedback_professor": [], "feedback_ia": {"estado": "nao_pedido", "texto": None, "origem_texto": None, "rodape_texto": None,
                                                                   "mensagem": None, "motivo": None}}


def test_o_texto_do_professor_vem_com_o_autor_inclusive_de_desconectado(client, session, m):
    _prof(session, m, "semana", S11, texto="Primeiro texto sintético.", enviado=HOJE - timedelta(days=2))
    _prof(session, m, "semana", S11, quem="dora", texto="Segundo texto sintético.", enviado=HOJE - timedelta(days=1))
    itens = _um(client, m, "semana", S11).json()["feedback_professor"]
    assert [i["texto"] for i in itens] == ["Segundo texto sintético.", "Primeiro texto sintético."]  # o enviado mais recente primeiro
    assert itens[0]["autor_texto"].startswith("Dora Exemplo · ") and itens[0]["origem_texto"] == "professor"
    assert all(i["enviado_texto"] is None for i in itens)  # só na leitura do professor autor


@pytest.mark.parametrize("quando,estado", [("pronto", "pronto"), ("desatualizado", "desatualizado"), ("falhou", "nao_pedido"), ("sem_exibir", "nao_pedido")])
def test_os_estados_do_da_ia_vem_da_leitura_e_nao_chamam_o_provedor(client, session, m, monkeypatch, quando, estado):
    def nao_chama(*a, **k):
        raise AssertionError("o GET não chama o provedor")

    monkeypatch.setattr(Redator, "redigir", nao_chama)
    if quando == "falhou":
        _ia(session, m, "semana", S11)
    else:
        _ia(session, m, "semana", S11, pronto=True, exibido=quando != "sem_exibir", pacote_visto="2" * 64 if quando == "desatualizado" else None)
    ia = _um(client, m, "semana", S11).json()["feedback_ia"]
    assert ia["estado"] == estado
    if estado == "pronto":
        assert ia["origem_texto"] == "ia" and ia["texto"] == "Foram 1 treino." and ia["rodape_texto"]
    else:
        assert ia["texto"] is None and ia["origem_texto"] is None


def test_o_get_nao_grava_nada(client, session, m):
    _prof(session, m, "semana", S11)
    _ia(session, m, "semana", S11)

    def fotografia():
        return ([(r.id, r.estado, r.tentado_em) for r in session.scalars(select(FeedbackIaPeriodo))], session.scalars(select(ResumoVisto)).all(),
                [(f.id, f.atualizado_em) for f in session.scalars(select(FeedbackProfessor))])

    antes = fotografia()
    _um(client, m, "semana", S11)
    client.get(f"/atletas/{m['ana']}/resumos", headers=_h(client))
    assert fotografia() == antes


def test_periodo_sem_treino_com_texto_de_professor_diz_que_nao_ha_treino_e_sem_botao(client, session, m):
    _prof(session, m, "semana", S11, atleta="cris")
    r = _um(client, m, "semana", S11, quem="cris", atleta="cris").json()
    assert r["sem_treinos_texto"] == "Sem treinos nesta semana." and r["feedback_ia"] is None and len(r["feedback_professor"]) == 1
    _prof(session, m, "quinzena", S04, atleta="cris")
    assert _um(client, m, "quinzena", S04, quem="cris", atleta="cris").json()["sem_treinos_texto"] == "Sem treinos nesta quinzena."


def test_fora_da_janela_a_ia_so_aparece_em_dia(client, session, m):
    _prof(session, m, "semana", FORA)  # existe pelo texto do professor
    assert _um(client, m, "semana", FORA).json()["feedback_ia"] is None  # sem texto da IA em dia: sem botão
    _ia(session, m, "semana", FORA, pronto=True)
    assert _um(client, m, "semana", FORA).json()["feedback_ia"]["estado"] == "pronto"


@pytest.mark.parametrize("escopo,inicio", [("semana", S18), ("semana", date(2030, 3, 12)), ("semana", FORA), ("quinzena", S11), ("semana", date(2030, 2, 25))],
                         ids=["em_curso", "nao_e_segunda", "fora_da_janela_sem_nada", "quinzena_em_curso", "fechada_sem_treino_nem_texto"])
def test_o_que_nao_existe_e_404_resumo_nao_encontrado(client, session, m, escopo, inicio):
    r = _um(client, m, escopo, inicio)
    assert r.status_code == 404 and r.json()["detail"][0]["type"] == "resumo_nao_encontrado" and r.headers["Cache-Control"] == "no-store"
    p = client.put(f"/atletas/{m['ana']}/resumos/{escopo}/{inicio}/visto", headers=_h(client))
    assert p.status_code == 404 and session.scalars(select(ResumoVisto)).all() == []


def test_pedido_a_ia_sozinho_faz_o_periodo_existir(client, session, m):
    assert _um(client, m, "semana", date(2030, 2, 25)).status_code == 404
    _ia(session, m, "semana", date(2030, 2, 25))
    assert _um(client, m, "semana", date(2030, 2, 25)).status_code == 200


# ------------------------------------------------------------------ visto
def test_visto_grava_e_atualiza_uma_linha_so(client, session, m, relogio):
    url = f"/atletas/{m['ana']}/resumos/semana/{S11}/visto"
    r = client.put(url, headers=_h(client))
    assert r.status_code == 204 and r.content == b"" and r.headers["Cache-Control"] == "no-store"
    relogio["agora"] = HOJE + timedelta(hours=3)
    assert client.put(url, headers=_h(client)).status_code == 204
    linha = session.scalars(select(ResumoVisto)).one()
    assert (linha.atleta_id, linha.escopo, linha.periodo_inicio) == (m["ana"], "semana", S11)
    assert linha.visto_em.replace(tzinfo=timezone.utc) == HOJE + timedelta(hours=3)


def test_visto_de_semana_e_de_quinzena_sao_linhas_diferentes(client, session, m):
    _prof(session, m, "quinzena", S04)
    for escopo in ("semana", "quinzena"):
        assert client.put(f"/atletas/{m['ana']}/resumos/{escopo}/{S04}/visto", headers=_h(client)).status_code == 204
    assert sorted(r.escopo for r in session.scalars(select(ResumoVisto))) == ["quinzena", "semana"]


# ------------------------------------------------------------------ exclusão, contrato
def test_excluir_a_conta_apaga_o_que_os_resumos_leem(client, session, m):
    _prof(session, m, "semana", S04)
    _ia(session, m, "semana", S11)
    client.put(f"/atletas/{m['ana']}/resumos/semana/{S11}/visto", headers=_h(client))
    excluir_atleta(session, m["ana"])
    session.commit()
    for modelo in (FeedbackProfessor, FeedbackIaPeriodo, ResumoVisto):
        assert session.scalars(select(modelo).where(modelo.atleta_id == m["ana"])).all() == []


def test_o_contrato_nao_usa_segunda_pessoa_nem_nome_nas_frases_da_api(client, session, m):
    """`periodo_texto` e `sem_treinos_texto` são neutros (iguais para atleta e professor); o item da lista não leva nome de professor."""
    _prof(session, m, "semana", S04, atleta="cris")
    _prof(session, m, "semana", S11, atleta="cris")
    textos = []
    lista = client.get(f"/atletas/{m['cris']}/resumos", headers=_h(client, "cris")).json()
    textos += [i["periodo_texto"] for i in lista["itens"]] + [lista["resumo_novo"]["periodo_texto"]]
    textos.append(_um(client, m, "semana", S11, quem="cris", atleta="cris").json()["sem_treinos_texto"])
    segunda_pessoa = re.compile(r"\b(você|voce|seu|sua|seus|suas|tua|teu)\b", re.I)
    assert textos and not [t for t in textos if segunda_pessoa.search(t)]
    assert "Carlos" not in json.dumps(lista) and "Dora" not in json.dumps(lista)
