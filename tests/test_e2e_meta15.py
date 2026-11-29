"""QA de ponta a ponta da Meta 15, as conexoes por convite (issue #669; #657 a #668).

Segue `docs/produto/meta-15-como-rodar.md`: migracoes (alembic, ate o head) -> `python -m worker.carregar_professor` (dois professores,
quatro atletas, um vinculo antigo) -> contas pelo comando de verdade (`worker.conta criar`) -> `POST /sessao` de cada um (sessoes
separadas, cada papel com o seu token) -> as rotas de convite e conexao. Um teste por item do criterio de pronto da meta
(`docs/produto/roadmap.md`, Meta 15): codigo usado, vencido e cancelado com o mesmo `404` byte a byte, `429` apos 5 falhas, dois aceites
ao mesmo tempo (um vence), desfazer pelos dois lados, `termo@0` derrubado, linha "Seu professor" resumida com dois professores, exclusao
da conta e o codigo que nunca vai a log, caminho, query ou banco em claro.

Por padrao num SQLite temporario. Com `E2E_META15_DATABASE_URL` (um Postgres VAZIO, banco proprio: nunca o do dia a dia) roda no
Postgres de verdade, onde a corrida do aceite e de verdade. So dado sintetico; sem rede (guarda de socket no processo e nos subprocessos).
Os testes seguem a ordem do arquivo e dividem o mesmo banco, entao a ordem importa. O Groq NAO e chamado.
"""

import logging
import os
import re
import socket
import subprocess
import sys
import threading
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

RAIZ = Path(__file__).resolve().parents[1]
API = RAIZ / "services" / "api"
SENHA = "senha-sintetica-15"
TERMO = "termo@1"
TERMO_ANTIGO = "termo@0-provisorio"
INVALIDO = {"detail": [{"loc": ["body", "codigo"], "msg": "código inválido", "type": "convite_invalido"}]}
ALFABETO = re.compile(r"^[A-HJ-NP-Z2-9]{4}-[A-HJ-NP-Z2-9]{4}$")

if str(API) not in sys.path:
    sys.path.insert(0, str(API))

IDENTIDADE = """{
  "assessoria": "Assessoria Fixture Meta 15",
  "professores": [{"nome": "Carlos Fixture"}, {"nome": "Marina Fixture"}],
  "professor_do_piloto": "Carlos Fixture",
  "atletas": [
    {"nome": "Atleta Fixture Ana", "vinculos": []},
    {"nome": "Atleta Fixture Bruno", "vinculos": []},
    {"nome": "Atleta Fixture Davi", "vinculos": []},
    {"nome": "Atleta Fixture Velho", "vinculos": [{"professor": "Carlos Fixture", "consentimento_em": "2025-11-10T12:00:00+00:00"}]}
  ]
}
"""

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
    """O `conftest.py` da raiz tira o login dos e2e das Metas 1 a 12. Aqui vale a sessao de verdade: as duas sobrescritas saem."""
    from app.autenticacao import atleta_da_sessao, professor_da_sessao
    from app.main import app

    app.dependency_overrides.pop(atleta_da_sessao, None)
    app.dependency_overrides.pop(professor_da_sessao, None)
    yield


def _roda(args, env, entrada=None):
    r = subprocess.run([sys.executable, *args], env=env, cwd=API, capture_output=True, text=True, input=entrada)
    assert r.returncode == 0, f"{args}\nstdout: {r.stdout}\nstderr: {r.stderr}"
    return r


class _Log(logging.Handler):
    def __init__(self):
        super().__init__(logging.DEBUG)
        self.linhas: list[str] = []

    def emit(self, registro):
        self.linhas.append(registro.getMessage() + " " + str(registro.__dict__.get("args", "")))


@pytest.fixture(scope="module")
def ctx(tmp_path_factory):
    from app.db.session import get_session
    from app.main import app

    base = tmp_path_factory.mktemp("e2e_meta15")
    guarda = base / "guarda"
    guarda.mkdir()
    (guarda / "sitecustomize.py").write_text(GUARDA, encoding="utf-8")
    fx = base / "fx"
    fx.mkdir()
    (fx / "identidade.json").write_text(IDENTIDADE, encoding="utf-8")
    url = os.environ.get("E2E_META15_DATABASE_URL") or f"sqlite:///{base / 'treino.db'}"
    assert url.startswith(("sqlite:///", "postgresql+psycopg://"))
    assert ":5433/" not in url and ":8001" not in url  # nunca o banco do dia a dia
    env = {**os.environ, "DATABASE_URL": url, "PYTHONPATH": str(guarda), "LLM_PROVIDER": "falso"}
    env.pop("VIRTUAL_ENV", None)
    r = subprocess.run(
        [sys.executable, "-c", "import socket; socket.create_connection(('example.com', 80), timeout=1)"],
        env=env, capture_output=True, text=True,
    )
    assert r.returncode != 0 and "conexao de rede" in r.stderr  # a guarda vale mesmo
    _roda(["-m", "alembic", "upgrade", "head"], env)
    carga = _roda(["-m", "worker.carregar_professor", "--fixtures", str(fx)], env)
    assert "professores=2 atletas=4 vinculos=1" in carga.stdout, carga.stdout
    quem = {"professor1": ("professor", 1), "professor2": ("professor", 2), "atleta1": ("atleta", 1), "atleta2": ("atleta", 2),
            "atleta3": ("atleta", 3), "atleta4": ("atleta", 4)}
    for email, (papel, i) in quem.items():
        c = _roda(["-m", "worker.conta", "criar", "--email", f"{email}@exemplo.com", f"--{papel}", str(i), "--senha-stdin"], env, SENHA)
        assert "conta criada" in c.stdout
    eng = create_engine(url)
    with eng.begin() as c:  # o vinculo antigo do `Velho` volta a versao antiga do termo (passo 3 do guia)
        c.execute(text("update vinculo_professor_atleta set termo_versao = :v where atleta_id = 4"), {"v": TERMO_ANTIGO})

    def sessao():
        with Session(eng) as s:
            yield s

    app.dependency_overrides[get_session] = sessao
    log = _Log()
    raiz = logging.getLogger()
    nivel = raiz.level
    raiz.setLevel(logging.DEBUG)
    raiz.addHandler(log)
    urls: list[str] = []
    client = TestClient(app, raise_server_exceptions=False)
    envia = client.send

    def registra(req, *a, **k):
        urls.append(str(req.url))
        return envia(req, *a, **k)

    client.send = registra
    try:
        yield {"client": client, "eng": eng, "env": env, "tokens": {}, "codigos": [], "log": log, "urls": urls, "base": base}
    finally:
        raiz.removeHandler(log)
        raiz.setLevel(nivel)
        app.dependency_overrides.clear()
        eng.dispose()


def _sql(ctx, comando, **p):
    with ctx["eng"].begin() as c:
        r = c.execute(text(comando), p)
        return r.all() if r.returns_rows else []


def _h(ctx, quem):
    """Uma sessao por pessoa (login de verdade, sem cookie compartilhado entre elas)."""
    if quem not in ctx["tokens"]:
        r = ctx["client"].post("/sessao", json={"email": f"{quem}@exemplo.com", "senha": SENHA})
        assert r.status_code == 200, r.text
        ctx["tokens"][quem] = r.json()["token"]
        ctx["client"].cookies.clear()
    return {"Authorization": f"Bearer {ctx['tokens'][quem]}"}


PROF = {1: "professor1", 2: "professor2"}
ATL = {i: f"atleta{i}" for i in (1, 2, 3, 4)}


def _gera(ctx, prof, etiqueta=None):
    r = ctx["client"].post(f"/professores/{prof}/convites", json={"etiqueta": etiqueta} if etiqueta else {}, headers=_h(ctx, PROF[prof]))
    assert r.status_code == 201, r.text
    j = r.json()
    ctx["codigos"].append(j["codigo"])
    return j["convite_id"], j["codigo"]


def _consulta(ctx, atleta, codigo):
    return ctx["client"].post(f"/atletas/{atleta}/convites/consulta", json={"codigo": codigo}, headers=_h(ctx, ATL[atleta]))


def _aceita(ctx, atleta, codigo, termo=TERMO):
    return ctx["client"].post(f"/atletas/{atleta}/conexoes", json={"codigo": codigo, "termo_versao": termo}, headers=_h(ctx, ATL[atleta]))


def _alunos(ctx, prof=1):
    r = ctx["client"].get(f"/professores/{prof}/alunos", headers=_h(ctx, PROF[prof]))
    assert r.status_code == 200, r.text
    return r.json()


def _estado_convite(ctx, convite_id):
    j = ctx["client"].get("/professores/1/convites", headers=_h(ctx, "professor1")).json()
    return next((c["estado"] for c in j if c["convite_id"] == convite_id), None)


def _estado_convite2(ctx, convite_id):
    j = ctx["client"].get("/professores/2/convites", headers=_h(ctx, "professor2")).json()
    return next((c["estado"] for c in j if c["convite_id"] == convite_id), None)


# ---------------------------------------------------------------------------------------------------------------------------------
# Passos 1 a 4 do guia: banco, carga, contas, sessoes separadas, termo
# ---------------------------------------------------------------------------------------------------------------------------------

def test_banco_na_0021_e_a_carga_do_guia(ctx):
    (versao,), = _sql(ctx, "select version_num from alembic_version")
    assert versao >= "0021"
    assert sorted(n for (n,) in _sql(ctx, "select nome from professor")) == ["Carlos Fixture", "Marina Fixture"]
    assert [n for (n,) in _sql(ctx, "select nome from atleta order by id")] == [
        "Atleta Fixture Ana", "Atleta Fixture Bruno", "Atleta Fixture Davi", "Atleta Fixture Velho"]
    assert _sql(ctx, "select atleta_id, termo_versao from vinculo_professor_atleta") == [(4, TERMO_ANTIGO)]
    assert _sql(ctx, "select count(*) from convite") == [(0,)]


def test_cada_pessoa_tem_a_sua_sessao_e_toda_rota_exige_sessao(ctx):
    c = ctx["client"]
    for quem, papel, chave, valor in (("professor1", "professor", "professor_id", 1), ("professor2", "professor", "professor_id", 2),
                                       ("atleta1", "atleta", "atleta_id", 1), ("atleta2", "atleta", "atleta_id", 2)):
        r = c.post("/sessao", json={"email": f"{quem}@exemplo.com", "senha": SENHA})
        assert r.status_code == 200
        j = r.json()
        assert (j["papel"], j[chave], j["troca_de_senha_obrigatoria"]) == (papel, valor, False)
        c.cookies.clear()
    assert len({_h(ctx, q) ["Authorization"] for q in ("professor1", "professor2", "atleta1", "atleta2", "atleta3", "atleta4")}) == 6
    for metodo, rota, corpo in (
        ("post", "/professores/1/convites", {}), ("get", "/professores/1/convites", None), ("get", "/professores/1/alunos", None),
        ("delete", "/professores/1/alunos/1", None), ("delete", "/professores/1/convites/1", None),
        ("post", "/atletas/1/convites/consulta", {"codigo": "ZZZZ-ZZZZ"}), ("post", "/atletas/1/conexoes", {"codigo": "ZZZZ-ZZZZ", "termo_versao": TERMO}),
        ("get", "/atletas/1/professores", None), ("delete", "/atletas/1/conexoes/1", None), ("get", "/termo-de-consentimento", None),
    ):
        assert getattr(c, metodo)(rota, **({"json": corpo} if corpo is not None else {})).status_code == 401, rota
    # cada papel so entra na rota do outro como 404 (o de sempre), e um atleta nao le a lista de outro
    assert c.post("/professores/1/convites", json={}, headers=_h(ctx, "atleta1")).status_code == 404
    assert c.get("/atletas/1/professores", headers=_h(ctx, "professor1")).status_code == 404
    assert c.get("/atletas/1/professores", headers=_h(ctx, "atleta2")).status_code == 404
    assert c.get("/professores/2/alunos", headers=_h(ctx, "professor1")).status_code == 404


def test_o_termo_1_provisorio_com_o_escopo(ctx):
    j = ctx["client"].get("/termo-de-consentimento", headers=_h(ctx, "atleta1")).json()
    assert j["versao"] == TERMO and j["provisorio"] is True and j["texto"]
    assert len(j["escopo"]["ve"]) == 7 and len(j["escopo"]["nao_ve"]) == 4


# ---------------------------------------------------------------------------------------------------------------------------------
# Passo 5: gerar, consultar, aceitar
# ---------------------------------------------------------------------------------------------------------------------------------

def test_o_professor_gera_o_codigo_que_so_aparece_uma_vez_e_so_o_hash_fica_no_banco(ctx):
    c = ctx["client"]
    r = c.post("/professores/1/convites", json={"etiqueta": "Ana"}, headers=_h(ctx, "professor1"))
    assert r.status_code == 201
    j = r.json()
    ctx["codigos"].append(j["codigo"])
    ctx["ana_convite"], ctx["ana_codigo"] = j["convite_id"], j["codigo"]
    assert ALFABETO.match(j["codigo"]) and not set("01OIL") & set(j["codigo"])
    exp = datetime.fromisoformat(j["expira_em"].replace("Z", "+00:00"))
    assert timedelta(hours=47, minutes=50) < exp - datetime.now(UTC) < timedelta(hours=48, minutes=1)
    assert re.match(r"^Vale até \d\d/\d\d, \d\d:\d\d$", j["expira_texto"])
    lista = c.get("/professores/1/convites", headers=_h(ctx, "professor1"))
    assert j["codigo"] not in lista.text and j["codigo"].replace("-", "") not in lista.text
    assert [(x["convite_id"], x["estado"], x["etiqueta"]) for x in lista.json()] == [(j["convite_id"], "aberto", "Ana")]
    assert not any(j["codigo"].replace("-", "") in str(v) for linha in _sql(ctx, "select * from convite") for v in linha)
    (h,), = _sql(ctx, "select codigo_hash from convite")
    assert len(h) == 64 and h != j["codigo"]


def test_consulta_nao_gasta_nada_e_aceita_minusculas_sem_hifen(ctx):
    cod = ctx["ana_codigo"]
    r = _consulta(ctx, 1, cod.lower().replace("-", ""))
    assert r.status_code == 200
    j = r.json()
    assert j["professor"]["nome"] == "Carlos Fixture" and j["termo"]["versao"] == TERMO and j["termo"]["provisorio"] is True
    assert len(j["termo"]["escopo"]["ve"]) == 7 and len(j["termo"]["escopo"]["nao_ve"]) == 4
    assert _consulta(ctx, 1, cod).status_code == 200
    assert _estado_convite(ctx, ctx["ana_convite"]) == "aberto"
    # o professor nao consulta (nem aceita) como atleta
    assert ctx["client"].post("/atletas/1/convites/consulta", json={"codigo": cod}, headers=_h(ctx, "professor1")).status_code == 404
    assert ctx["client"].post("/atletas/1/conexoes", json={"codigo": cod, "termo_versao": TERMO}, headers=_h(ctx, "professor1")).status_code == 404


def test_aceitar_com_o_termo_velho_da_409_e_nao_gasta_o_codigo(ctx):
    r = _aceita(ctx, 1, ctx["ana_codigo"], termo="termo@0-provisorio")
    assert r.status_code == 409 and r.json()["detail"][0]["type"] == "termo_desatualizado"
    assert _estado_convite(ctx, ctx["ana_convite"]) == "aberto"
    assert _sql(ctx, "select count(*) from vinculo_professor_atleta where atleta_id = 1") == [(0,)]


def test_aceitar_cria_o_vinculo_e_o_consentimento_na_mesma_operacao(ctx):
    r = _aceita(ctx, 1, ctx["ana_codigo"])
    assert r.status_code == 201
    j = r.json()
    assert (j["professor_id"], j["nome"], j["termo_versao"]) == (1, "Carlos Fixture", TERMO) and j["consentimento_em"]
    assert _sql(ctx, "select termo_versao, convite_id, consentimento_em is not null from vinculo_professor_atleta where atleta_id = 1") == [
        (TERMO, ctx["ana_convite"], True)]
    assert _sql(ctx, "select acao, termo_versao, convite_id from consentimento_evento where atleta_id = 1") == [("aceito", TERMO, ctx["ana_convite"])]
    assert _estado_convite(ctx, ctx["ana_convite"]) == "usado"
    lista = ctx["client"].get("/professores/1/convites", headers=_h(ctx, "professor1")).json()
    assert next(x for x in lista if x["convite_id"] == ctx["ana_convite"])["etiqueta"] is None  # a etiqueta some com o uso


def test_usar_de_novo_por_outro_atleta_da_o_404_uniforme_e_conta_uma_falha(ctx):
    r = _aceita(ctx, 2, ctx["ana_codigo"])
    assert r.status_code == 404 and r.json() == INVALIDO
    assert _sql(ctx, "select count(*) from vinculo_professor_atleta where atleta_id = 2") == [(0,)]


# ---------------------------------------------------------------------------------------------------------------------------------
# Passo 6: as listas e dois professores (a linha "Seu professor" resumida)
# ---------------------------------------------------------------------------------------------------------------------------------

def test_listas_dos_dois_lados_com_um_professor(ctx):
    j = ctx["client"].get("/atletas/1/professores", headers=_h(ctx, "atleta1")).json()
    assert j["termo_vigente"] == TERMO
    assert [(p["nome"], p["estado"], p["consentimento"]) for p in j["professores"]] == [("Carlos Fixture", "ativo", True)]
    assert re.match(r"^Conectado desde \d\d/\d\d/\d\d$", j["professores"][0]["conectado_texto"])
    assert j["seu_professor"]["texto"] == "Carlos vê seus treinos e check-ins" and j["seu_professor"]["quantidade"] == 1
    assert j["seu_professor"]["rotulo_falado"] == "Carlos Fixture vê seus treinos e check-ins. Abre suas conexões."
    alunos = _alunos(ctx)
    assert [(a["atleta_id"], a["nome"], a["ultimo_treino_texto"]) for a in alunos] == [(1, "Atleta Fixture Ana", "Sem treino nos últimos 14 dias")]
    assert "Atleta Fixture Velho" not in str(alunos)  # termo@0 vale como sem consentimento (passo 8)


def test_dois_aceites_do_mesmo_codigo_ao_mesmo_tempo_so_um_vence(ctx):
    _, cod = _gera(ctx, 2)
    barreira = threading.Barrier(2)
    saidas = {}

    def tenta(atleta):
        barreira.wait()
        saidas[atleta] = _aceita(ctx, atleta, cod).status_code

    for a in (1, 2):
        _h(ctx, ATL[a])  # a sessao de cada um ja existe antes da corrida
    ts = [threading.Thread(target=tenta, args=(a,)) for a in (1, 2)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert sorted(saidas.values()) == [201, 404], saidas
    ven = next(a for a, s in saidas.items() if s == 201)
    assert _sql(ctx, "select count(*) from vinculo_professor_atleta where professor_id = 2") == [(1,)]
    assert _sql(ctx, "select atleta_id from vinculo_professor_atleta where professor_id = 2") == [(ven,)]
    assert _sql(ctx, "select count(*) from consentimento_evento where professor_id = 2") == [(1,)]
    perdedor = 3 - ven
    assert _aceita(ctx, perdedor, cod).json() == INVALIDO  # o perdedor ve o mesmo 404 de sempre
    ctx["marina_ganhador"] = ven


def test_ana_com_dois_professores_ve_uma_linha_so_resumida(ctx):
    if ctx["marina_ganhador"] != 1:  # a Ana perdeu a corrida: aceita outro codigo da Marina
        _, cod = _gera(ctx, 2)
        assert _aceita(ctx, 1, cod).status_code == 201
    j = ctx["client"].get("/atletas/1/professores", headers=_h(ctx, "atleta1")).json()
    assert [p["nome"] for p in j["professores"]] == ["Carlos Fixture", "Marina Fixture"]
    s = j["seu_professor"]
    assert s["texto"] == "Carlos e mais 1 veem seus treinos" and s["quantidade"] == 2
    assert s["rotulo_falado"] == "Carlos Fixture e Marina Fixture veem seus treinos e check-ins. Abre suas conexões."
    assert "Atleta Fixture Ana" in str(_alunos(ctx, 2)) and "Atleta Fixture Ana" in str(_alunos(ctx, 1))


def test_ja_conectado_da_409_e_nao_gasta_o_codigo(ctx):
    cid, cod = _gera(ctx, 1)
    r = _aceita(ctx, 1, cod)
    assert r.status_code == 409 and r.json()["detail"][0]["type"] == "ja_conectado"
    assert _estado_convite(ctx, cid) == "aberto"
    assert _aceita(ctx, 1, cod).status_code == 409  # segue valendo para quem pode usar
    assert ctx["client"].delete(f"/professores/1/convites/{cid}", headers=_h(ctx, "professor1")).status_code == 204


# ---------------------------------------------------------------------------------------------------------------------------------
# Passo 7: usado, vencido, cancelado e inexistente com o mesmo 404; 5 falhas e o 429
# ---------------------------------------------------------------------------------------------------------------------------------

def test_cancelado_vencido_usado_e_inexistente_dao_o_mesmo_404_byte_a_byte(ctx):
    c = ctx["client"]
    cid_c, cancelado = _gera(ctx, 1)
    assert c.delete(f"/professores/1/convites/{cid_c}", headers=_h(ctx, "professor1")).status_code == 204
    r = c.delete(f"/professores/1/convites/{cid_c}", headers=_h(ctx, "professor1"))
    assert r.status_code == 409 and r.json()["detail"][0]["type"] == "convite_nao_aberto"  # existe, so nao esta aberto
    cid_v, vencido = _gera(ctx, 1)
    _sql(ctx, "update convite set expira_em = :e where id = :i", e=datetime.now(UTC) - timedelta(hours=1), i=cid_v)
    casos = {"cancelado": cancelado, "vencido": vencido, "usado": ctx["ana_codigo"], "inexistente": "ZZZZ-ZZZZ"}
    # a Davi (atleta 3) faz as quatro consultas: sao 4 das 5 falhas dela; o 429 vem no teste seguinte
    respostas = {nome: _consulta(ctx, 3, cod) for nome, cod in casos.items()}
    assert {n: r.status_code for n, r in respostas.items()} == {n: 404 for n in casos}
    assert len({r.content for r in respostas.values()}) == 1  # byte a byte
    assert respostas["usado"].json() == INVALIDO and respostas["usado"].content == respostas["inexistente"].content
    assert len({tuple(sorted((k, v) for k, v in r.headers.items() if k != "date")) for r in respostas.values()}) == 1
    # o mesmo vale para o aceite (corpo igual ao da consulta)
    assert _aceita(ctx, 4, cancelado, TERMO).content == respostas["cancelado"].content


def test_a_lista_do_professor_mostra_os_estados(ctx):
    estados = [x["estado"] for x in ctx["client"].get("/professores/1/convites", headers=_h(ctx, "professor1")).json()]
    assert {"usado", "cancelado", "vencido"} <= set(estados)


def test_cinco_falhas_dao_429_por_conta_ate_com_o_codigo_certo(ctx):
    c = ctx["client"]
    cid, certo = _gera(ctx, 1)
    # so as falhas contam: 409 e sucesso nao. A Davi tem 4; a quinta ainda e 404
    assert _consulta(ctx, 3, "ZZZZ-ZZZZ").status_code == 404
    r = _consulta(ctx, 3, certo)
    assert r.status_code == 429
    assert r.headers["retry-after"] == "900"
    assert r.json() == {"detail": "muitas tentativas", "espere_s": 900, "espere_texto": "Você pode tentar de novo em 15 min."}
    assert _aceita(ctx, 3, certo).status_code == 429  # nem o aceite passa
    assert _estado_convite(ctx, cid) == "aberto"  # o codigo certo nao foi gasto
    assert _sql(ctx, "select count(*) from vinculo_professor_atleta where atleta_id = 3") == [(0,)]
    # so a conta dela trava: o Velho (1 falha) e a Ana consultam o mesmo codigo normalmente
    assert _consulta(ctx, 4, certo).status_code == 200
    assert _consulta(ctx, 1, certo).status_code == 200
    assert c.get("/atletas/3/professores", headers=_h(ctx, "atleta3")).status_code == 200  # o resto da conta segue
    ctx["codigo_aberto_da_davi"] = (cid, certo)


def test_a_janela_de_15_minutos_solta_a_conta(ctx):
    _sql(ctx, "update tentativa_convite set ocorrida_em = :t", t=datetime.now(UTC) - timedelta(minutes=16))
    cid, certo = ctx["codigo_aberto_da_davi"]
    assert _consulta(ctx, 3, certo).status_code == 200


# ---------------------------------------------------------------------------------------------------------------------------------
# Passo 8: `termo@0` cai
# ---------------------------------------------------------------------------------------------------------------------------------

def test_termo_0_derrubado_o_atleta_antigo_vira_sem_consentimento(ctx):
    j = ctx["client"].get("/atletas/4/professores", headers=_h(ctx, "atleta4")).json()
    assert j["termo_vigente"] == TERMO
    (p,) = j["professores"]
    assert (p["nome"], p["estado"], p["consentimento"], p["termo_desatualizado"], p["conectado_texto"]) == (
        "Carlos Fixture", "termo_desatualizado", False, True, None)
    assert j["seu_professor"] == {"texto": "Tem um código do seu professor?", "rotulo_falado": "Tem um código do seu professor? Digitar o código.",
                                  "quantidade": 0, "acao": "Digitar"}
    assert [a["atleta_id"] for a in _alunos(ctx)] == [1]  # o Velho nao aparece
    assert "Velho" not in ctx["client"].get("/professores/1/caixa-do-dia", headers=_h(ctx, "professor1")).text


def test_o_velho_volta_com_um_codigo_novo_e_continua_uma_linha_so(ctx):
    cid, cod = _gera(ctx, 1)
    r = _aceita(ctx, 4, cod)
    assert r.status_code == 201 and r.json()["termo_versao"] == TERMO
    assert _sql(ctx, "select termo_versao, convite_id from vinculo_professor_atleta where atleta_id = 4") == [(TERMO, cid)]
    assert [a["atleta_id"] for a in _alunos(ctx)] == [1, 4]
    p = ctx["client"].get("/atletas/4/professores", headers=_h(ctx, "atleta4")).json()["professores"][0]
    assert p["estado"] == "ativo" and p["consentimento"] is True


# ---------------------------------------------------------------------------------------------------------------------------------
# Passo 9: desfazer pelos dois lados
# ---------------------------------------------------------------------------------------------------------------------------------

def _trem_da_caixa(ctx):
    j = ctx["client"].get("/professores/1/caixa-do-dia", headers=_h(ctx, "professor1")).json()
    return j, sorted(a["atleta_id"] for a in j["alunos"]) + sorted(n["atleta_id"] for n in j["novos"])


def test_o_atleta_desfaz_e_o_professor_nao_o_ve_mais_em_nenhuma_resposta(ctx):
    c = ctx["client"]
    # um treino sintetico do Velho, para a caixa do dia ter o que contar
    ini = (datetime.now(UTC) - timedelta(days=1)).replace(microsecond=0)
    _sql(ctx, "insert into atividade (atleta_id, fonte, fonte_id, modalidade, inicio, duracao_s, fuso_min) "
              "values (4, 'fx', 'fx-15-velho', 'corrida', :i, 1800, -180)", i=ini)
    antes_caixa, ids_antes = _trem_da_caixa(ctx)
    assert 4 in ids_antes
    r = c.delete("/atletas/4/conexoes/1", headers=_h(ctx, "atleta4"))
    assert r.status_code == 204 and r.content == b""
    assert c.delete("/atletas/4/conexoes/1", headers=_h(ctx, "atleta4")).status_code == 404
    depois_caixa, ids_depois = _trem_da_caixa(ctx)
    assert ids_depois == [i for i in ids_antes if i != 4]
    assert 4 not in [a["atleta_id"] for a in _alunos(ctx)]
    assert "Velho" not in str(depois_caixa) and "Velho" not in str(_alunos(ctx))
    assert len(depois_caixa["alunos"]) + len(depois_caixa["novos"]) == len(antes_caixa["alunos"]) + len(antes_caixa["novos"]) - 1  # a contagem muda
    # a mesma 404 de aluno que nao existe para quem tenta mexer no atleta que saiu
    ativ = _sql(ctx, "select id from atividade where fonte_id = 'fx-15-velho'")[0][0]
    put = c.put("/professores/1/tipos-de-treino", json=[{"atividade_id": ativ, "tipo_treino": "longo"}], headers=_h(ctx, "professor1"))
    nada = c.put("/professores/1/tipos-de-treino", json=[{"atividade_id": 999999, "tipo_treino": "longo"}], headers=_h(ctx, "professor1"))
    assert put.status_code == 404 and put.content == nada.content
    assert c.delete("/professores/1/alunos/4", headers=_h(ctx, "professor1")).status_code == 404
    # o dado do atleta fica; a linha do vinculo some; so o evento guarda quem desfez
    assert _sql(ctx, "select count(*) from atividade where atleta_id = 4") == [(1,)]
    assert _sql(ctx, "select count(*) from vinculo_professor_atleta where atleta_id = 4") == [(0,)]
    assert [a for (a,) in _sql(ctx, "select acao from consentimento_evento where atleta_id = 4 order by id")] == ["aceito", "revogado"]
    assert c.get("/atletas/4/professores", headers=_h(ctx, "atleta4")).json()["professores"] == []


def test_o_professor_desfaz_e_o_atleta_perde_so_aquela_conexao(ctx):
    c = ctx["client"]
    r = c.delete("/professores/1/alunos/1", headers=_h(ctx, "professor1"))
    assert r.status_code == 204 and r.content == b""
    assert c.delete("/professores/1/alunos/1", headers=_h(ctx, "professor1")).status_code == 404
    assert 1 not in [a["atleta_id"] for a in _alunos(ctx)] and "Atleta Fixture Ana" not in str(_trem_da_caixa(ctx)[0])
    j = c.get("/atletas/1/professores", headers=_h(ctx, "atleta1")).json()
    assert [p["nome"] for p in j["professores"]] == ["Marina Fixture"]  # a outra conexao segue
    assert j["seu_professor"]["texto"] == "Marina vê seus treinos e check-ins"
    assert _sql(ctx, "select acao from consentimento_evento where atleta_id = 1 and professor_id = 1 order by id") == [
        ("aceito",), ("desfeito_pelo_professor",)]


def test_o_atleta_desfaz_a_ultima_e_o_inicio_volta_a_pedir_o_codigo(ctx):
    c = ctx["client"]
    assert c.delete("/atletas/1/conexoes/2", headers=_h(ctx, "atleta1")).status_code == 204
    assert c.delete("/atletas/1/conexoes/2", headers=_h(ctx, "atleta1")).status_code == 404
    assert 1 not in [a["atleta_id"] for a in _alunos(ctx, 2)] and "Atleta Fixture Ana" not in str(_alunos(ctx, 2))  # na leitura seguinte
    j = c.get("/atletas/1/professores", headers=_h(ctx, "atleta1")).json()
    assert j["professores"] == [] and j["seu_professor"]["texto"] == "Tem um código do seu professor?" and j["seu_professor"]["quantidade"] == 0
    # reconectar e sempre com codigo novo; o antigo (usado) nao volta
    assert _aceita(ctx, 1, ctx["ana_codigo"]).json() == INVALIDO
    _, novo = _gera(ctx, 1)
    assert _aceita(ctx, 1, novo).status_code == 201
    assert [a["atleta_id"] for a in _alunos(ctx)] == [1]


def test_o_apelido_antigo_do_consentimento_desfaz(ctx):
    cid, cod = _gera(ctx, 1)
    assert _aceita(ctx, 4, cod).status_code == 201
    assert ctx["client"].delete("/atletas/4/professores/1/consentimento", headers=_h(ctx, "atleta4")).status_code == 204
    assert _sql(ctx, "select count(*) from vinculo_professor_atleta where atleta_id = 4") == [(0,)]


# ---------------------------------------------------------------------------------------------------------------------------------
# Exclusao da conta e o codigo que nunca vaza
# ---------------------------------------------------------------------------------------------------------------------------------

def _exclui(ctx, atleta):
    r = _roda(["-m", "worker.excluir_conta", "excluir", "--atleta", str(atleta), "--confirmar", str(atleta), "--registro",
               str(ctx["base"] / "exclusoes.jsonl")], ctx["env"])
    assert "convite: apagadas=" in r.stdout and "tentativa_convite: apagadas=" in r.stdout, r.stdout
    return r


def test_excluir_a_conta_apaga_os_convites_usados_e_as_tentativas(ctx):
    # a Davi so tem tentativas (e um convite aberto do professor que ela nunca usou); a Ana tem convites usados e eventos
    conta_davi = _sql(ctx, "select id from conta where atleta_id = 3")[0][0]
    assert _sql(ctx, "select count(*) from tentativa_convite where conta_id = :c", c=conta_davi)[0][0] > 0
    _exclui(ctx, 3)
    assert _sql(ctx, "select count(*) from tentativa_convite where conta_id = :c", c=conta_davi) == [(0,)]
    assert _sql(ctx, "select count(*) from conta where atleta_id = 3") == [(0,)]
    assert ctx["client"].post("/sessao", json={"email": "atleta3@exemplo.com", "senha": SENHA}).status_code in (401, 403, 404)
    usados = _sql(ctx, "select count(*) from convite where atleta_id = 1")[0][0]
    assert usados >= 2
    _exclui(ctx, 1)
    assert _sql(ctx, "select count(*) from convite where atleta_id = 1") == [(0,)]
    assert _sql(ctx, "select count(*) from consentimento_evento where atleta_id = 1") == [(0,)]
    assert _sql(ctx, "select count(*) from vinculo_professor_atleta where atleta_id = 1") == [(0,)]
    assert _sql(ctx, "select count(*) from tentativa_convite where conta_id in (select id from conta where atleta_id = 1)") == [(0,)]
    # o convite aberto do professor e o dado dos outros atletas ficam
    assert _sql(ctx, "select count(*) from convite where professor_id = 1 and atleta_id is null")[0][0] >= 1
    assert _sql(ctx, "select count(*) from atleta") == [(2,)]
    assert "Atleta Fixture Ana" not in str(_alunos(ctx)) and "Atleta Fixture Davi" not in str(_alunos(ctx))


def test_o_codigo_nunca_vai_a_log_caminho_query_nem_ao_banco_em_claro(ctx):
    codigos = set(ctx["codigos"]) | {"ZZZZ-ZZZZ"}
    assert len(ctx["codigos"]) >= 8
    cru = {c.replace("-", "") for c in codigos} | codigos | {c.lower() for c in codigos}
    log = "\n".join(ctx["log"].linhas)
    assert log  # o log estava ligado
    assert not [c for c in cru if c in log]
    assert not [c for c in cru if any(c in u for u in ctx["urls"])]
    assert ctx["urls"] and all("?" not in u or "codigo" not in u.split("?", 1)[1] for u in ctx["urls"])
    for tabela in ("convite", "tentativa_convite", "consentimento_evento", "vinculo_professor_atleta", "sessao"):
        dump = str(_sql(ctx, f"select * from {tabela}"))
        assert not [c for c in cru if c in dump], tabela
    from app.main import app

    for caminho, ops in app.openapi()["paths"].items():
        assert "codigo" not in caminho.lower(), caminho
        for op in ops.values():
            assert not [p for p in op.get("parameters", []) if p["in"] in ("path", "query") and "codigo" in p["name"]], caminho
