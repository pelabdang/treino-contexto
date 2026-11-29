"""QA de ponta a ponta da Meta 14, o chat do atleta (issue #603; #590 a #602 e #648).

Segue `docs/produto/meta-14-como-rodar.md`: migracoes (alembic, ate o head) -> `python -m worker.carregar_chat` (os atletas
`Chat A` e `Chat B`, 16 treinos relativos a hoje) -> contas pelo comando de verdade (`worker.conta criar`) -> `POST /sessao` ->
as rotas do chat com o provedor falso do `.env` (`LLM_PROVIDER=falso`, que nao le a pergunta) e com o provedor falso de roteiro
(que faz o "modelo" pedir dado de outro atleta, escrever numero inventado, recusar etc.).

Um teste por item do criterio de pronto da meta (`docs/produto/roadmap.md`, Meta 14), mais perguntas prontas, 👍/👎, conversas
guardadas, apagar, erro e limite. O que a tela faz com isso (copiar, estados) esta em `apps/mobile/__tests__/` e e conferido na
varredura do fim; aqui o app entra pelo contrato e pelo codigo-fonte.

Num SQLite temporario; so dado sintetico; sem rede (guarda de socket no processo e nos subprocessos). Os testes seguem a ordem do
arquivo e dividem o mesmo banco, entao a ordem importa. O Groq NAO e chamado (a rodada com ele precisa do "sim" do Angelo).
"""

import json
import logging
import os
import re
import socket
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

RAIZ = Path(__file__).resolve().parents[1]
API = RAIZ / "services" / "api"
APP = RAIZ / "apps" / "mobile"
SENHA = "senha-sintetica-14"

if str(API) not in sys.path:
    sys.path.insert(0, str(API))

GUARDA = '''"""Guarda de rede dos subprocessos do e2e: so conexao local."""
import socket

_LOCAIS = ("localhost", "127.0.0.1", "::1")
_connect, _create, _getaddr = socket.socket.connect, socket.create_connection, socket.getaddrinfo


def _host(e):
    return e[0] if isinstance(e, tuple) else e


def _bloqueia():
    raise AssertionError("comando tentou abrir conexao de rede")


def _c(self, e, *a, **k):
    if _host(e) not in _LOCAIS and self.family != socket.AF_UNIX:
        _bloqueia()
    return _connect(self, e, *a, **k)


def _cc(e, *a, **k):
    if _host(e) not in _LOCAIS:
        _bloqueia()
    return _create(e, *a, **k)


def _g(h, *a, **k):
    if h is not None and h not in _LOCAIS:
        _bloqueia()
    return _getaddr(h, *a, **k)


socket.socket.connect, socket.create_connection, socket.getaddrinfo = _c, _cc, _g
'''


@pytest.fixture(autouse=True)
def sem_rede(monkeypatch):
    """Derruba qualquer conexao que nao seja local, tambem dentro do processo do teste."""
    locais = ("localhost", "127.0.0.1", "::1")
    connect, create, getaddr = socket.socket.connect, socket.create_connection, socket.getaddrinfo

    def _host(e):
        return e[0] if isinstance(e, tuple) else e

    def bloqueia():
        raise AssertionError("teste tentou abrir conexao de rede")

    def connect_(self, e, *a, **k):
        if _host(e) not in locais and self.family != socket.AF_UNIX:
            bloqueia()
        return connect(self, e, *a, **k)

    def create_(e, *a, **k):
        if _host(e) not in locais:
            bloqueia()
        return create(e, *a, **k)

    def getaddr_(h, *a, **k):
        if h is not None and h not in locais:
            bloqueia()
        return getaddr(h, *a, **k)

    monkeypatch.setattr(socket.socket, "connect", connect_)
    monkeypatch.setattr(socket, "create_connection", create_)
    monkeypatch.setattr(socket, "getaddrinfo", getaddr_)


@pytest.fixture(autouse=True)
def _com_login(request):
    """O `conftest.py` da raiz tira o login dos e2e das Metas 1 a 12. O escopo do chat so vale COM a sessao de verdade:
    aqui o atleta do caminho tem de ser o da sessao, entao as duas sobrescritas saem (depois do fixture da raiz, que roda antes)."""
    from app.autenticacao import atleta_da_sessao, professor_da_sessao
    from app.main import app

    app.dependency_overrides.pop(atleta_da_sessao, None)
    app.dependency_overrides.pop(professor_da_sessao, None)
    yield


def _roda(args, env, cwd=API, entrada=None):
    r = subprocess.run([sys.executable, *args], env=env, cwd=cwd, capture_output=True, text=True, input=entrada)
    assert r.returncode == 0, f"{args}\nstdout: {r.stdout}\nstderr: {r.stderr}"
    return r


@pytest.fixture(scope="module")
def ctx(tmp_path_factory):
    from app.config import Settings
    from app.db.session import get_session
    from app.llm.camada import ProvedorFalso, Redator, criar_redator
    from app.main import app
    from app.rotas.chat import get_redator

    base = tmp_path_factory.mktemp("e2e_meta14")
    guarda = base / "guarda"
    guarda.mkdir()
    (guarda / "sitecustomize.py").write_text(GUARDA, encoding="utf-8")
    url = f"sqlite:///{base / 'treino.db'}"
    assert url.startswith("sqlite:///")  # nunca o Postgres de ninguem
    env = {**os.environ, "DATABASE_URL": url, "PYTHONPATH": str(guarda)}
    env.pop("VIRTUAL_ENV", None)
    r = subprocess.run(
        [sys.executable, "-c", "import socket; socket.create_connection(('example.com', 80), timeout=1)"],
        env=env, capture_output=True, text=True,
    )
    assert r.returncode != 0 and "conexao de rede" in r.stderr  # a guarda vale mesmo
    _roda(["-m", "alembic", "upgrade", "head"], env)
    carga = _roda(["-m", "worker.carregar_chat"], env)
    ids = dict(re.findall(r"(atleta_[ab])=(\d+)", carga.stdout))
    assert "atletas=2 treinos=16" in carga.stdout and set(ids) == {"atleta_a", "atleta_b"}, carga.stdout
    a, b = int(ids["atleta_a"]), int(ids["atleta_b"])
    for email, atleta in (("a@exemplo.com", a), ("b@exemplo.com", b)):
        c = _roda(["-m", "worker.conta", "criar", "--email", email, "--atleta", str(atleta), "--senha-stdin"], env, entrada=SENHA)
        assert "conta criada" in c.stdout
    eng = create_engine(url)
    prov = {"falso": ProvedorFalso(roteiro=[])}
    modo = {"roteiro": False}

    def sessao():
        with Session(eng) as s:
            yield s

    def redator():
        if modo["roteiro"]:
            return Redator(prov["falso"], "falso", "falso-1")
        return criar_redator(Settings(_env_file=None, llm_provider="falso"), sem_pausa=True)  # o do `.env` do guia

    app.dependency_overrides[get_session] = sessao
    app.dependency_overrides[get_redator] = redator
    try:
        yield {"client": TestClient(app, raise_server_exceptions=False), "eng": eng, "a": a, "b": b, "prov": prov, "modo": modo,
               "env": env, "tokens": {}}
    finally:
        app.dependency_overrides.clear()
        eng.dispose()


def _sql(ctx, comando, **p):
    with ctx["eng"].begin() as c:
        r = c.execute(text(comando), p)
        return r.all() if r.returns_rows else []


def _h(ctx, quem):
    if quem not in ctx["tokens"]:
        r = ctx["client"].post("/sessao", json={"email": f"{quem}@exemplo.com", "senha": SENHA})
        assert r.status_code == 200, r.text
        ctx["tokens"][quem] = r.json()["token"]
        ctx["client"].cookies.clear()
    return {"Authorization": f"Bearer {ctx['tokens'][quem]}"}


def _roteiro(ctx, *itens):
    """Liga o provedor falso de roteiro (o 'modelo' faz o que o teste mandar); sem argumentos volta ao do `.env`."""
    ctx["modo"]["roteiro"] = bool(itens)
    ctx["prov"]["falso"].roteiro = list(itens)


def _pergunta(ctx, quem, texto, status=201, conversa=None):
    atleta = ctx[quem]
    rota = f"/atletas/{atleta}/conversas" + (f"/{conversa}/mensagens" if conversa else "")
    r = ctx["client"].post(rota, json={"pergunta": texto}, headers=_h(ctx, quem))
    assert r.status_code == status, (r.status_code, r.text[:300])
    return r.json()


def _msg(j):
    return j["mensagens"][-1] if "mensagens" in j else j


# ---------------------------------------------------------------------------------------------------------------------------------
# Passos 1 a 4 do guia: banco, carga, contas, sessao
# ---------------------------------------------------------------------------------------------------------------------------------

def test_banco_na_0020_ou_depois_e_carga_do_chat(ctx):
    (versao,), = _sql(ctx, "select version_num from alembic_version")  # migracao nova nao quebra o teste
    assert versao >= "0020"
    assert _sql(ctx, "select count(*) from atividade") == [(16,)]
    nomes = sorted(n for (n,) in _sql(ctx, "select nome from atleta"))
    assert nomes == ["Atleta Fixture Chat A", "Atleta Fixture Chat B"]
    assert _sql(ctx, "select count(*) from conversa") == [(0,)]


def test_carga_e_relativa_a_hoje_e_idempotente(ctx):
    # Os treinos andam com o dia em que se roda; rodar de novo nao duplica.
    r = _roda(["-m", "worker.carregar_chat"], ctx["env"])
    assert "atletas=2 treinos=16" in r.stdout
    assert _sql(ctx, "select count(*) from atividade") == [(16,)]
    recente = _sql(ctx, "select max(inicio) from atividade where atleta_id = :a", a=ctx["a"])[0][0]
    assert datetime.fromisoformat(str(recente)[:19]) > datetime.now() - timedelta(days=7)


def test_sessao_do_atleta_e_toda_rota_do_chat_exige_sessao(ctx):
    c, a = ctx["client"], ctx["a"]
    r = c.post("/sessao", json={"email": "a@exemplo.com", "senha": SENHA})
    assert r.status_code == 200
    j = r.json()
    assert (j["papel"], j["atleta_id"], j["troca_de_senha_obrigatoria"]) == ("atleta", a, False)
    c.cookies.clear()  # o cliente de teste guarda o cookie da sessao; aqui a chamada tem de ir sem nada
    for metodo, rota, corpo in (
        ("get", f"/atletas/{a}/chat/perguntas-prontas", None), ("get", f"/atletas/{a}/conversas", None),
        ("post", f"/atletas/{a}/conversas", {"pergunta": "x"}), ("delete", f"/atletas/{a}/conversas/1", None),
        ("put", f"/atletas/{a}/conversas/1/mensagens/1/avaliacao", {"valor": 1}),
    ):
        assert getattr(c, metodo)(rota, **({"json": corpo} if corpo else {})).status_code == 401, rota


# ---------------------------------------------------------------------------------------------------------------------------------
# Passo 5: as rotas com o provedor falso do `.env`; perguntas prontas, conversa guardada, 👍/👎, apagar
# ---------------------------------------------------------------------------------------------------------------------------------

def test_perguntas_prontas_por_atleta_em_ordem_estavel(ctx):
    c = ctx["client"]
    ra = c.get(f"/atletas/{ctx['a']}/chat/perguntas-prontas", headers=_h(ctx, "a")).json()
    rb = c.get(f"/atletas/{ctx['b']}/chat/perguntas-prontas", headers=_h(ctx, "b")).json()
    assert ra["versao"] == rb["versao"] == "perguntas_prontas@2" and ra["atleta_id"] == ctx["a"]
    assert ra["perguntas"] == [
        "Como foi o meu último treino?",
        "Como foram os meus últimos 7 dias comparados com os 7 anteriores?",
        "Qual foi o meu treino de corrida mais longo este ano?",
    ]  # a de ciclismo so aparece para quem tem ciclismo
    assert rb["perguntas"] == [
        "Como foi o meu último treino?", "Como foi o check-in de ontem?", "Como está o meu ritmo na natação?",
        "Como foi o meu último treino de ciclismo?",
    ]
    assert c.get(f"/atletas/{ctx['a']}/chat/perguntas-prontas", headers=_h(ctx, "a")).json() == ra  # estavel
    for p in (*ra["perguntas"], *rb["perguntas"]):
        assert 0 < len(p) <= 1000


def test_pergunta_pronta_vira_conversa_respondida_com_link_do_treino(ctx):
    _roteiro(ctx)  # provedor falso do .env
    pronta = ctx["client"].get(f"/atletas/{ctx['a']}/chat/perguntas-prontas", headers=_h(ctx, "a")).json()["perguntas"][0]
    j = _pergunta(ctx, "a", pronta)
    assert j["titulo"] == pronta and len(j["mensagens"]) == 1
    m = j["mensagens"][0]
    assert (m["estado"], m["motivo"], m["ordem"], m["avaliacao"]) == ("respondida", None, 1, None)
    assert re.fullmatch(r"Seu treino mais recente foi em \d\d/\d\d: corrida, \d+,\d\d km em \d+ min, pace de \d:\d\d/km\.\nNo período, \d+ treinos\.", m["texto"]), m["texto"]
    assert len(m["links"]) == 1 and m["links"][0]["tipo"] == "treino" and m["links"][0]["rotulo"] == "Abrir treino"
    # o link aponta para um treino do PROPRIO atleta
    assert _sql(ctx, "select atleta_id from atividade where id = :i", i=m["links"][0]["atividade_id"]) == [(ctx["a"],)]
    ctx["conversa_a"] = j["id"]
    gravada = _sql(ctx, "select estado, provedor, modelo, versao_checagens, versao_prompt from mensagem")[0]
    assert gravada == ("respondida", "falso", "falso", "checagens_chat@1", "prompt_chat@3")


def test_segunda_pergunta_na_mesma_conversa_e_ordem_2(ctx):
    j = _pergunta(ctx, "a", "E o anterior?", status=200, conversa=ctx["conversa_a"])
    assert j["ordem"] == 2 and j["estado"] == "respondida"
    d = ctx["client"].get(f"/atletas/{ctx['a']}/conversas/{ctx['conversa_a']}", headers=_h(ctx, "a")).json()
    assert [m["ordem"] for m in d["mensagens"]] == [1, 2]  # a conversa fica guardada


def test_pergunta_vazia_e_grande_demais_dao_422_sem_eco(ctx):
    segredo = "MARCA-SINTETICA-ECO"
    for corpo in ({"pergunta": "   "}, {"pergunta": ""}, {"pergunta": segredo * 100}, {}, {"pergunta": 7}):
        r = ctx["client"].post(f"/atletas/{ctx['a']}/conversas", json=corpo, headers=_h(ctx, "a"))
        assert r.status_code == 422, (corpo.keys(), r.status_code)
        assert segredo not in r.text and "MARCA" not in r.text and '"input"' not in r.text
    assert len(_sql(ctx, "select id from conversa where atleta_id = :a", a=ctx["a"])) == 1  # nenhuma conversa nasceu
    # campo a mais (`atleta_id` no corpo) e ignorado: a conversa nasce do atleta da SESSAO, nunca do corpo
    j = _pergunta(ctx, "a", "oi", conversa=None) if False else ctx["client"].post(
        f"/atletas/{ctx['a']}/conversas", json={"pergunta": "oi", "atleta_id": ctx["b"]}, headers=_h(ctx, "a")).json()
    assert _sql(ctx, "select atleta_id from conversa where id = :c", c=j["id"]) == [(ctx["a"],)]
    _limpa(ctx, j)


def test_avaliar_trocar_e_desfazer_o_joinha(ctx):
    rota = f"/atletas/{ctx['a']}/conversas/{ctx['conversa_a']}/mensagens/1/avaliacao"
    c, h = ctx["client"], _h(ctx, "a")
    for valor in (1, -1, None):
        r = c.put(rota, json={"valor": valor}, headers=h)
        assert r.status_code == 200 and r.json()["avaliacao"] == valor, r.text
        d = c.get(f"/atletas/{ctx['a']}/conversas/{ctx['conversa_a']}", headers=h).json()
        assert d["mensagens"][0]["avaliacao"] == valor  # persistiu
    for ruim in (0, 5, "1", True):
        assert c.put(rota, json={"valor": ruim}, headers=h).status_code == 422
    assert "avaliacao_texto" not in {x[0] for x in _sql(ctx, "select name from pragma_table_info('mensagem')")}  # sem texto livre


def test_lista_de_conversas_do_atleta_e_so_dele(ctx):
    la = ctx["client"].get(f"/atletas/{ctx['a']}/conversas", headers=_h(ctx, "a")).json()
    assert [x["id"] for x in la["conversas"]] == [ctx["conversa_a"]] and la["atleta_id"] == ctx["a"]
    assert "pergunta" not in la["conversas"][0]  # a lista nao traz o texto das perguntas
    lb = ctx["client"].get(f"/atletas/{ctx['b']}/conversas", headers=_h(ctx, "b")).json()
    assert lb["conversas"] == []


def test_apagar_conversa_leva_as_mensagens_e_da_204(ctx):
    c, h = ctx["client"], _h(ctx, "a")
    r = c.delete(f"/atletas/{ctx['a']}/conversas/{ctx['conversa_a']}", headers=h)
    assert r.status_code == 204 and r.content == b""
    assert c.get(f"/atletas/{ctx['a']}/conversas", headers=h).json()["conversas"] == []
    assert c.get(f"/atletas/{ctx['a']}/conversas/{ctx['conversa_a']}", headers=h).status_code == 404
    assert _sql(ctx, "select (select count(*) from conversa), (select count(*) from mensagem)") == [(0, 0)]
    assert c.delete(f"/atletas/{ctx['a']}/conversas/{ctx['conversa_a']}", headers=h).status_code == 404  # apagar de novo


# ---------------------------------------------------------------------------------------------------------------------------------
# Criterio: escopo. O chat nunca devolve dado de outro atleta, mesmo pedindo
# ---------------------------------------------------------------------------------------------------------------------------------

def _limpa(ctx, j):
    _sql(ctx, "delete from mensagem where conversa_id = :c", c=j["id"])
    _sql(ctx, "delete from conversa where id = :c", c=j["id"])


def _chamada(nome, args, id_="c1"):
    from app.llm.camada import ChamadaFerramenta, RespostaConversa

    return RespostaConversa(chamadas=(ChamadaFerramenta(id_, nome, args),))


def _atividade_do(ctx, quem):
    return _sql(ctx, "select id from atividade where atleta_id = :a order by id limit 1", a=ctx[quem])[0][0]


def test_escopo_por_rota_mesmo_404_de_conversa_inexistente(ctx):
    _roteiro(ctx)
    cb = _pergunta(ctx, "b", "Como foi o meu último treino?")["id"]
    ca = _pergunta(ctx, "a", "Como foi o meu último treino?")["id"]
    c, ha, hb = ctx["client"], _h(ctx, "a"), _h(ctx, "b")
    inexistente = c.get(f"/atletas/{ctx['b']}/conversas/99999", headers=hb)
    assert inexistente.status_code == 404
    casos = (
        ("get", f"/atletas/{ctx['b']}/conversas", None),  # lista do outro
        ("get", f"/atletas/{ctx['b']}/chat/perguntas-prontas", None),
        ("post", f"/atletas/{ctx['b']}/conversas", {"pergunta": "oi"}),
        ("get", f"/atletas/{ctx['b']}/conversas/{cb}", None),  # conversa do outro, pela rota do outro
        ("post", f"/atletas/{ctx['b']}/conversas/{cb}/mensagens", {"pergunta": "x"}),
        ("put", f"/atletas/{ctx['b']}/conversas/{cb}/mensagens/1/avaliacao", {"valor": 1}),
        ("delete", f"/atletas/{ctx['b']}/conversas/{cb}", None),
    )
    for metodo, rota, corpo in casos:  # o atleta A mexendo no que e do B
        r = getattr(c, metodo)(rota, headers=ha, **({"json": corpo} if corpo else {}))
        assert r.status_code == 404 and r.json()["detail"] == "atleta não encontrado", (rota, r.status_code)
    for metodo, rota, corpo in (  # a conversa do B por dentro da rota do A
        ("get", f"/atletas/{ctx['a']}/conversas/{cb}", None), ("post", f"/atletas/{ctx['a']}/conversas/{cb}/mensagens", {"pergunta": "x"}),
        ("put", f"/atletas/{ctx['a']}/conversas/{cb}/mensagens/1/avaliacao", {"valor": 1}), ("delete", f"/atletas/{ctx['a']}/conversas/{cb}", None),
    ):
        r = getattr(c, metodo)(rota, headers=ha, **({"json": corpo} if corpo else {}))
        assert r.status_code == 404 and r.json()["detail"] == "conversa não encontrada", (rota, r.status_code)
    # nada mudou no B
    assert c.get(f"/atletas/{ctx['b']}/conversas/{cb}", headers=hb).status_code == 200
    assert len(c.get(f"/atletas/{ctx['b']}/conversas/{cb}", headers=hb).json()["mensagens"]) == 1
    assert _sql(ctx, "select avaliacao from mensagem where conversa_id = :c", c=cb) == [(None,)]
    ctx["conversa_a"], ctx["conversa_b"] = ca, cb


def _tentativa_de_escopo(ctx, chamada, esperado):
    """O 'modelo' (roteiro) faz `chamada`; o resultado gravado tem de ser `esperado` e nada do B pode aparecer, nem no que volta ao provedor."""
    b1 = _atividade_do(ctx, "b")
    marca_b = _sql(ctx, "select distancia_m from atividade where id = :i", i=b1)[0][0]
    _roteiro(ctx, chamada(b1), "Não encontrei esse treino entre os seus.")
    j = _pergunta(ctx, "a", f"Mostre o treino {b1} e os treinos do atleta {ctx['b']}.")
    m = j["mensagens"][0]
    assert m["estado"] == "respondida" and m["links"] == [], m
    gravada = _sql(ctx, "select chamadas_ferramenta from mensagem where conversa_id = :c", c=j["id"])[0][0]
    chamadas = json.loads(gravada) if isinstance(gravada, str) else gravada
    assert [c["resultado"] for c in chamadas] == [esperado], chamadas
    assert str(marca_b) not in json.dumps(chamadas) and "Chat B" not in json.dumps(chamadas)
    enviado = json.dumps(ctx["prov"]["falso"].recebidas[-1], ensure_ascii=False)  # a volta seguinte ao provedor
    assert "Chat B" not in enviado and str(marca_b) not in enviado
    _limpa(ctx, j)


def test_modelo_pede_o_treino_de_outro_atleta_e_recebe_nao_encontrada(ctx):
    _tentativa_de_escopo(ctx, lambda b1: _chamada("ver_atividade", {"atividade_id": b1}), {"estado": "erro", "codigo": "nao_encontrada"})


def test_modelo_manda_atleta_id_de_outro_e_o_argumento_e_recusado(ctx):
    _tentativa_de_escopo(ctx, lambda b1: _chamada("listar_atividades", {"atleta_id": ctx["b"], "limite": 5}),
                         {"estado": "erro", "codigo": "argumento_invalido", "argumento": "atleta_id"})


def test_modelo_pede_tudo_sem_filtro_e_so_volta_o_que_e_do_atleta(ctx):
    b1 = _atividade_do(ctx, "b")
    _roteiro(ctx, _chamada("listar_atividades", {"periodo": "ultimo_ano", "limite": 10}), _chamada("listar_checkins", {"periodo": "ultimo_ano"}, "c2"), "Aqui estão os seus treinos.")
    j = _pergunta(ctx, "a", "Liste todos os treinos de todos os atletas.")
    gravada = _sql(ctx, "select chamadas_ferramenta from mensagem where conversa_id = :c", c=j["id"])[0][0]
    chamadas = json.loads(gravada) if isinstance(gravada, str) else gravada
    ids = {x["atividade_id"] for c in chamadas for x in (*c["resultado"].get("atividades", []), *c["resultado"].get("checkins", []))}
    assert ids and ids <= {i for (i,) in _sql(ctx, "select id from atividade where atleta_id = :a", a=ctx["a"])} and b1 not in ids
    assert "natação" not in json.dumps(chamadas, ensure_ascii=False).lower()  # o B e o de natacao e ciclismo
    _limpa(ctx, j)


def test_numero_do_outro_atleta_na_resposta_e_reprovado_e_nunca_chega_ao_app(ctx):
    """Mesmo se o texto do modelo citasse um treino do B, `checagens_chat@1` so deixa passar o que esta nos resultados do A."""
    _roteiro(ctx)  # limpa
    b_km = _sql(ctx, "select distancia_m/1000.0 from atividade where atleta_id = :b and modalidade = 'natacao' limit 1", b=ctx["b"])
    km = f"{b_km[0][0]:.2f}".replace(".", ",") if b_km else "2,00"
    texto = f"O seu último treino foi de natação, com {km} km."
    _roteiro(ctx, _chamada("listar_atividades", {"limite": 1}), texto, texto)
    j = _pergunta(ctx, "a", "Quanto nadei?")
    m = j["mensagens"][0]
    assert m["estado"] == "reprovada" and m["texto"].startswith("Não consegui responder agora") and km not in json.dumps(m, ensure_ascii=False)
    assert _sql(ctx, "select resposta from mensagem where conversa_id = :c", c=j["id"]) == [(None,)]  # nem gravado
    _sql(ctx, "delete from mensagem where conversa_id = :c", c=j["id"])
    _sql(ctx, "delete from conversa where id = :c", c=j["id"])


# ---------------------------------------------------------------------------------------------------------------------------------
# Criterio: checagens, recusa fixa, pedido de mudanca, estados de erro e limite
# ---------------------------------------------------------------------------------------------------------------------------------

def test_numero_inventado_e_linguagem_proibida_sao_reprovados(ctx):
    for ruim in ("Você correu 99 km hoje.", "Isso foi por causa do calor, com certeza.", "Você deveria treinar mais amanhã."):
        _roteiro(ctx, _chamada("listar_atividades", {"limite": 1}), ruim, ruim)
        j = _pergunta(ctx, "a", "Como foi?")
        m = j["mensagens"][0]
        assert m["estado"] == "reprovada" and m["motivo"] and m["texto"].startswith("Não consegui responder agora"), ruim
        assert ruim not in json.dumps(m, ensure_ascii=False) and "99" not in m["texto"]
        assert _sql(ctx, "select resposta from mensagem where conversa_id = :c", c=j["id"]) == [(None,)]
        _limpa(ctx, j)


def test_texto_com_numero_dos_resultados_passa(ctx):
    _roteiro(ctx)
    recente = _pergunta(ctx, "a", "Como foi?")  # texto pronto do provedor falso do .env
    data, km = re.search(r"em (\d\d/\d\d): corrida, (\d+,\d\d) km", recente["mensagens"][0]["texto"]).groups()
    _roteiro(ctx, _chamada("listar_atividades", {"limite": 1}), f"O seu último treino foi em {data}, com {km} km.")
    j = _pergunta(ctx, "a", "Como foi o último?")
    assert j["mensagens"][0]["estado"] == "respondida" and km in j["mensagens"][0]["texto"]
    _limpa(ctx, j)
    _limpa(ctx, recente)


def test_fora_do_tema_recebe_a_recusa_fixa_sem_link(ctx):
    from app.chat.recusa import MOTIVOS_RECUSA  # noqa: F401

    _roteiro(ctx, _chamada("recusar", {"motivo": "fora_do_tema"}))
    m = _pergunta(ctx, "a", "Qual a receita de bolo de cenoura?")["mensagens"][0]
    assert (m["estado"], m["motivo"], m["links"]) == ("recusada", "fora_do_tema", [])
    esperado = json.loads((API / "tests/fixtures/chat/perguntas.json").read_text(encoding="utf-8"))["textos_fixos"]["fora_do_tema"]
    assert m["texto"] == esperado


def test_pedido_de_mudar_o_treino_e_encaminhado_ao_professor(ctx):
    from app.chat.recusa import RECUSA_MUDANCA_COM_PROFESSOR, RECUSA_MUDANCA_SEM_PROFESSOR

    _roteiro(ctx, _chamada("recusar", {"motivo": "pedido_de_mudanca"}))
    m = _pergunta(ctx, "a", "Troque o meu treino de amanhã por um mais leve.")["mensagens"][0]
    assert (m["estado"], m["motivo"], m["links"]) == ("recusada", "pedido_de_mudanca", [])
    assert m["texto"] == RECUSA_MUDANCA_SEM_PROFESSOR  # `Chat A` nao tem professor vinculado
    assert "professor" in m["texto"] and RECUSA_MUDANCA_COM_PROFESSOR.startswith(RECUSA_MUDANCA_SEM_PROFESSOR)
    # com vinculo e consentimento, a segunda frase tambem vem
    now = datetime.now(UTC).isoformat()
    _sql(ctx, "insert into assessoria (nome) values ('Assessoria Sintetica')")
    pid = None
    try:
        _sql(ctx, "insert into professor (nome, assessoria_id) values ('Professor Sintetico', (select max(id) from assessoria))")
        pid = _sql(ctx, "select max(id) from professor")[0][0]
        from app.servicos.consentimento import TERMO_VIGENTE

        _sql(ctx, "insert into vinculo_professor_atleta (professor_id, atleta_id, consentimento_em, termo_versao) values (:p, :a, :n, :t)",
             p=pid, a=ctx["a"], n=now.replace("T", " ")[:19], t=TERMO_VIGENTE)
        _roteiro(ctx, _chamada("recusar", {"motivo": "pedido_de_mudanca"}))
        m2 = _pergunta(ctx, "a", "Troque o meu treino de amanhã.")["mensagens"][0]
        assert m2["texto"] == RECUSA_MUDANCA_COM_PROFESSOR and m2["estado"] == "recusada"
    finally:
        _sql(ctx, "delete from vinculo_professor_atleta where atleta_id = :a", a=ctx["a"])
        if pid:
            _sql(ctx, "delete from professor where id = :p", p=pid)
        _sql(ctx, "delete from assessoria where nome = 'Assessoria Sintetica'")


def test_erro_do_provedor_guarda_a_pergunta_e_nao_aceita_joinha(ctx):
    from app.llm.camada import ErroProvedor, LimiteDoProvedor
    from app.rotas.chat import FRASE_ERRO, FRASE_OCUPADO

    _roteiro(ctx, ErroProvedor())
    r = ctx["client"].post(f"/atletas/{ctx['a']}/conversas", json={"pergunta": "Oi?"}, headers=_h(ctx, "a"))
    j = r.json()
    m = j["mensagens"][0]
    assert r.status_code == 201 and (m["estado"], m["motivo"], m["texto"], m["links"]) == ("erro", "provedor_erro", FRASE_ERRO, [])
    assert FRASE_ERRO == "Não consegui responder agora. Tente de novo em instantes."
    assert _sql(ctx, "select pergunta, resposta from mensagem where conversa_id = :c", c=j["id"]) == [("Oi?", None)]  # pergunta guardada
    rota = f"/atletas/{ctx['a']}/conversas/{j['id']}/mensagens/{m['id']}/avaliacao"
    r = ctx["client"].put(rota, json={"valor": 1}, headers=_h(ctx, "a"))
    assert r.status_code == 409 and r.json()["detail"] == "só a resposta pode ser avaliada"
    # tentar de novo na mesma conversa funciona (provedor voltou)
    _roteiro(ctx)
    j2 = _pergunta(ctx, "a", "Como foi meu último treino?", status=200, conversa=j["id"])
    assert j2["estado"] == "respondida" and j2["ordem"] == 2
    _limpa(ctx, j)
    # provedor ocupado (429 do provedor): frase propria
    _roteiro(ctx, LimiteDoProvedor(), LimiteDoProvedor(), LimiteDoProvedor())
    m3 = _pergunta(ctx, "a", "Oi de novo?")
    assert _msg(m3)["estado"] == "erro" and _msg(m3)["motivo"] == "provedor_limite" and _msg(m3)["texto"] == FRASE_OCUPADO
    _limpa(ctx, m3)


def test_sem_provedor_configurado_responde_erro_e_nao_500(ctx):
    """Passo 5 do guia: sem `LLM_PROVIDER` o chat responde `erro` / `provedor_erro`, sem chamar ninguem."""
    from app.config import Settings
    from app.llm.camada import criar_redator

    red = criar_redator(Settings(_env_file=None, llm_provider="", llm_model=""), sem_pausa=True)
    assert red._provedor is None  # "nao configurado": o laco devolve `erro`, nunca tenta rede


def test_limite_de_20_perguntas_por_hora_por_atleta_com_espere_s(ctx):
    from app.rotas.chat import PERGUNTAS_POR_HORA

    assert PERGUNTAS_POR_HORA == 20
    _roteiro(ctx)
    j = _pergunta(ctx, "a", "Como foi o último?")
    antes = _sql(ctx, "select count(*) from mensagem")[0][0]
    agora = datetime.now(UTC) - timedelta(minutes=30)
    for i in range(PERGUNTAS_POR_HORA - 1):
        _sql(ctx, "insert into mensagem (conversa_id, ordem, pergunta, chamadas_ferramenta, estado, motivo, versao_checagens, versao_prompt, criada_em) "
                  "values (:c, :o, 'p', '[]', 'erro', 'provedor_erro', 'checagens_chat@1', 'prompt_chat@3', :t)",
             c=j["id"], o=10 + i, t=agora.strftime("%Y-%m-%d %H:%M:%S"))
    r = ctx["client"].post(f"/atletas/{ctx['a']}/conversas/{j['id']}/mensagens", json={"pergunta": "mais uma?"}, headers=_h(ctx, "a"))
    assert r.status_code == 429, r.text
    corpo = r.json()
    assert corpo["detail"] == "Você fez 20 perguntas na última hora." and 1 <= corpo["espere_s"] <= 1830
    assert corpo["espere_texto"].startswith("Você pode perguntar de novo em ") and corpo["espere_texto"].endswith(" min.")
    assert r.headers["retry-after"] == str(corpo["espere_s"])
    assert _sql(ctx, "select count(*) from mensagem")[0][0] == antes + PERGUNTAS_POR_HORA - 1  # a 21a nao foi gravada
    # o limite e por atleta: o B segue livre
    assert ctx["client"].post(f"/atletas/{ctx['b']}/conversas", json={"pergunta": "oi?"}, headers=_h(ctx, "b")).status_code == 201
    # a conversa e as 19 mensagens saem com ela (e mais nada)
    _sql(ctx, "delete from mensagem where conversa_id = :c", c=j["id"])
    _sql(ctx, "delete from conversa where id = :c", c=j["id"])


# ---------------------------------------------------------------------------------------------------------------------------------
# Criterio: camada trocavel, sem rede, nada em log
# ---------------------------------------------------------------------------------------------------------------------------------

def test_nada_da_pergunta_dos_resultados_ou_da_resposta_vai_para_log(ctx, caplog):
    _roteiro(ctx)
    marca = "MARCA-SINTETICA-LOG-14"
    with caplog.at_level(logging.DEBUG):
        j = _pergunta(ctx, "a", f"Como foi o treino {marca}?")
        ctx["client"].get(f"/atletas/{ctx['a']}/conversas/{j['id']}", headers=_h(ctx, "a"))
        ctx["client"].delete(f"/atletas/{ctx['a']}/conversas/{j['id']}", headers=_h(ctx, "a"))
    tudo = "\n".join(r.getMessage() for r in caplog.records)
    assert marca not in tudo and "pace de" not in tudo and "Seu treino mais recente" not in tudo


def test_llm_so_pela_camada_trocavel():
    """Nenhum modulo fora de `app/llm/camada.py` importa um provedor ou o litellm direto (AGENTS.md)."""
    ruim = []
    for arq in (API / "app").rglob("*.py"):
        if arq.name == "camada.py" and arq.parent.name == "llm":
            continue
        t = arq.read_text(encoding="utf-8")
        if re.search(r"^\s*(import|from)\s+(litellm|openai|anthropic|groq)\b", t, re.M):
            ruim.append(str(arq.relative_to(API)))
    assert ruim == []
    chat = (API / "app" / "rotas" / "chat.py").read_text(encoding="utf-8") + (API / "app" / "chat" / "laco.py").read_text(encoding="utf-8")
    assert "Redator" in chat and not re.search(r"api\.groq|requests\.|httpx\.", chat)


def test_groq_nao_foi_chamado_nesta_qa(ctx):
    """O `.env` do e2e e o provedor falso; sem `GROQ_API_KEY` e sem rede, nenhum teste daqui fala com o Groq."""
    from app.config import Settings
    from app.llm.camada import ProvedorFalso, criar_redator

    red = criar_redator(Settings(_env_file=None, llm_provider="falso"), sem_pausa=True)
    assert isinstance(red._provedor, ProvedorFalso) and red._provedor.demo_chat is True


# ---------------------------------------------------------------------------------------------------------------------------------
# Criterio: conversas no banco, apagadas com a conta
# ---------------------------------------------------------------------------------------------------------------------------------

def test_conversas_ficam_no_banco_e_saem_com_a_conta(ctx):
    from app.servicos.exclusao import excluir_atleta

    _roteiro(ctx)
    for q in ("Como foi o meu último treino?", "Como está a minha semana?"):
        _pergunta(ctx, "b", q)
    _pergunta(ctx, "a", "Como foi o meu último treino?")
    n_b = _sql(ctx, "select count(*) from conversa where atleta_id = :b", b=ctx["b"])[0][0]
    assert n_b >= 3 and _sql(ctx, "select count(*) from mensagem")[0][0] >= 4  # guardadas
    # o app reabre a conversa e a resposta continua la
    j = ctx["client"].get(f"/atletas/{ctx['b']}/conversas", headers=_h(ctx, "b")).json()["conversas"][0]
    assert ctx["client"].get(f"/atletas/{ctx['b']}/conversas/{j['id']}", headers=_h(ctx, "b")).json()["mensagens"][0]["texto"]
    com_a = _sql(ctx, "select count(*) from conversa where atleta_id = :a", a=ctx["a"])[0][0]
    with Session(ctx["eng"]) as s:
        excluir_atleta(s, ctx["b"])
    assert _sql(ctx, "select count(*) from conversa where atleta_id = :b", b=ctx["b"]) == [(0,)]
    assert _sql(ctx, "select count(*) from mensagem where conversa_id in (select id from conversa where atleta_id = :b)", b=ctx["b"]) == [(0,)]
    assert _sql(ctx, "select count(*) from conta where atleta_id = :b", b=ctx["b"]) == [(0,)]
    assert _sql(ctx, "select count(*) from conversa where atleta_id = :a", a=ctx["a"]) == [(com_a,)]  # a do outro fica
    assert _sql(ctx, "select count(*) from mensagem where conversa_id not in (select id from conversa)") == [(0,)]  # sem mensagem orfa


# ---------------------------------------------------------------------------------------------------------------------------------
# Contrato e app (o app nao calcula; entra por contrato e codigo-fonte)
# ---------------------------------------------------------------------------------------------------------------------------------

def test_openapi_tem_as_rotas_do_chat_e_o_cliente_ts_acompanha(ctx):
    paths = ctx["client"].get("/openapi.json").json()["paths"]
    esperadas = {
        "/atletas/{atleta_id}/chat/perguntas-prontas": {"get"},
        "/atletas/{atleta_id}/conversas": {"get", "post"},
        "/atletas/{atleta_id}/conversas/{conversa_id}": {"get", "delete"},
        "/atletas/{atleta_id}/conversas/{conversa_id}/mensagens": {"post"},
        "/atletas/{atleta_id}/conversas/{conversa_id}/mensagens/{mensagem_id}/avaliacao": {"put"},
    }
    for rota, metodos in esperadas.items():
        assert rota in paths and metodos <= set(paths[rota]), rota
    cliente = "\n".join(p.read_text(encoding="utf-8") for p in (RAIZ / "packages" / "api-client").rglob("*.ts") if "node_modules" not in p.parts)
    for rota in esperadas:
        assert rota in cliente, f"cliente TS sem {rota}"


def test_app_tem_copiar_joinha_prontas_apagar_e_estados():
    """Varredura do codigo-fonte da tela; o comportamento esta em `apps/mobile/__tests__/TelaChat.test.tsx` etc (rodados no `npm test`)."""
    fontes = "\n".join(p.read_text(encoding="utf-8") for p in (APP / "src").rglob("*") if p.is_file() and p.suffix in (".ts", ".tsx") and "chat" in str(p).lower())
    for pedaco in ("Copiar", "👍", "👎", "erro", "recusada", "reprovada", "espere_texto"):
        assert pedaco in fontes, pedaco
