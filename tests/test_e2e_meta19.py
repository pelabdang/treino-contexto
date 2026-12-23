"""QA de ponta a ponta da Meta 19, o atleta vendo os resumos de semana e quinzena (issue #835; #821, #822, #824, #825, #774, #856, #875).

Segue `docs/produto/meta-19-como-rodar.md` (PR #882): migracoes (alembic, ate o head) -> `worker.carregar_professor` -> `worker.carregar_chat` (os atletas
`Chat A` e `Chat B`) -> contas pelo comando de verdade (`worker.conta criar`) -> `POST /sessao` de cada um -> convites e conexoes por codigo no `termo@2`
-> o atleta ANTES e DEPOIS de o professor escrever (`resumo_novo`, o "visto") -> o botao "Gerar feedback da IA" de periodo (provedor falso que GRAVA o
pedido) em todos os estados -> o "da IA" do aluno na tela do professor -> aluno desconectado, fora das 12 semanas, corpo ilegivel, papeis -> o `429`
(e, so no Postgres, a reserva de `uso_ia` com `FOR UPDATE` sob toques ao mesmo tempo) -> o `termo@2` -> exclusao da conta.

Um teste por item do criterio de pronto da Meta 19 (`docs/produto/roadmap.md`). A tela do app (o cartao no Inicio, Conta -> Resumos, a tela de um
resumo e a excecao do "visto" do cartao com botao) NAO e coberta aqui: e dos testes do app (`integracaoApiRealResumos`, `rotaResumos`) e da tela viva.
Por padrao num SQLite temporario; com `E2E_META19_DATABASE_URL` (um Postgres VAZIO, banco proprio: nunca o do dia a dia) roda no Postgres de verdade.
Sem data fixa: as semanas saem do dia em que se roda (o "hoje" e o do atleta, Sao Paulo). So dado sintetico; sem rede (guarda de socket no processo e nos
subprocessos). O Groq NAO e chamado (provedor falso, nenhuma chave no ambiente). Os testes seguem a ordem do arquivo e dividem o mesmo banco: a ordem importa.
"""

import json
import logging
import os
import re
import socket
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.orm import Session

RAIZ = Path(__file__).resolve().parents[1]
API = RAIZ / "services" / "api"
SENHA = "senha-sintetica-19"
TERMO = "termo@2"
DATA = r"\d\d/\d\d"  # dd/mm do dia em que se roda (sem data fixa)
MARCA_SEMANA = "MARCA-SEMANA-19 texto do professor (sintetico)."
MARCA_QUINZENA = "MARCA-QUINZENA-19 texto do professor (sintetico)."
OBS = "OBSERVACAO-SINTETICA-19"
MARCA_REPROVADA = "MARCA-REPROVADA-19"
MSG_INDISPONIVEL = "Ainda não foi possível gerar o feedback deste período. Tente de novo mais tarde."
MSG_SEM_PROVEDOR = "O feedback da IA não está ligado neste app."
CHAVES_IA = {"estado", "texto", "origem_texto", "rodape_texto", "mensagem", "motivo"}

if str(API) not in sys.path:
    sys.path.insert(0, str(API))

IDENTIDADE = """{
  "assessoria": "Assessoria Fixture Meta 19",
  "professores": [{"nome": "Carlos Fixture"}, {"nome": "Marina Fixture"}],
  "professor_do_piloto": "Carlos Fixture",
  "atletas": []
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
    """O `conftest.py` da raiz tira o login dos e2e das Metas 1 a 12. O escopo da ficha so vale COM a sessao de verdade."""
    from app.autenticacao import atleta_da_sessao, professor_da_sessao
    from app.main import app

    app.dependency_overrides.pop(atleta_da_sessao, None)
    app.dependency_overrides.pop(professor_da_sessao, None)
    yield


def _roda(args, env, cwd=API, entrada=None, ok=True):
    r = subprocess.run([sys.executable, *args], env=env, cwd=cwd, capture_output=True, text=True, input=entrada, encoding="utf-8")
    if ok:
        assert r.returncode == 0, f"{args}\nstdout: {r.stdout}\nstderr: {r.stderr}"
    return r


class _Log(logging.Handler):
    def __init__(self):
        super().__init__(logging.DEBUG)
        self.linhas: list[str] = []

    def emit(self, registro):
        self.linhas.append(registro.getMessage())


@pytest.fixture(scope="module")
def ctx(tmp_path_factory):
    from app.db.session import get_session
    from app.llm.camada import ProvedorFalso, Redator
    from app.main import app
    from app.rotas import feedback_ia

    class Gravador(ProvedorFalso):
        """O provedor falso que GRAVA cada pedido (sistema e usuario) tal como iria ao provedor de verdade. `fila` sao as proximas respostas, na ordem."""

        def __init__(self):
            super().__init__()
            self.pedidos: list[tuple[str, str]] = []
            self.fila: list[str] = []

        def completar(self, sistema, usuario, timeout_s):
            self.pedidos.append((sistema, usuario))
            if self.fila:
                return self.fila.pop(0)
            return super().completar(sistema, usuario, timeout_s)

    base = tmp_path_factory.mktemp("e2e_meta19")
    guarda = base / "guarda"
    guarda.mkdir()
    (guarda / "sitecustomize.py").write_text(GUARDA, encoding="utf-8")
    fx = base / "fx"
    fx.mkdir()
    (fx / "identidade.json").write_text(IDENTIDADE, encoding="utf-8")
    url = os.environ.get("E2E_META19_DATABASE_URL") or f"sqlite:///{base / 'treino.db'}"
    assert url.startswith(("sqlite:///", "postgresql+psycopg://"))
    assert ":5433/" not in url and ":8001" not in url and ":8082" not in url  # nunca o banco nem as portas do dia a dia
    env = {**os.environ, "DATABASE_URL": url, "PYTHONPATH": str(guarda), "LLM_PROVIDER": "falso", "PYTHONIOENCODING": "utf-8"}
    env.pop("VIRTUAL_ENV", None)
    for chave in ("GROQ_API_KEY", "LLM_MODEL"):
        env.pop(chave, None)  # nenhuma chave de provedor de verdade chega nem aos subprocessos
    r = subprocess.run(
        [sys.executable, "-c", "import socket; socket.create_connection(('example.com', 80), timeout=1)"],
        env=env, capture_output=True, text=True,
    )
    assert r.returncode != 0 and "conexao de rede" in r.stderr  # a guarda vale mesmo
    if url.startswith("postgresql"):  # o banco tem de estar VAZIO: a QA nunca roda em cima de dado de ninguem
        eng0 = create_engine(url)
        assert inspect(eng0).get_table_names() == [], "E2E_META19_DATABASE_URL tem de ser um banco vazio e proprio"
        eng0.dispose()
    _roda(["-m", "alembic", "upgrade", "head"], env)
    carga = _roda(["-m", "worker.carregar_professor", "--fixtures", str(fx)], env)
    assert "professores=2 atletas=0 vinculos=0" in carga.stdout, carga.stdout
    chat_ = _roda(["-m", "worker.carregar_chat"], env)
    assert "atletas=2 treinos=16" in chat_.stdout and "atleta_a=1  atleta_b=2" in chat_.stdout, chat_.stdout
    quem = {"professor1": ("professor", 1), "professor2": ("professor", 2), "atleta1": ("atleta", 1), "atleta2": ("atleta", 2)}
    for email, (papel, i) in quem.items():
        c = _roda(["-m", "worker.conta", "criar", "--email", f"{email}@exemplo.com", f"--{papel}", str(i), "--senha-stdin"], env, entrada=SENHA)
        assert "conta criada" in c.stdout
    eng = create_engine(url)
    provedor = Gravador()
    estado = {"configurado": True}

    def sessao():
        with Session(eng) as s:
            yield s

    def redator():
        # `configurado=False` e o `.env` sem chave: o `Redator` sem provedor (o mesmo que `criar_redator` monta), sem tocar em nada de fora
        return Redator(provedor if estado["configurado"] else None, "falso", "falso-1", timeout_s=5, limite_chamadas=3, intervalo_s=0.0)

    app.dependency_overrides[get_session] = sessao
    app.dependency_overrides[feedback_ia.get_redator] = redator
    log = _Log()
    raiz = logging.getLogger()
    nivel = raiz.level
    raiz.setLevel(logging.DEBUG)
    raiz.addHandler(log)
    hoje = datetime.now(ZoneInfo("America/Sao_Paulo")).date()  # o "hoje" do atleta (ADR 0003): o mesmo fuso das fixtures
    seg = hoje - timedelta(days=hoje.weekday() + 7)  # segunda da ultima semana fechada
    try:
        yield {"client": TestClient(app, raise_server_exceptions=False), "eng": eng, "provedor": provedor, "env": env, "tokens": {},
               "log": log, "base": base, "url": url, "estado": estado, "hoje": hoje, "seg": seg, "ant": seg - timedelta(7),
               "limite": seg - timedelta(77), "velha": seg - timedelta(84), "app": app}
    finally:
        raiz.removeHandler(log)
        raiz.setLevel(nivel)
        app.dependency_overrides.clear()
        eng.dispose()


# ---------------------------------------------------------------------------------------------------------------------------------
# Ajudantes
# ---------------------------------------------------------------------------------------------------------------------------------

CONTA = {"atleta1": 3, "atleta2": 4}  # o id da conta de cada atleta (a ordem do `worker.conta criar`: professor1, professor2, atleta1, atleta2; conferido no 1o teste)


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


def _req(ctx, metodo, rota, quem, **k):
    return getattr(ctx["client"], metodo)(rota, headers=_h(ctx, quem), **k)


def _sem_cache(r):
    assert r.headers["cache-control"] == "no-store", (r.status_code, r.headers)
    return r


def _lista(ctx, n=1):
    return _sem_cache(_req(ctx, "get", f"/atletas/{n}/resumos", f"atleta{n}"))


def _um(ctx, escopo, inicio, n=1, quem=None):
    return _sem_cache(_req(ctx, "get", f"/atletas/{n}/resumos/{escopo}/{inicio}", quem or f"atleta{n}"))


def _visto(ctx, escopo, inicio, n=1, quem=None, **k):
    return _sem_cache(_req(ctx, "put", f"/atletas/{n}/resumos/{escopo}/{inicio}/visto", quem or f"atleta{n}", **k))


def _ia(ctx, escopo, inicio, n=1, quem=None, **extra):
    corpo = {"escopo": escopo, **({} if inicio is None else {"periodo_inicio": str(inicio)}), **extra}
    return _sem_cache(_req(ctx, "post", f"/atletas/{n}/feedback-ia", quem or f"atleta{n}", json=corpo))


def _tela(ctx, escopo="semana", inicio=None, aluno=1, quem="professor1", prof=1):
    q = f"escopo={escopo}" + (f"&periodo_inicio={inicio}" if inicio else "")
    return _req(ctx, "get", f"/professores/{prof}/alunos/{aluno}/feedbacks?{q}", quem)


def _envia(ctx, texto, escopo="semana", inicio=None, aluno=1, quem="professor1", prof=1, **extra):
    corpo = {"escopo": escopo, "texto": texto, **({} if inicio is None else {"periodo_inicio": str(inicio)}), **extra}
    return _req(ctx, "put", f"/professores/{prof}/alunos/{aluno}/feedbacks", quem, json=corpo)


def _apaga(ctx, escopo="semana", inicio=None, aluno=1, quem="professor1", prof=1):
    q = f"escopo={escopo}" + (f"&periodo_inicio={inicio}" if inicio else "")
    return _req(ctx, "delete", f"/professores/{prof}/alunos/{aluno}/feedbacks?{q}", quem)


def _conecta(ctx, atleta, etiqueta):
    r = _req(ctx, "post", "/professores/1/convites", "professor1", json={"etiqueta": etiqueta})
    assert r.status_code == 201, r.text
    cod = r.json()["codigo"]
    c = _req(ctx, "post", f"/atletas/{atleta}/convites/consulta", f"atleta{atleta}", json={"codigo": cod})
    assert c.status_code == 200 and c.json()["professor"]["nome"] == "Carlos Fixture" and c.json()["termo"]["versao"] == TERMO, c.text
    a = _req(ctx, "post", f"/atletas/{atleta}/conexoes", f"atleta{atleta}", json={"codigo": cod, "termo_versao": TERMO})
    assert a.status_code == 201 and a.json()["professor_id"] == 1, a.text
    return a.json()


def _uso(ctx, quem="atleta1", tipo="feedback_ia"):
    return _sql(ctx, "select count(*) from uso_ia where tipo = :t and conta_id = :c", t=tipo, c=CONTA[quem])[0][0]


def _linhas_ia(ctx, n=1):
    return _sql(ctx, "select escopo, periodo_inicio, estado, tentativas, motivo, texto from feedback_ia_periodo where atleta_id = :a order by escopo, periodo_inicio", a=n)


def _linha_ia(ctx, escopo, inicio, n=1):
    achadas = [x for x in _linhas_ia(ctx, n) if x[0] == escopo and str(x[1])[:10] == str(inicio)]
    return achadas[0] if achadas else None


def _erro(r):
    return r.json()["detail"][0]["type"]


def _ia_do_json(r):
    return r.json()["feedback_ia"]


def _item(escopo, inicio, do_professor):
    return {"escopo": escopo, "periodo_inicio": str(inicio), "do_professor": do_professor}


def _sem_texto(itens):
    return [{k: v for k, v in i.items() if k != "periodo_texto"} for i in itens]


def _dm(d):
    return d.strftime("%d/%m")


def _ids_da_semana(ctx, inicio, atleta=1):
    """Os treinos do atleta na semana que comeca em `inicio` (data local, ADR 0003)."""
    from app.db.models import Atividade

    with Session(ctx["eng"]) as s:
        ids = []
        for a in s.scalars(select(Atividade).where(Atividade.atleta_id == atleta)):
            local = (a.inicio + timedelta(minutes=a.fuso_min if a.fuso_min is not None else -180)).date()
            if inicio <= local <= inicio + timedelta(6):
                ids.append(a.id)
        return ids


def _dor(ctx, inicio, valor, atleta=1):
    """Liga (ou desliga) a dor no primeiro treino da semana. A tabela exige `nada_a_relatar` falso para haver dor: o valor de antes e guardado e volta ao desligar."""
    ids = _ids_da_semana(ctx, inicio, atleta)
    assert ids, "a semana precisa de treino (as fixtures do chat deixam sempre treino na ultima semana fechada)"
    alvo = ids[0]
    if valor:
        (nada,), = _sql(ctx, "select nada_a_relatar from checkin_treino where atividade_id = :i", i=alvo)
        ctx.setdefault("dor_antes", {})[alvo] = nada
        _sql(ctx, "update checkin_treino set dor = :v, nada_a_relatar = :f where atividade_id = :i", v=True, f=False, i=alvo)
    else:
        for i, nada in list(ctx.get("dor_antes", {}).items()):
            _sql(ctx, "update checkin_treino set dor = :v, nada_a_relatar = :n where atividade_id = :i", v=False, n=bool(nada), i=i)
        ctx["dor_antes"] = {}
    return [alvo]


def _livre(ctx, escopo, n=1):
    """A semana ou quinzena mais recente do atleta que tem treino (o GET dela da 200) e ainda nao tem linha de `feedback_ia_periodo`."""
    livres = _livres(ctx, escopo, n)
    assert livres, f"sem {escopo} livre com treino para o atleta {n}"
    return livres[0]


def _livres(ctx, escopo, n=1):
    saida = []
    usadas = {(x[0], str(x[1])[:10]) for x in _linhas_ia(ctx, n)}
    for k in range(0, 12 if escopo == "semana" else 11):
        inicio = (ctx["seg"] if escopo == "semana" else ctx["ant"]) - timedelta(7 * k)
        if (escopo, str(inicio)) not in usadas and _um(ctx, escopo, inicio, n).status_code == 200:
            saida.append(inicio)
    return saida


def _pacote(ctx, escopo, inicio, atleta=1):
    from app.servicos.fatos_periodo_banco import fatos_do_periodo

    with Session(ctx["eng"]) as s:
        return fatos_do_periodo(s, atleta, escopo, inicio)


def _zera_uso(ctx):
    _sql(ctx, "delete from uso_ia")  # a hora corrida zeraria sozinha; o banco e so da rodada


# ---------------------------------------------------------------------------------------------------------------------------------
# Passos 1 a 4: banco, carga, contas, sessao, conexao no termo@2
# ---------------------------------------------------------------------------------------------------------------------------------

def test_banco_na_0024_e_a_carga_do_guia(ctx):
    (versao,), = _sql(ctx, "select version_num from alembic_version")
    assert versao >= "0024"  # sem migracao nova na Meta 19: a 0023 ja trazia `feedback_ia_periodo`, `resumo_visto` e `feedback_professor`
    assert {"feedback_professor", "feedback_ia_periodo", "resumo_visto", "uso_ia"} <= set(inspect(ctx["eng"]).get_table_names())
    assert [n for (n,) in _sql(ctx, "select nome from atleta order by id")] == ["Atleta Fixture Chat A", "Atleta Fixture Chat B"]
    assert _sql(ctx, "select count(*) from atividade where atleta_id = 1") == [(11,)]
    assert _sql(ctx, "select count(*) from atividade where atleta_id = 2") == [(5,)]
    assert all(e.endswith("@exemplo.com") for (e,) in _sql(ctx, "select email from conta"))  # so dado sintetico
    assert [e for (e,) in _sql(ctx, "select email from conta order by id")] == [f"{q}@exemplo.com" for q in ("professor1", "professor2", "atleta1", "atleta2")]
    assert {e: i for i, e in _sql(ctx, "select id, email from conta")}["atleta1@exemplo.com"] == CONTA["atleta1"]
    assert {e: i for i, e in _sql(ctx, "select id, email from conta")}["atleta2@exemplo.com"] == CONTA["atleta2"]
    assert ctx["provedor"].pedidos == []
    # o provedor e o falso: nenhuma chave de provedor de verdade no ambiente do teste nem dos comandos
    assert "GROQ_API_KEY" not in ctx["env"] and ctx["env"]["LLM_PROVIDER"] == "falso"


def test_toda_rota_do_atleta_exige_sessao_e_os_erros_vem_sem_cache(ctx):
    c = ctx["client"]
    seg = ctx["seg"]
    for metodo, rota, corpo in (
        ("get", "/atletas/1/resumos", None), ("get", f"/atletas/1/resumos/semana/{seg}", None), ("put", f"/atletas/1/resumos/semana/{seg}/visto", None),
        ("post", "/atletas/1/feedback-ia", {"escopo": "semana", "periodo_inicio": str(seg)}),
    ):
        r = getattr(c, metodo)(rota, **({"json": corpo} if corpo is not None else {}))
        assert r.status_code == 401 and r.headers["cache-control"] == "no-store", (metodo, rota, r.status_code)
    c.cookies.clear()


def test_os_dois_atletas_se_conectam_ao_carlos_no_termo_2(ctx):
    for atleta, etiqueta in ((1, "Chat A"), (2, "Chat B")):
        assert _conecta(ctx, atleta, etiqueta)["termo_versao"] == TERMO
    assert _sql(ctx, "select distinct termo_versao from vinculo_professor_atleta") == [(TERMO,)]
    assert [a["atleta_id"] for a in _req(ctx, "get", "/professores/1/alunos", "professor1").json()] == [1, 2]


# ---------------------------------------------------------------------------------------------------------------------------------
# Passo 6: o atleta ANTES de o professor escrever (condicao 2 do `resumo_novo`) e o GET que nao grava nada
# ---------------------------------------------------------------------------------------------------------------------------------

def test_antes_do_professor_escrever_o_resumo_novo_e_a_ultima_semana_fechada_com_treino(ctx):
    seg = ctx["seg"]
    antes = (len(ctx["provedor"].pedidos), _sql(ctx, "select count(*) from resumo_visto"), _sql(ctx, "select count(*) from feedback_ia_periodo"), _sql(ctx, "select count(*) from uso_ia"))
    r = _lista(ctx)
    assert r.status_code == 200
    j = r.json()
    assert j["itens"] == []  # ninguem escreveu e o atleta nao pediu a IA
    assert j["resumo_novo"] == {"escopo": "semana", "periodo_inicio": str(seg), "periodo_texto": f"Semana de {_dm(seg)} a {_dm(seg + timedelta(6))}", "do_professor": False}
    u = _um(ctx, "semana", seg)
    assert u.status_code == 200
    assert u.json() == {"escopo": "semana", "periodo_inicio": str(seg), "periodo_texto": j["resumo_novo"]["periodo_texto"], "sem_treinos_texto": None,
                        "feedback_professor": [], "feedback_ia": {"estado": "nao_pedido", "texto": None, "origem_texto": None, "rodape_texto": None, "mensagem": None, "motivo": None}}
    assert _um(ctx, "quinzena", ctx["ant"]).json()["feedback_ia"]["estado"] == "nao_pedido"
    # o GET nao grava nada (nem o "visto"), nao gasta o contador e nao chama o provedor
    depois = (len(ctx["provedor"].pedidos), _sql(ctx, "select count(*) from resumo_visto"), _sql(ctx, "select count(*) from feedback_ia_periodo"), _sql(ctx, "select count(*) from uso_ia"))
    assert depois == antes and antes[1:] == ([(0,)], [(0,)], [(0,)])
    # o atleta le so o proprio id: o 404 uniforme (e nada do atleta 1 chega ao atleta 2)
    for url in ("/atletas/2/resumos", f"/atletas/2/resumos/semana/{seg}"):
        r = _req(ctx, "get", url, "atleta1")
        assert r.status_code == 404 and r.headers["cache-control"] == "no-store"
    assert _req(ctx, "get", "/atletas/1/resumos", "atleta2").status_code == 404


# ---------------------------------------------------------------------------------------------------------------------------------
# Passo 5 e 7: o professor escreve semana e quinzena e o atleta ve; `resumo_novo` e o "visto"
# ---------------------------------------------------------------------------------------------------------------------------------

def test_o_professor_escreve_semana_e_quinzena_e_o_atleta_ve_os_dois_resumos(ctx):
    seg, ant = ctx["seg"], ctx["ant"]
    s = _envia(ctx, MARCA_SEMANA, inicio=seg)
    assert s.status_code == 200 and s.json()["origem_texto"] == "professor" and s.json()["enviado_texto"] == f"Você enviou este feedback em {_dm(ctx['hoje'])}."
    assert s.json()["editado_texto"] is None and s.json()["autor_texto"] == f"Carlos Fixture · {_dm(ctx['hoje'])}"
    j = _lista(ctx).json()
    assert _sem_texto(j["itens"]) == [_item("semana", seg, True)] and j["resumo_novo"]["do_professor"] is True and j["resumo_novo"]["periodo_inicio"] == str(seg)
    assert "Carlos" not in json.dumps(j) and MARCA_SEMANA not in json.dumps(j)  # a lista nao traz o nome do professor nem o texto
    um = _um(ctx, "semana", seg).json()
    (f,) = um["feedback_professor"]
    assert f["texto"] == MARCA_SEMANA and f["origem_texto"] == "professor" and f["autor_texto"] == f"Carlos Fixture · {_dm(ctx['hoje'])}"
    assert f["editado_texto"] is None and f["enviado_texto"] is None  # "Você enviou..." e so do professor autor
    assert um["feedback_ia"]["estado"] == "nao_pedido"
    # quinzena: dois itens, a quinzena ANTES da semana (no empate de fim) e e ela o `resumo_novo`
    assert _envia(ctx, MARCA_QUINZENA, "quinzena", ant).status_code == 200
    j = _lista(ctx).json()
    assert _sem_texto(j["itens"]) == [_item("quinzena", ant, True), _item("semana", seg, True)]
    assert j["itens"][0]["periodo_texto"] == f"Quinzena de {_dm(ant)} a {_dm(seg + timedelta(6))}"
    assert j["resumo_novo"]["escopo"] == "quinzena" and j["resumo_novo"]["periodo_inicio"] == str(ant)
    q = _um(ctx, "quinzena", ant).json()
    assert [x["texto"] for x in q["feedback_professor"]] == [MARCA_QUINZENA] and q["periodo_texto"] == j["itens"][0]["periodo_texto"]
    assert q["sem_treinos_texto"] is None


def test_visto_aposentando_o_resumo_novo_e_a_edicao_do_professor_o_traz_de_volta(ctx):
    seg, ant = ctx["seg"], ctx["ant"]
    r = _visto(ctx, "quinzena", ant)
    assert r.status_code == 204 and r.content == b""
    j = _lista(ctx).json()
    assert j["resumo_novo"]["escopo"] == "semana"  # sobrou a semana, ainda nao vista
    assert len(j["itens"]) == 2  # o "visto" nao tira o item da lista
    assert _visto(ctx, "semana", seg).status_code == 204
    assert _lista(ctx).json()["resumo_novo"] is None
    assert _visto(ctx, "semana", seg).status_code == 204  # duas vezes: uma linha so
    assert _sql(ctx, "select count(*) from resumo_visto where atleta_id = 1") == [(2,)]
    # o professor edita (depois de 1 s: o "visto" compara com o instante da edicao): o resumo volta a ser novo
    time.sleep(1.1)
    e = _envia(ctx, MARCA_SEMANA.replace("texto do professor", "texto editado"), inicio=seg)
    assert e.status_code == 200 and re.fullmatch(r"editado em " + DATA, e.json()["editado_texto"])
    j = _lista(ctx).json()
    assert j["resumo_novo"]["escopo"] == "semana" and j["resumo_novo"]["periodo_inicio"] == str(seg) and j["resumo_novo"]["do_professor"] is True
    (f,) = _um(ctx, "semana", seg).json()["feedback_professor"]
    assert re.fullmatch(r"editado em " + DATA, f["editado_texto"]) and "texto editado" in f["texto"] and f["enviado_texto"] is None
    # o GET nao grava o "visto": so o PUT
    assert _lista(ctx).json()["resumo_novo"] is not None
    assert _visto(ctx, "semana", seg).status_code == 204 and _lista(ctx).json()["resumo_novo"] is None
    # editar so a quinzena nao traz a semana de volta
    time.sleep(1.1)
    assert _envia(ctx, MARCA_QUINZENA.replace("texto do professor", "texto editado"), "quinzena", ant).status_code == 200
    j = _lista(ctx).json()
    assert j["resumo_novo"]["escopo"] == "quinzena" and j["resumo_novo"]["periodo_inicio"] == str(ant)
    assert _visto(ctx, "quinzena", ant).status_code == 204 and _lista(ctx).json()["resumo_novo"] is None
    assert _sql(ctx, "select count(*) from resumo_visto where atleta_id = 2") == [(0,)]  # o "visto" de um nunca grava no outro


def test_o_atleta_sem_texto_do_professor_tem_o_cartao_com_botao_e_pedir_a_ia_poe_o_periodo_na_lista(ctx):
    seg, ant = ctx["seg"], ctx["ant"]
    j = _lista(ctx, 2).json()
    assert j["itens"] == [] and j["resumo_novo"]["escopo"] == "semana" and j["resumo_novo"]["periodo_inicio"] == str(seg) and j["resumo_novo"]["do_professor"] is False
    r = _ia(ctx, "semana", seg, 2)
    assert r.status_code == 200 and r.json()["estado"] == "pronto" and r.json()["origem_texto"] == "ia"
    j = _lista(ctx, 2).json()
    assert _sem_texto(j["itens"]) == [_item("semana", seg, False)]  # pedir a IA poe o periodo na lista
    assert _visto(ctx, "semana", seg, 2).status_code == 204
    assert _lista(ctx, 2).json()["resumo_novo"] is None
    # depois o Carlos escreve a quinzena do atleta 2: vira o `resumo_novo` (condicao 1) e fica sem ver para o teste da desconexao
    assert _envia(ctx, "MARCA-QUINZENA-ATLETA2-19 texto do professor (sintetico).", "quinzena", ant, aluno=2).status_code == 200
    j = _lista(ctx, 2).json()
    assert j["resumo_novo"]["escopo"] == "quinzena" and j["resumo_novo"]["do_professor"] is True
    assert _sem_texto(j["itens"]) == [_item("quinzena", ant, True), _item("semana", seg, False)]
    assert _um(ctx, "quinzena", ant, 2).json()["feedback_ia"]["estado"] == "nao_pedido"  # o texto da IA do atleta 1 nao vaza para o 2


# ---------------------------------------------------------------------------------------------------------------------------------
# Passo 9: o botao "Gerar feedback da IA" de periodo e o que vai ao provedor
# ---------------------------------------------------------------------------------------------------------------------------------

def _confere_recuperacao(fatos, escopo):
    """O bloco `recuperacao` do pedido: so estado, `n`, total e `*_texto` (lista fechada); a quinzena tem 14 noites, a semana 7."""
    bloco = fatos["recuperacao"]
    assert list(fatos)[-1] == "recuperacao" and bloco["estado"] in ("ok", "poucas_noites", "sem_dado")
    assert bloco["medidas"], "o teste semeia noites: o bloco nao e sem_dado"
    for medida in bloco["medidas"]:
        assert set(medida) <= {"medida", "estado", "n", "total", "valor_texto", "normal_texto", "diferenca_texto"}, medida
        assert medida["total"] == (14 if escopo == "quinzena" else 7) and 0 < medida["n"] <= medida["total"]


def test_o_pedido_de_periodo_nao_leva_datas_observacao_sono_vfc_fc_de_repouso_nem_texto_de_professor(ctx):
    from app.db.models import RecuperacaoDia
    from app.llm import limites_feedback as lim
    from app.llm import prompt_periodo

    seg, ant = ctx["seg"], ctx["ant"]
    agora = datetime.now(UTC)
    # dado de saude que existe no banco do atleta 1 e NAO pode ir: a observacao livre do check-in, sono, VFC e FC de repouso; e o texto do professor (acima)
    # (so nos check-ins que ja tem `nada_a_relatar` falso: a restricao da tabela exige isso para haver texto, e mexer nele mudaria o pacote)
    assert _sql(ctx, "update checkin_treino set texto = :t where nada_a_relatar = :f and atividade_id in (select id from atividade where atleta_id = 1)", t=OBS, f=False) == []
    assert _sql(ctx, "select count(*) from checkin_treino where texto = :t", t=OBS)[0][0] >= 1
    with Session(ctx["eng"]) as s:
        for d in range(-1, 14):
            s.add(RecuperacaoDia(atleta_id=1, origem="garmin_connect", noite=seg + timedelta(days=d), sono_s=29117 + d, vfc_ms=73.37,
                                 fc_repouso_bpm=48, versao_leitura="recuperacao@1", importado_em=agora))
        s.commit()
    assert MARCA_SEMANA.split()[0] not in " ".join(x[1] for x in ctx["provedor"].pedidos)  # (o atleta 2 ja pediu antes: nada do professor foi junto)
    for escopo, inicio in (("semana", seg), ("quinzena", ant)):
        n = len(ctx["provedor"].pedidos)
        uso = _uso(ctx)
        r = _ia(ctx, escopo, inicio)
        assert r.status_code == 200 and r.json()["estado"] == "pronto", r.text
        assert len(ctx["provedor"].pedidos) == n + 1 and _uso(ctx) == uso + 1
        sistema, usuario = ctx["provedor"].pedidos[-1]
        assert sistema == prompt_periodo.TEXTO and prompt_periodo.VERSAO == "feedback_periodo_prompt@2"
        corpo = json.loads(usuario)
        assert set(corpo) == {"fatos"} and corpo["fatos"] == _pacote(ctx, escopo, inicio)  # o pacote da camada, sem exemplos, sem mais nada
        assert corpo["fatos"]["versao"] == "fatos_periodo@2" and corpo["fatos"]["periodo"]["escopo"] == escopo
        _confere_recuperacao(corpo["fatos"], escopo)  # #895: a recuperacao vai ao pedido, de lista fechada de campos
        assert len(sistema) + len(usuario) <= lim.PEDIDO_MAX_CARACTERES and len(json.dumps(corpo["fatos"], separators=(",", ":"))) <= lim.PACOTE_MAX_CARACTERES
        tudo = sistema + usuario
        assert OBS not in tudo and "MARCA-" not in tudo and "texto do professor" not in tudo and "exemplos" not in usuario  # sem observacao, sem professor, sem exemplos
        assert not re.search(r"29\d{3}|73[.,]37|sono_s|vfc_ms|fc_repouso_bpm|variabilidade|frequ[eê]ncia|mediana|desvio|\"z\"|noite", usuario, re.I), re.findall(r"29\d{3}|73[.,]37", usuario)
        assert not re.search(r"\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}(?!\d)|\d{1,2}/\d{2}/\d{2,4}", usuario)  # nenhuma data
        assert not re.search(r"Fixture|Carlos|Marina|Chat A|Chat B|exemplo\.com|atleta_id|atividade_id|conta_id|professor_id|periodo_inicio", usuario)
        assert not re.search(r"\b(seg|ter|qua|qui|sex|s[aá]b|dom)\b,|janeiro|fevereiro|mar[cç]o|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro", usuario, re.I)
    ctx["pedido_semana"], ctx["pedido_quinzena"] = ctx["provedor"].pedidos[-2], ctx["provedor"].pedidos[-1]
    _sql(ctx, "update checkin_treino set texto = null")  # nao deixa a marca no banco dos testes seguintes


def test_primeiro_pedido_pronto_marcado_da_ia_e_o_guardado_em_dia_nao_gasta_o_contador(ctx):
    seg, ant = ctx["seg"], ctx["ant"]
    ext = ctx["provedor"].TEXTO_BOM
    for escopo, inicio in (("semana", seg), ("quinzena", ant)):
        um = _um(ctx, escopo, inicio).json()["feedback_ia"]
        assert um["estado"] == "pronto" and um["texto"] == ext and um["origem_texto"] == "ia" and set(um) == CHAVES_IA  # o GET traz o mesmo `feedback_ia`
        assert "Texto de teste" in um["rodape_texto"] and um["mensagem"] is None and um["motivo"] is None
    assert _uso(ctx) == 2 and _linha_ia(ctx, "semana", seg)[2:5] == ("pronto", 1, None)
    n = len(ctx["provedor"].pedidos)
    for escopo, inicio in (("semana", seg), ("quinzena", ant)):  # de novo, mesmo texto: sem provedor, sem contador
        r = _ia(ctx, escopo, inicio)
        assert r.status_code == 200 and r.json()["estado"] == "pronto" and r.json()["texto"] == ext and r.json()["origem_texto"] == "ia"
    assert len(ctx["provedor"].pedidos) == n and _uso(ctx) == 2
    assert _um(ctx, "semana", seg).json()["feedback_ia"]["estado"] == "pronto" and len(ctx["provedor"].pedidos) == n  # o GET nunca chama o provedor
    # o texto do professor segue em cima, e o da IA marcado como tal embaixo
    (f,) = _um(ctx, "semana", seg).json()["feedback_professor"]
    assert f["origem_texto"] == "professor"
    # a lista traz o periodo uma vez so (pedir a IA de um periodo que ja tem texto do professor nao duplica)
    assert [(i["escopo"], i["periodo_inicio"]) for i in _lista(ctx).json()["itens"]] == [("quinzena", str(ant)), ("semana", str(seg))]
    assert _sql(ctx, "select count(*) from feedback_ia_periodo where exibido_em is null") == [(0,)]  # o atleta recebeu o texto: `exibido_em` gravado


def test_o_professor_ve_o_da_ia_que_o_aluno_pediu_marcado_da_ia_e_sem_dizer_quando(ctx):
    seg, ant = ctx["seg"], ctx["ant"]
    for escopo, inicio in (("semana", seg), ("quinzena", ant)):
        r = _tela(ctx, escopo, inicio)
        assert r.status_code == 200
        ia = r.json()["feedback_ia"]
        assert ia["estado"] == "pronto" and ia["origem_texto"] == "ia" and ia["texto"] == ctx["provedor"].TEXTO_BOM and "Texto de teste" in ia["rodape_texto"]
        assert set(ia) == CHAVES_IA and not re.search(r"\d{4}-\d{2}-\d{2}|pediu|gerado_em", json.dumps(ia))  # sem dizer quando o aluno pediu
        assert [f["origem_texto"] for f in r.json()["feedback_professor"]] == ["professor"]  # o dele continua separado do "da IA"
    # um periodo que o aluno nao pediu: o professor nao ve nada da IA
    outra = _livre(ctx, "semana")
    assert _tela(ctx, "semana", outra).json()["feedback_ia"] is None or _tela(ctx, "semana", outra).json()["feedback_ia"]["estado"] == "nao_pedido"


def test_pacote_do_periodo_muda_vira_desatualizado_e_o_professor_deixa_de_ver_o_texto_antigo(ctx):
    seg, ant = ctx["seg"], ctx["ant"]
    antigo = ctx["provedor"].TEXTO_BOM
    ids = _dor(ctx, seg, True)  # o pacote do periodo muda: agora tem dor
    try:
        d = _um(ctx, "semana", seg).json()["feedback_ia"]
        assert d["estado"] == "desatualizado" and d["texto"] is None and d["origem_texto"] is None and d["rodape_texto"] is None  # sem o texto antigo
        assert _um(ctx, "quinzena", ant).json()["feedback_ia"]["estado"] == "desatualizado"  # a quinzena contem a semana
        assert _tela(ctx, "semana", seg).json()["feedback_ia"] is None  # o professor so ve texto em dia
        assert [(i["escopo"], i["periodo_inicio"]) for i in _lista(ctx).json()["itens"]] == [("quinzena", str(ant)), ("semana", str(seg))]  # a lista segue igual
        assert _visto(ctx, "semana", seg).status_code == 204  # e o "visto" tambem
        # texto reprovado: com dor marcada o texto da IA tem de trazer a frase da dor; o do provedor falso nao traz
        ctx["provedor"].texto = f"{MARCA_REPROVADA} texto sem a frase da dor.\nEsta linha foi escrita só para os testes.\nNenhum dado real é usado aqui."
        n, uso = len(ctx["provedor"].pedidos), _uso(ctx)
        r = _ia(ctx, "semana", seg)
        assert r.status_code == 200
        assert r.json() == {"estado": "indisponivel", "texto": None, "origem_texto": None, "rodape_texto": None, "mensagem": MSG_INDISPONIVEL, "motivo": "texto_reprovado"}
        assert MARCA_REPROVADA not in r.text  # texto reprovado nao chega ao app
        assert len(ctx["provedor"].pedidos) == n + 2 and _uso(ctx) == uso + 1  # uma nova tentativa, e o toque gasta 1 so
        primeiro, segundo = (json.loads(p[1]) for p in ctx["provedor"].pedidos[n:])
        assert set(primeiro) == {"fatos"} and set(segundo) == {"fatos", "reprovado_antes_por"}  # a nova tentativa leva so os codigos
        assert segundo["reprovado_antes_por"] and all(re.fullmatch(r"[a-z_]+", c) for c in segundo["reprovado_antes_por"])
        assert primeiro["fatos"]["checkins"]["atalhos"]["dor"] == 1 and MARCA_REPROVADA not in ctx["provedor"].pedidos[-1][1]
        linha = _linha_ia(ctx, "semana", seg)  # o `pronto` antigo nao e apagado e o reprovado nao vai ao banco
        assert linha[2:5] == ("pronto", 1, None) and linha[5] == antigo
        assert MARCA_REPROVADA not in json.dumps(_sql(ctx, "select * from feedback_ia_periodo"), default=str)
        assert _um(ctx, "semana", seg).json()["feedback_ia"]["estado"] == "desatualizado" and _tela(ctx, "semana", seg).json()["feedback_ia"] is None
        # com a frase da dor no texto (e o resto em ordem) o toque novo aprova e troca o texto
        frase = f"Você registrou dor em {len(ids)} treino." if len(ids) == 1 else f"Você registrou dor em {len(ids)} treinos."
        ctx["provedor"].texto = f"{frase}\n{antigo}"
        r = _ia(ctx, "semana", seg)
        assert r.status_code == 200 and r.json()["estado"] == "pronto" and r.json()["texto"].startswith(frase), r.text
        assert _um(ctx, "semana", seg).json()["feedback_ia"]["texto"].startswith("Você registrou dor")
        assert _tela(ctx, "semana", seg).json()["feedback_ia"]["estado"] == "pronto"
    finally:
        ctx["provedor"].texto = None
        _dor(ctx, seg, False)
    # a dor saiu: o pacote voltou ao de antes, mas o texto guardado era do pacote COM dor: desatualizado de novo, e o toque refaz
    assert _um(ctx, "semana", seg).json()["feedback_ia"]["estado"] == "desatualizado"
    assert _ia(ctx, "semana", seg).json()["estado"] == "pronto"
    assert _um(ctx, "semana", seg).json()["feedback_ia"]["texto"] == antigo
    assert _um(ctx, "quinzena", ant).json()["feedback_ia"]["estado"] == "pronto"  # a quinzena, que tinha o pronto de antes, voltou a ficar em dia sozinha


def test_nova_tentativa_so_com_os_codigos_aprova_e_duas_reprovacoes_nao_gravam_texto(ctx):
    prov = ctx["provedor"]
    ruim = prov.TEXTO_RUIM
    s1 = _livre(ctx, "semana")
    prov.fila = [ruim, prov.TEXTO_BOM]
    n, uso = len(prov.pedidos), _uso(ctx)
    r = _ia(ctx, "semana", s1)
    assert r.status_code == 200 and r.json()["estado"] == "pronto" and r.json()["texto"] == prov.TEXTO_BOM
    assert len(prov.pedidos) == n + 2 and _uso(ctx) == uso + 1
    assert set(json.loads(prov.pedidos[n][1])) == {"fatos"} and set(json.loads(prov.pedidos[n + 1][1])) == {"fatos", "reprovado_antes_por"}
    assert "99 km" not in prov.pedidos[n + 1][1] and "Voce" not in prov.pedidos[n + 1][1]  # os codigos, nunca o texto reprovado
    assert _linha_ia(ctx, "semana", s1)[2:5] == ("pronto", 2, None)  # duas chamadas ao provedor
    # duas reprovacoes seguidas: `sem_feedback`, sem texto no banco, o app nao recebe nada e o GET volta a "nao pedido"
    s2 = _livre(ctx, "semana")
    prov.fila = [ruim, ruim]
    r = _ia(ctx, "semana", s2)
    assert r.json() == {"estado": "indisponivel", "texto": None, "origem_texto": None, "rodape_texto": None, "mensagem": MSG_INDISPONIVEL, "motivo": "texto_reprovado"}
    assert "99 km" not in r.text and _linha_ia(ctx, "semana", s2)[2:6] == ("sem_feedback", 2, "texto_reprovado", None)
    assert _um(ctx, "semana", s2).json()["feedback_ia"]["estado"] == "nao_pedido"
    assert str(s2) in [i["periodo_inicio"] for i in _lista(ctx).json()["itens"]]  # o periodo pedido entra na lista mesmo sem texto
    # o toque seguinte, com o provedor bom, troca a linha `sem_feedback` por um `pronto`
    assert _ia(ctx, "semana", s2).json()["estado"] == "pronto" and _linha_ia(ctx, "semana", s2)[2:5] == ("pronto", 1, None)


def test_estados_do_botao_sem_provedor_erro_e_tempo_esgotado(ctx):
    prov = ctx["provedor"]
    _zera_uso(ctx)
    novos = _livres(ctx, "quinzena")
    assert len(novos) >= 3
    # sem provedor (o `.env` sem chave): nao gasta, nao chama, fica `sem_feedback` com tentativas 0 e entra na lista
    ctx["estado"]["configurado"] = False
    try:
        n = len(prov.pedidos)
        r = _ia(ctx, "quinzena", novos[0])
        assert r.json() == {"estado": "indisponivel", "texto": None, "origem_texto": None, "rodape_texto": None, "mensagem": MSG_SEM_PROVEDOR, "motivo": "provedor_nao_configurado"}
        assert len(prov.pedidos) == n and _uso(ctx) == 0
        assert _linha_ia(ctx, "quinzena", novos[0])[2:6] == ("sem_feedback", 0, "provedor_nao_configurado", None)
    finally:
        ctx["estado"]["configurado"] = True
    assert str(novos[0]) in [i["periodo_inicio"] for i in _lista(ctx).json()["itens"]]
    assert _um(ctx, "quinzena", novos[0]).json()["feedback_ia"]["estado"] == "nao_pedido"
    assert _ia(ctx, "quinzena", novos[0]).json()["estado"] == "pronto" and _uso(ctx) == 1  # a volta do provedor troca a linha por um `pronto`
    # o provedor falha: erro e tempo, cada um com o seu codigo, nada de texto, gasta 1 (a chamada foi feita)
    for modo, motivo in (("erro", "provedor_erro"), ("tempo", "provedor_tempo_limite")):
        prov.modo = modo
        try:
            inicio = novos[1 if modo == "erro" else 2]
            uso = _uso(ctx)
            r = _ia(ctx, "quinzena", inicio)
            assert r.json() == {"estado": "indisponivel", "texto": None, "origem_texto": None, "rodape_texto": None, "mensagem": MSG_INDISPONIVEL, "motivo": motivo}
            assert _uso(ctx) == uso + 1 and _linha_ia(ctx, "quinzena", inicio)[2:6] == ("sem_feedback", 1, motivo, None)  # falha do provedor nao repete
        finally:
            prov.modo = "bom"
        assert _um(ctx, "quinzena", inicio).json()["feedback_ia"]["estado"] == "nao_pedido"
    # um `pronto` que ja existe nao e apagado por uma falha (so o desatualizado: a dor muda o pacote da semana mais recente)
    seg = ctx["seg"]
    _dor(ctx, seg, True)
    prov.modo = "erro"
    try:
        r = _ia(ctx, "semana", seg)
        assert r.json()["estado"] == "indisponivel" and r.json()["motivo"] == "provedor_erro" and _linha_ia(ctx, "semana", seg)[2] == "pronto"
    finally:
        prov.modo = "bom"
        _dor(ctx, seg, False)
    assert _um(ctx, "semana", seg).json()["feedback_ia"]["estado"] in ("pronto", "desatualizado")


# ---------------------------------------------------------------------------------------------------------------------------------
# Passo 10 e 11: os erros do botao, do GET e do "visto"; fora das 12 semanas; corpo ilegivel (#856)
# ---------------------------------------------------------------------------------------------------------------------------------

def test_erros_do_botao_nao_gastam_o_contador_nem_repetem_o_que_foi_enviado(ctx):
    seg, hoje, velha = ctx["seg"], ctx["hoje"], ctx["velha"]
    em_curso = hoje - timedelta(days=hoje.weekday())
    uso, n, linhas = _uso(ctx), len(ctx["provedor"].pedidos), len(_linhas_ia(ctx))
    casos = (
        (_ia(ctx, "semana", seg + timedelta(1)), 422, "periodo_invalido", "segunda-feira"),
        (_ia(ctx, "semana", em_curso), 422, "periodo_invalido", "ainda não terminou"),
        (_ia(ctx, "quinzena", em_curso - timedelta(7)), 422, "periodo_invalido", "ainda não terminou"),
        (_ia(ctx, "semana", velha), 422, "periodo_invalido", "últimas 12 semanas"),
        (_ia(ctx, "semana", None), 422, "alvo_invalido", "alvo inválido"),
        (_ia(ctx, "semana", seg, atividade_id=1), 422, "alvo_invalido", "alvo inválido"),
        (_ia(ctx, "treino", seg), 422, "alvo_invalido", "alvo inválido"),
        (_ia(ctx, "mes", seg), 422, "literal_error", "Input should be"),
    )
    for r, status, tipo, trecho in casos:
        assert r.status_code == status and _erro(r) == tipo and trecho in r.json()["detail"][0]["msg"], r.text
        assert not re.search(r"\d{4}-\d{2}-\d{2}", r.text) and "mes" not in r.json()["detail"][0].get("input", "")  # nunca repete o enviado
    vazia = [p for p in (seg - timedelta(7 * k) for k in range(12)) if _um(ctx, "semana", p).status_code == 404]
    assert vazia, "as fixtures do chat deixam sempre uma semana inteira sem treino nas 12 semanas"
    r = _ia(ctx, "semana", vazia[0])
    assert r.status_code == 422 and _erro(r) == "periodo_sem_treino" and "não tem treinos" in r.json()["detail"][0]["msg"]
    assert _ia(ctx, "semana", seg, n=2, quem="atleta1").status_code == 404 and _ia(ctx, "semana", seg, n=1, quem="atleta2").status_code == 404  # o 404 uniforme
    assert (_uso(ctx), len(ctx["provedor"].pedidos), len(_linhas_ia(ctx))) == (uso, n, linhas)  # nada foi gasto, chamado nem gravado
    ctx["vazia"] = vazia[0]


def test_o_resumo_que_nao_existe_da_404_e_o_escopo_mes_da_422(ctx):
    seg, hoje, velha = ctx["seg"], ctx["hoje"], ctx["velha"]
    em_curso = hoje - timedelta(days=hoje.weekday())
    for inicio in (em_curso, seg + timedelta(1), velha, ctx["vazia"]):
        for r in (_um(ctx, "semana", inicio), _visto(ctx, "semana", inicio)):
            assert r.status_code == 404 and _erro(r) == "resumo_nao_encontrado", (inicio, r.text)
            assert not re.search(r"\d{4}-\d{2}-\d{2}", json.dumps(r.json()["detail"][0]["msg"]))
    assert _um(ctx, "mes", seg).status_code == 422 and _visto(ctx, "mes", seg).status_code == 422
    assert _sql(ctx, "select count(*) from resumo_visto where periodo_inicio in (:a, :b)", a=ctx["vazia"].isoformat(), b=velha.isoformat()) == [(0,)]
    # o 404 do "visto" nao gravou nada: nem para um periodo que nao existe, nem para o atleta de outro id
    r = _visto(ctx, "semana", seg, 1, quem="atleta2")
    assert r.status_code == 404
    assert _sql(ctx, "select count(*) from resumo_visto where atleta_id = 2 and periodo_inicio = :s", s=seg.isoformat()) == [(1,)]  # o do proprio atleta 2 (do teste dele), nada do ataque


@pytest.mark.parametrize("conteudo", [
    "Vi o semana MARCA-SINTETICA-856 é".encode("cp1252"),  # o `curl -d` do Git Bash no Windows: bytes invalidos em UTF-8
    b'{"escopo": "semana", "periodo_inicio": "MARCA-SINTETICA-856"',  # JSON malformado
    b"",  # corpo vazio
], ids=["bytes_invalidos", "json_malformado", "corpo_vazio"])
def test_corpo_ilegivel_nas_rotas_do_atleta_responde_400_ou_422_nunca_500(ctx, conteudo):
    antes = len(ctx["log"].linhas)
    uso, n, linhas = _uso(ctx), len(ctx["provedor"].pedidos), len(_linhas_ia(ctx))
    h = {**_h(ctx, "atleta1"), "Content-Type": "application/json"}
    r = ctx["client"].post("/atletas/1/feedback-ia", content=conteudo, headers=h)
    assert r.status_code in (400, 422) and r.status_code != 500, r.text
    if conteudo.startswith(b"Vi o"):
        assert r.status_code == 400  # #856: o `500` "erro ao processar o feedback" acabou
    assert "MARCA-SINTETICA-856" not in r.text and "erro ao processar" not in r.text and r.headers["cache-control"] == "no-store"
    # o "visto" nao le corpo: um corpo ilegivel nao o derruba nem o repete
    v = ctx["client"].put(f"/atletas/1/resumos/semana/{ctx['seg']}/visto", content=conteudo, headers=h)
    assert v.status_code < 500 and "MARCA-SINTETICA-856" not in v.text and v.headers["cache-control"] == "no-store", v.text
    novas = " ".join(ctx["log"].linhas[antes:])
    assert "MARCA-SINTETICA-856" not in novas and "erro inesperado" not in novas
    assert (_uso(ctx), len(ctx["provedor"].pedidos), len(_linhas_ia(ctx))) == (uso, n, linhas)


def test_fora_das_12_semanas_so_o_texto_guardado_entra_sem_botao_e_sem_pedido(ctx):
    seg, velha = ctx["seg"], ctx["velha"]
    texto = "Texto antigo do professor (sintetico)."
    alvo = _livres(ctx, "semana")[0]
    assert _envia(ctx, texto, inicio=alvo).status_code == 200
    _sql(ctx, "update feedback_professor set periodo_inicio = :v where escopo = 'semana' and periodo_inicio = :a", v=velha.isoformat(), a=alvo.isoformat())  # so o banco da rodada
    try:
        j = _lista(ctx).json()
        assert (("semana", str(velha), True) in [(i["escopo"], i["periodo_inicio"], i["do_professor"]) for i in j["itens"]])  # entra na lista, no fim
        assert j["itens"][-1]["periodo_inicio"] == str(velha) and j["itens"][-1]["periodo_texto"] == f"Semana de {_dm(velha)} a {_dm(velha + timedelta(6))}"
        assert j["resumo_novo"]["periodo_inicio"] == str(velha)  # nunca aberto: e o novo, mesmo fora da janela
        u = _um(ctx, "semana", velha)
        assert u.status_code == 200 and [f["texto"] for f in u.json()["feedback_professor"]] == [texto]
        assert u.json()["feedback_ia"] is None  # sem botao fora da janela
        n, uso = len(ctx["provedor"].pedidos), _uso(ctx)
        r = _ia(ctx, "semana", velha)
        assert r.status_code == 422 and _erro(r) == "periodo_invalido" and "últimas 12 semanas" in r.json()["detail"][0]["msg"]
        assert (len(ctx["provedor"].pedidos), _uso(ctx)) == (n, uso)
        assert _visto(ctx, "semana", velha).status_code == 204  # existe, porque tem texto do professor
        assert _lista(ctx).json()["resumo_novo"] is None or _lista(ctx).json()["resumo_novo"]["periodo_inicio"] != str(velha)
    finally:
        _sql(ctx, "delete from feedback_professor where periodo_inicio = :v", v=velha.isoformat())
        _sql(ctx, "delete from resumo_visto where periodo_inicio = :v", v=velha.isoformat())
    assert _um(ctx, "semana", velha).status_code == 404  # apagado o texto, o periodo some


# ---------------------------------------------------------------------------------------------------------------------------------
# Atleta desconectado e teste por papel
# ---------------------------------------------------------------------------------------------------------------------------------

def test_atleta_desconectado_continua_vendo_o_que_recebeu_e_com_o_botao_e_o_professor_deixa_de_ver(ctx):
    seg, ant = ctx["seg"], ctx["ant"]
    assert _tela(ctx, "semana", seg, aluno=2).json()["feedback_ia"]["estado"] == "pronto"  # conectado: o professor ve o "da IA" do aluno 2
    assert _req(ctx, "delete", "/professores/1/alunos/2", "professor1").status_code == 204
    j = _lista(ctx, 2).json()
    assert _sem_texto(j["itens"]) == [_item("quinzena", ant, True), _item("semana", seg, False)]  # o texto do professor desconectado segue na lista
    (f,) = _um(ctx, "quinzena", ant, 2).json()["feedback_professor"]
    assert f["texto"].startswith("MARCA-QUINZENA-ATLETA2-19") and f["origem_texto"] == "professor"  # inclusive de professor desconectado
    assert _um(ctx, "semana", seg, 2).json()["feedback_ia"]["estado"] == "pronto"  # o "da IA" que ele pediu segue dele
    # o botao segue sem professor: um periodo novo, pronto e na lista
    novo = _livres(ctx, "semana", 2)[0]
    uso = _uso(ctx, "atleta2")
    r = _ia(ctx, "semana", novo, 2)
    assert r.status_code == 200 and r.json()["estado"] == "pronto" and _uso(ctx, "atleta2") == uso + 1
    assert str(novo) in [i["periodo_inicio"] for i in _lista(ctx, 2).json()["itens"]]
    assert _visto(ctx, "quinzena", ant, 2).status_code == 204 and _visto(ctx, "semana", novo, 2).status_code == 204
    # o professor nao ve mais nada dele: nem a tela, nem o "da IA", nem escreve
    for r in (_tela(ctx, "semana", seg, aluno=2), _tela(ctx, "quinzena", ant, aluno=2)):
        assert r.status_code == 404 and _erro(r) == "atleta_nao_encontrado" and "MARCA-" not in r.text
    assert _envia(ctx, "x", inicio=seg, aluno=2).status_code == 404


def test_teste_por_papel_cada_um_ve_so_o_seu(ctx):
    seg, ant = ctx["seg"], ctx["ant"]
    prov, uso, linhas = ctx["provedor"], _uso(ctx), _linhas_ia(ctx)
    n, vistos = len(prov.pedidos), _sql(ctx, "select count(*) from resumo_visto")
    # o professor (Carlos) ve o "da IA" que o aluno 1 pediu; a Marina nao ve o aluno do Carlos; o atleta 2 nao ve nada do atleta 1
    assert _tela(ctx, "semana", seg).json()["feedback_ia"]["origem_texto"] == "ia"
    assert _tela(ctx, "semana", seg, quem="professor2", prof=2).status_code == 404
    assert _tela(ctx, "semana", seg, quem="professor2", prof=1).status_code == 404
    assert _tela(ctx, "semana", seg, aluno=1, quem="atleta2").status_code == 404 and _tela(ctx, "semana", seg, aluno=1, quem="atleta1").status_code == 404
    for r in (_um(ctx, "semana", seg, 1, quem="atleta2"), _sem_cache(_req(ctx, "get", "/atletas/1/resumos", "atleta2"))):
        assert r.status_code == 404 and "MARCA-" not in r.text and ctx["provedor"].TEXTO_BOM not in r.text
    assert _ia(ctx, "semana", seg, 1, quem="atleta2").status_code == 404 and _visto(ctx, "quinzena", ant, 1, quem="atleta2").status_code == 404
    # o professor nao tem as rotas do atleta (nem pedir a IA do aluno, nem gravar "visto" no lugar dele)
    for metodo, rota, k in (("get", "/atletas/1/resumos", {}), ("get", f"/atletas/1/resumos/semana/{seg}", {}),
                            ("put", f"/atletas/1/resumos/semana/{seg}/visto", {}), ("post", "/atletas/1/feedback-ia", {"json": {"escopo": "semana", "periodo_inicio": str(seg)}})):
        for quem in ("professor1", "professor2"):
            r = _req(ctx, metodo, rota, quem, **k)
            assert r.status_code in (403, 404) and "MARCA-" not in r.text, (metodo, rota, quem, r.status_code)
    assert not [p for p in ctx["client"].get("/openapi.json").json()["paths"] if "/professores/" in p and "resumos" in p]  # nenhuma rota do professor devolve o resumo do atleta
    # o atleta 1 nao ve o "da IA" do atleta 2 nem na propria tela: cada `feedback_ia` e do dono
    assert _um(ctx, "semana", seg, 2).json()["feedback_ia"]["texto"] == prov.TEXTO_BOM
    assert (_uso(ctx), len(prov.pedidos), _linhas_ia(ctx), _sql(ctx, "select count(*) from resumo_visto")) == (uso, n, linhas, vistos)  # nada foi gasto, chamado ou gravado


# ---------------------------------------------------------------------------------------------------------------------------------
# O 429: contador de 10 por hora, um so para treino e periodo
# ---------------------------------------------------------------------------------------------------------------------------------

def _pedido_de_treino_ok(ctx):
    """O primeiro treino do atleta 1 em que o botao de treino da 200 (o `429` e compartilhado com o botao de periodo)."""
    for i in _ids_do_atleta(ctx, 1):
        r = _ia(ctx, "treino", None, atividade_id=i)
        if r.status_code == 200:
            return i, r
    raise AssertionError("nenhum treino elegivel")


def _ids_do_atleta(ctx, n):
    return [i for (i,) in _sql(ctx, "select id from atividade where atleta_id = :a order by id", a=n)]


def test_o_limite_de_10_por_hora_e_um_so_para_treino_e_periodo_e_o_429_fica_registrado(ctx):
    prov = ctx["provedor"]
    _zera_uso(ctx)
    # um gasto pelo botao do TREINO e o resto pelo de periodo: o contador soma
    i, r = _pedido_de_treino_ok(ctx)
    assert r.status_code == 200 and _uso(ctx) == 1
    novos = [("semana", p) for p in _livres(ctx, "semana")] + [("quinzena", p) for p in _livres(ctx, "quinzena")]
    assert len(novos) >= 11
    for escopo, p in novos[:9]:
        assert _ia(ctx, escopo, p).status_code == 200
    assert _uso(ctx) == 10
    alvo_escopo, alvo = novos[9]
    n = len(prov.pedidos)
    r = _ia(ctx, alvo_escopo, alvo)
    assert r.status_code == 429 and r.headers["cache-control"] == "no-store"
    j = r.json()
    assert set(j) == {"detail", "espere_s", "espere_texto"} and j["detail"] == "Você fez 10 pedidos à IA na última hora."
    assert re.fullmatch(r"Tente de novo em \d+ minutos?\.", j["espere_texto"]) and int(r.headers["retry-after"]) == j["espere_s"] > 0
    assert len(prov.pedidos) == n and _uso(ctx) == 10  # o 429 nao chama o provedor nem gasta
    # o pedido recusado fica gravado: `sem_feedback`, `limite_de_chamadas`, tentativas 0, e o periodo entra na lista com o botao ainda la
    linha = _linha_ia(ctx, alvo_escopo, alvo)
    assert linha[2:6] == ("sem_feedback", 0, "limite_de_chamadas", None)
    assert (alvo_escopo, str(alvo)) in [(x["escopo"], x["periodo_inicio"]) for x in _lista(ctx).json()["itens"]]
    assert _um(ctx, alvo_escopo, alvo).json()["feedback_ia"]["estado"] == "nao_pedido"
    tentado = _sql(ctx, "select tentado_em from feedback_ia_periodo where escopo = :e and periodo_inicio = :p and atleta_id = 1", e=alvo_escopo, p=alvo.isoformat())
    assert _ia(ctx, alvo_escopo, alvo).status_code == 429  # de novo: uma linha que ja existe nao muda
    assert _sql(ctx, "select tentado_em from feedback_ia_periodo where escopo = :e and periodo_inicio = :p and atleta_id = 1", e=alvo_escopo, p=alvo.isoformat()) == tentado
    # o botao de TREINO recebe o mesmo 429 (o contador e um so): o treino sem texto guardado e recusado; o guardado em dia (o do inicio) sai com 200
    codigos = {t: _ia(ctx, "treino", None, atividade_id=t).status_code for t in _ids_do_atleta(ctx, 1)}
    assert codigos[i] == 200 and 429 in codigos.values() and set(codigos.values()) <= {200, 429, 422}, codigos
    assert len(prov.pedidos) == n and _uso(ctx) == 10
    # o guardado em dia continua saindo com 200 no limite, e nada de outra conta e afetado
    assert _ia(ctx, "semana", ctx["seg"]).status_code == 200 and _uso(ctx) == 10
    assert _ia(ctx, "semana", _livres(ctx, "semana", 2)[0], 2).status_code == 200  # o atleta 2 tem a propria conta
    assert _uso(ctx, "atleta2") >= 1 and _uso(ctx) == 10
    # escrever, ler e marcar visto seguem livres
    assert _lista(ctx).status_code == 200 and _visto(ctx, "semana", ctx["seg"]).status_code == 204


@pytest.mark.skipif(not os.environ.get("E2E_META19_DATABASE_URL", "").startswith("postgresql"), reason="a reserva de `uso_ia` so trava de verdade (FOR UPDATE) no Postgres")
def test_postgres_toques_ao_mesmo_tempo_reservam_exatamente_10(ctx):
    """14 pedidos de periodos DIFERENTES ao mesmo tempo, com o contador zerado: 10 passam (200) e 4 recebem o 429; `uso_ia` fecha em 10."""
    _sql(ctx, "delete from uso_ia")
    _sql(ctx, "delete from feedback_ia_periodo where atleta_id = 1")
    periodos = [("semana", p) for p in _livres(ctx, "semana")] + [("quinzena", p) for p in _livres(ctx, "quinzena")]
    assert len(periodos) >= 14, len(periodos)
    periodos = periodos[:14]
    token = ctx["tokens"]["atleta1"]

    def pedir(p):
        c = TestClient(ctx["app"], raise_server_exceptions=False)
        return c.post("/atletas/1/feedback-ia", headers={"Authorization": f"Bearer {token}"}, json={"escopo": p[0], "periodo_inicio": str(p[1])}).status_code

    with ThreadPoolExecutor(max_workers=14) as ex:
        codigos = list(ex.map(pedir, periodos))
    assert sorted(codigos) == [200] * 10 + [429] * 4, codigos
    assert _uso(ctx) == 10
    assert sorted(x[2] for x in _linhas_ia(ctx)) == ["pronto"] * 10 + ["sem_feedback"] * 4


# ---------------------------------------------------------------------------------------------------------------------------------
# O termo@2 contra o que vai a IA (Nina e Caio)
# ---------------------------------------------------------------------------------------------------------------------------------

def test_o_termo_2_diz_o_que_vai_a_ia_no_resumo_e_que_o_atleta_ve_e_pede_o_resumo_de_periodo(ctx):
    """Confere o texto do `termo@2` contra o que o botao do atleta faz. A redacao foi aplicada em 23/12/2026, decisao do Angelo (#888, "sim para as 3"),
    sem `termo@3`: (1) sai "Hoje o aplicativo ainda não mostra esses resumos a você" (o atleta ve os resumos, #774, #875); (2) o termo diz que o atleta tambem
    pede a IA de periodo, so no toque, com o mesmo pacote sem datas, sem observacao e sem texto de professor, e que o professor pode ver esse texto."""
    r = _req(ctx, "get", "/termo-de-consentimento", "atleta1")
    assert r.status_code == 200 and r.json()["versao"] == TERMO
    termo = r.json()["texto"]
    frase_do_termo = {  # bloco do `fatos_periodo@1` -> o que o `@2` diz que o resumo leva
        "periodo": "os treinos feitos", "semana_padrao": "a comparação com a sua semana-padrão", "normal": "com o seu normal",
        "carga": "a carga", "forma": "a forma do dia", "checkins": "quantos check-ins e opções rápidas (como dor) você marcou",
        "recuperacao": "o sono, a variabilidade da frequência cardíaca e a frequência cardíaca de repouso do período",
    }
    for pedido in (ctx["pedido_semana"], ctx["pedido_quinzena"]):  # o pedido do BOTAO DO ATLETA, gravado pelo provedor
        fatos = json.loads(pedido[1])["fatos"]
        assert set(fatos) - {"versao"} == set(frase_do_termo), set(fatos)  # nenhum bloco sem frase no termo, nenhuma frase sem bloco
        for bloco, frase in frase_do_termo.items():
            assert frase in termo, (bloco, frase)
    assert "sem datas e sem a observação que você escreveu" in termo  # e o pedido gravado nao tem datas nem observacao (teste do pedido)
    assert "O resumo também leva o sono, a variabilidade da frequência cardíaca e a frequência cardíaca de repouso do período" in termo
    assert "poderá incluir" not in termo  # a frase no presente (#898): sem isso a recuperacao nao pode ir ao pedido
    _confere_recuperacao(json.loads(ctx["pedido_quinzena"][1])["fatos"], "quinzena")  # #895: o pedido leva so a lista fechada
    # a frase velha saiu: o atleta ve os resumos (a API mostra) e o termo diz isso
    assert "Hoje o aplicativo ainda não mostra esses resumos a você" not in termo
    assert _lista(ctx).status_code == 200 and _um(ctx, "semana", ctx["seg"]).status_code == 200
    trecho = termo.split("Resumos de vários treinos")[1].split("Chat do professor")[0]  # o bloco dos resumos de periodo
    assert "e você vê no aplicativo o que ele escreveu" in trecho
    assert "esse pedido é dele, não seu" in trecho and "O pedido é do professor, não seu. Nesse caso o resumo do período" not in trecho  # so vale para o rascunho
    assert 'Você também pode tocar em "Gerar feedback da IA" no resumo de uma semana ou de uma quinzena. Esse pedido é seu e só acontece quando você toca' in trecho
    assert 'sem datas, sem a observação que você escreveu e sem os textos do professor, e o texto volta marcado como "da IA". O professor pode ver esse texto.' in trecho
    # o texto do professor NAO vai ao pedido do atleta: o termo diz, e o pedido gravado nao tem exemplo nem texto de professor
    assert "Esse feedback não usa os textos do professor como exemplo" in termo
    for pedido in (ctx["pedido_semana"], ctx["pedido_quinzena"]):
        assert "exemplos" not in json.loads(pedido[1]), pedido[1][:200]
    # o escopo e o bloco "o que o professor ve" dizem que ele ve o "da IA" de semana e quinzena
    assert "o feedback de cada treino, de cada semana e de cada quinzena (o que ele escreveu e o da IA" in termo
    assert r.json()["escopo"]["ve"][2] == "O feedback de cada treino, semana e quinzena, o escrito por ele e o da IA que você gerou"


# ---------------------------------------------------------------------------------------------------------------------------------
# Exclusao da conta e logs
# ---------------------------------------------------------------------------------------------------------------------------------

def test_excluir_a_conta_do_atleta_apaga_resumos_vistos_e_textos_da_ia_dele_e_so_dele(ctx):
    ctx["client"].cookies.clear()
    assert _sql(ctx, "select count(*) from feedback_ia_periodo where atleta_id = 2")[0][0] >= 2
    assert _sql(ctx, "select count(*) from resumo_visto where atleta_id = 2")[0][0] >= 1
    assert _sql(ctx, "select count(*) from feedback_professor where atleta_id = 2 and escopo = 'quinzena'") == [(1,)]
    ativ2 = [i for (i,) in _sql(ctx, "select id from atividade where atleta_id = 2")]
    antes1 = (_linhas_ia(ctx, 1), _sql(ctx, "select count(*) from resumo_visto where atleta_id = 1"), _sql(ctx, "select count(*) from feedback_professor where atleta_id = 1"))
    assert antes1[1][0][0] >= 2
    insp = inspect(ctx["eng"])
    por_atividade = [t for t in insp.get_table_names() if t != "atividade" and "atividade_id" in {c["name"] for c in insp.get_columns(t)}]
    assert ativ2 and "checkin_sugestao_garmin" in por_atividade
    registro = ctx["base"] / "exclusoes.jsonl"
    r = _roda(["-m", "worker.excluir_conta", "excluir", "--atleta", "2", "--confirmar", "2", "--registro", str(registro)], ctx["env"])
    assert "feedback_ia_periodo: apagadas=" in r.stdout and "resumo_visto: apagadas=" in r.stdout and "feedback_professor: apagadas=" in r.stdout, r.stdout
    for t in por_atividade:
        assert _sql(ctx, f"select count(*) from {t} where atividade_id in ({','.join(map(str, ativ2))})") == [(0,)], t
    for t in [t for t in insp.get_table_names() if t != "atleta" and "atleta_id" in {c["name"] for c in insp.get_columns(t)}]:
        assert _sql(ctx, f"select count(*) from {t} where atleta_id = 2") == [(0,)], t  # nenhuma tabela guarda linha do atleta excluido
    assert _sql(ctx, "select count(*) from conta where atleta_id = 2") == [(0,)] and _sql(ctx, "select count(*) from uso_ia where conta_id = :c", c=CONTA["atleta2"]) == [(0,)]
    # o atleta 1 ficou como estava
    assert (_linhas_ia(ctx, 1), _sql(ctx, "select count(*) from resumo_visto where atleta_id = 1"), _sql(ctx, "select count(*) from feedback_professor where atleta_id = 1")) == antes1
    # a conta excluida nao entra mais (sessao nova: 401) e o token antigo morreu com ela
    assert ctx["client"].post("/sessao", json={"email": "atleta2@exemplo.com", "senha": SENHA}).status_code in (401, 403, 404)
    for metodo, rota in (("get", "/atletas/2/resumos"), ("post", "/atletas/2/feedback-ia")):
        k = {"json": {"escopo": "semana", "periodo_inicio": str(ctx["seg"])}} if metodo == "post" else {}
        assert _req(ctx, metodo, rota, "atleta2", **k).status_code in (401, 403, 404)
    assert _lista(ctx).status_code == 200  # a lista do atleta 1 segue, e a conta dele, intacta


def test_nada_de_texto_de_feedback_nem_dado_de_saude_nos_logs(ctx):
    texto_ia = ctx["provedor"].TEXTO_BOM.splitlines()[0]
    vazou = [linha for linha in ctx["log"].linhas
             if re.search(r"MARCA-|OBSERVACAO-SINTETICA|texto do professor|Texto antigo do professor|" + re.escape(texto_ia), linha)]
    assert vazou == []
