"""QA de ponta a ponta da Meta 18, o professor escrevendo o feedback de semana e quinzena (issue #827; #814 a #823, #833, #773).

Segue `docs/produto/meta-18-como-rodar.md` (PR #855): migracoes (alembic, ate o head) -> `worker.carregar_professor` (dois professores) ->
`worker.carregar_chat` (os atletas `Chat A` e `Chat B`) -> contas pelo comando de verdade (`worker.conta criar`) -> `POST /sessao` de cada um
-> convites e conexoes por codigo no `termo@2` -> a tela de escolher o periodo e as frases -> escrever, editar e apagar semana e quinzena ->
o texto antigo por `periodos_enviados` -> o corpo ilegivel (#857) -> o rascunho de periodo com o provedor falso (que GRAVA o pedido) -> o que
vai a IA -> os exemplos sem aluno desconectado -> o `termo@2` contra o pedido -> o `429` compartilhado com o rascunho de treino.

Um teste por item do criterio de pronto da Meta 18, lado do professor (`docs/produto/roadmap.md`). O "Gerar feedback da IA" do atleta e o
atleta vendo o resumo sao da Meta 19 (#835): aqui so se prova que o atleta AINDA NAO ve nada. Por padrao num SQLite temporario; com
`E2E_META18_DATABASE_URL` (um Postgres VAZIO, banco proprio: nunca o do dia a dia) roda no Postgres de verdade. Sem data fixa: as semanas
saem do dia em que se roda (o "hoje" e o do atleta, Sao Paulo). So dado sintetico; sem rede (guarda de socket no processo e nos
subprocessos). O Groq NAO e chamado (a rodada dele e a #828). Os testes seguem a ordem do arquivo e dividem o mesmo banco: a ordem importa.
"""

import json
import logging
import os
import re
import socket
import subprocess
import sys
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import Session

RAIZ = Path(__file__).resolve().parents[1]
API = RAIZ / "services" / "api"
SENHA = "senha-sintetica-18"
TERMO = "termo@2"
DATA = r"\d\d/\d\d"  # dd/mm do dia em que se roda (sem data fixa)
AVISO_NOMES = "O seu texto vai à IA como exemplo; evite nomes."
SEM_EXEMPLOS = "Você ainda não tem feedbacks enviados; o rascunho vem sem o seu estilo."
SEM_TREINOS = "Sem treinos nesta semana."
MSG_RECUSADO = "Não foi possível gerar o rascunho agora. Escreva o seu texto."
OBS = "OBSERVACAO-SINTETICA-18"
# segunda pessoa e pronome de terceiro: nunca nas frases do resumo nem nos textos fixos da API para o periodo (spec Parte 4, secoes 5 e 6)
PRONOMES = re.compile(r"\b(você|vocês|seu|sua|seus|suas|teu|tua|ele|ela|eles|elas|dele|dela|deles|delas)\b", re.I)

if str(API) not in sys.path:
    sys.path.insert(0, str(API))

IDENTIDADE = """{
  "assessoria": "Assessoria Fixture Meta 18",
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
    from app.rotas import chat, feedback_ia

    class Gravador(ProvedorFalso):
        """O provedor falso que GRAVA cada pedido (sistema e usuario) tal como iria ao provedor de verdade."""

        def __init__(self):
            super().__init__()
            self.pedidos: list[tuple[str, str]] = []

        def completar(self, sistema, usuario, timeout_s):
            self.pedidos.append((sistema, usuario))
            return super().completar(sistema, usuario, timeout_s)

    base = tmp_path_factory.mktemp("e2e_meta18")
    guarda = base / "guarda"
    guarda.mkdir()
    (guarda / "sitecustomize.py").write_text(GUARDA, encoding="utf-8")
    fx = base / "fx"
    fx.mkdir()
    (fx / "identidade.json").write_text(IDENTIDADE, encoding="utf-8")
    url = os.environ.get("E2E_META18_DATABASE_URL") or f"sqlite:///{base / 'treino.db'}"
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
    app.dependency_overrides[chat.get_redator] = redator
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
               "limite": seg - timedelta(77), "velha": seg - timedelta(84)}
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


def _req(ctx, metodo, rota, quem, **k):
    return getattr(ctx["client"], metodo)(rota, headers=_h(ctx, quem), **k)


def _tela(ctx, escopo="semana", inicio=None, aluno=1, quem="professor1", prof=1):
    q = f"escopo={escopo}" + (f"&periodo_inicio={inicio}" if inicio else "")
    return _req(ctx, "get", f"/professores/{prof}/alunos/{aluno}/feedbacks?{q}", quem)


def _envia(ctx, texto, escopo="semana", inicio=None, aluno=1, quem="professor1", prof=1, **extra):
    corpo = {"escopo": escopo, "texto": texto, **({} if inicio is None else {"periodo_inicio": str(inicio)}), **extra}
    return _req(ctx, "put", f"/professores/{prof}/alunos/{aluno}/feedbacks", quem, json=corpo)


def _apaga(ctx, escopo="semana", inicio=None, aluno=1, quem="professor1", prof=1):
    q = f"escopo={escopo}" + (f"&periodo_inicio={inicio}" if inicio else "")
    return _req(ctx, "delete", f"/professores/{prof}/alunos/{aluno}/feedbacks?{q}", quem)


def _rascunho(ctx, escopo="semana", inicio=None, aluno=1, quem="professor1", prof=1, **extra):
    corpo = {"escopo": escopo, **({} if inicio is None else {"periodo_inicio": str(inicio)}), **extra}
    return _req(ctx, "post", f"/professores/{prof}/alunos/{aluno}/feedbacks/rascunho", quem, json=corpo)


def _conecta(ctx, atleta, etiqueta):
    r = _req(ctx, "post", "/professores/1/convites", "professor1", json={"etiqueta": etiqueta})
    assert r.status_code == 201, r.text
    cod = r.json()["codigo"]
    c = _req(ctx, "post", f"/atletas/{atleta}/convites/consulta", f"atleta{atleta}", json={"codigo": cod})
    assert c.status_code == 200 and c.json()["professor"]["nome"] == "Carlos Fixture" and c.json()["termo"]["versao"] == TERMO, c.text
    a = _req(ctx, "post", f"/atletas/{atleta}/conexoes", f"atleta{atleta}", json={"codigo": cod, "termo_versao": TERMO})
    assert a.status_code == 201 and a.json()["professor_id"] == 1, a.text
    return a.json()


def _exemplos(ctx):
    from app.servicos import rascunho

    with Session(ctx["eng"]) as s:
        return [e.texto for e in rascunho.selecionar_exemplos(s, 1, datetime.now(UTC))]


def _uso(ctx, tipo="rascunho"):
    return _sql(ctx, "select count(*) from uso_ia where tipo = :t", t=tipo)[0][0]


def _varre(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, dict):
        for k, v in o.items():
            yield k
            yield from _varre(v)
    elif isinstance(o, list):
        for v in o:
            yield from _varre(v)


def _erro(r):
    return r.json()["detail"][0]["type"]


# ---------------------------------------------------------------------------------------------------------------------------------
# Passos 1 a 5: banco, carga, contas, conexao no termo@2
# ---------------------------------------------------------------------------------------------------------------------------------

def test_banco_na_0024_e_a_carga_do_guia(ctx):
    (versao,), = _sql(ctx, "select version_num from alembic_version")
    assert versao >= "0024"  # sem migracao nova na Meta 18: a 0023 ja trazia `feedback_professor` e `feedback_ia_periodo`
    assert {"feedback_professor", "feedback_ia_periodo", "resumo_visto", "uso_ia"} <= set(inspect(ctx["eng"]).get_table_names())
    colunas = {c["name"] for c in inspect(ctx["eng"]).get_columns("feedback_professor")}
    assert {"escopo", "atividade_id", "periodo_inicio", "texto", "enviado_em", "atualizado_em"} <= colunas
    assert [n for (n,) in _sql(ctx, "select nome from atleta order by id")] == ["Atleta Fixture Chat A", "Atleta Fixture Chat B"]
    assert _sql(ctx, "select count(*) from atividade where atleta_id = 1") == [(11,)]
    assert _sql(ctx, "select count(*) from atividade where atleta_id = 2") == [(5,)]
    assert all(e.endswith("@exemplo.com") for (e,) in _sql(ctx, "select email from conta"))  # so dado sintetico


def test_toda_rota_de_periodo_exige_sessao_e_os_erros_vem_sem_cache(ctx):
    c = ctx["client"]
    base = "/professores/1/alunos/1/feedbacks"
    for metodo, rota, corpo in (
        ("get", f"{base}?escopo=semana", None), ("get", f"{base}?escopo=quinzena", None),
        ("put", base, {"escopo": "semana", "periodo_inicio": str(ctx["seg"]), "texto": "x"}),
        ("delete", f"{base}?escopo=semana&periodo_inicio={ctx['seg']}", None),
        ("post", f"{base}/rascunho", {"escopo": "semana", "periodo_inicio": str(ctx["seg"])}),
    ):
        r = getattr(c, metodo)(rota, **({"json": corpo} if corpo is not None else {}))
        assert r.status_code == 401 and r.headers["cache-control"] == "no-store", (metodo, rota, r.status_code)


def test_o_professor_conecta_os_dois_atletas_no_termo_2(ctx):
    for atleta, etiqueta in ((1, "Chat A"), (2, "Chat B")):
        assert _conecta(ctx, atleta, etiqueta)["termo_versao"] == TERMO
    assert _sql(ctx, "select distinct termo_versao from vinculo_professor_atleta") == [(TERMO,)]
    assert [a["atleta_id"] for a in _req(ctx, "get", "/professores/1/alunos", "professor1").json()] == [1, 2]


# ---------------------------------------------------------------------------------------------------------------------------------
# Passo 7: escolher o periodo e as frases
# ---------------------------------------------------------------------------------------------------------------------------------

def _dm(d):
    return d.strftime("%d/%m")


def test_a_tela_da_semana_traz_o_ultimo_periodo_fechado_e_as_12_semanas(ctx):
    r = _tela(ctx)
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
    j = r.json()
    seg = ctx["seg"]
    assert j["escopo"] == "semana" and j["atividade_id"] is None and j["periodo_inicio"] == str(seg)  # o "ultimo fechado": sem data fixa
    assert j["aluno_nome"] == "Atleta Fixture Chat A" and j["alvo_texto"] == f"Semana de {_dm(seg)} a {_dm(seg + timedelta(6))}"
    inicios = [p["periodo_inicio"] for p in j["periodos"]]
    assert len(inicios) == 12 and inicios[0] == str(seg) and inicios[-1] == str(ctx["limite"])  # a mais recente primeiro, ate o limite
    assert ctx["velha"].isoformat() not in inicios and len(set(inicios)) == 12
    assert all(date.fromisoformat(i).weekday() == 0 for i in inicios)  # toda semana comeca numa segunda
    assert j["periodos"][0]["periodo_texto"] == j["alvo_texto"]
    assert j["limite_caracteres"] == 1000 and j["aviso_nomes"] == AVISO_NOMES and j["rascunho_disponivel"] is True
    assert j["periodos_enviados"] == [] and j["feedback_professor"] == [] and j["feedback_ia"] is None  # "da IA" so na Meta 19
    assert j["sem_exemplos_texto"] == SEM_EXEMPLOS and j["resumo_periodo"]["sem_treinos_texto"] is None
    frases = j["resumo_periodo"]["frases"]
    assert frases and all(len(f) <= 90 for f in frases) and re.fullmatch(r"\d+ treinos?, \d+ min e [\d,]+ km\.", frases[0]), frases
    ctx["frases_semana"] = frases


def test_a_tela_da_quinzena_traz_as_11_quinzenas_e_a_chave_e_a_primeira_semana(ctx):
    j = _tela(ctx, "quinzena").json()
    ant, seg = ctx["ant"], ctx["seg"]
    assert j["periodo_inicio"] == str(ant) and j["alvo_texto"] == f"Quinzena de {_dm(ant)} a {_dm(seg + timedelta(6))}"
    inicios = [p["periodo_inicio"] for p in j["periodos"]]
    assert len(inicios) == 11 and inicios[0] == str(ant) and inicios[-1] == str(ctx["limite"])  # a mais antiga: a primeira semana no limite
    assert j["periodos"][-1]["periodo_texto"] == f"Quinzena de {_dm(ctx['limite'])} a {_dm(ctx['limite'] + timedelta(13))}"
    assert j["limite_caracteres"] == 1000 and j["rascunho_disponivel"] is True and j["feedback_ia"] is None
    frases = j["resumo_periodo"]["frases"]
    assert frases and all(len(f) <= 90 for f in frases) and any(f.startswith("Semana 2") for f in frases)  # as duas semanas aparecem
    ctx["frases_quinzena"] = frases


def test_semana_sem_treino_diz_sem_treinos_nesta_semana_e_nao_tem_rascunho(ctx):
    vazias = []
    for p in _tela(ctx).json()["periodos"]:
        j = _tela(ctx, inicio=p["periodo_inicio"]).json()
        if j["resumo_periodo"]["frases"] == []:
            vazias.append((p["periodo_inicio"], j))
    assert vazias, "as fixtures do chat (treino a 33 e a 47 dias) deixam sempre uma semana inteira sem treino nas 12 semanas"
    for inicio, j in vazias:
        assert j["resumo_periodo"] == {"frases": [], "sem_treinos_texto": SEM_TREINOS}
        assert j["rascunho_disponivel"] is False  # sem treino, sem rascunho; o campo segue livre (o PUT abaixo)
    ctx["vazia"] = vazias[0][0]
    assert _envia(ctx, "Semana de descanso (texto sintetico).", inicio=ctx["vazia"]).status_code == 200  # escrever a mao e permitido
    assert _apaga(ctx, inicio=ctx["vazia"]).status_code == 204
    # o resumo do atleta 2 vem do atleta 2: a semana vazia de um nao vira vazia do outro por engano
    assert _tela(ctx, inicio=ctx["vazia"], aluno=2).status_code == 200


def test_erros_do_get_sem_eco_e_sem_cache(ctx):
    seg, hoje = ctx["seg"], ctx["hoje"]
    em_curso = hoje - timedelta(days=hoje.weekday())  # a segunda desta semana
    casos = (
        (_tela(ctx, inicio=seg + timedelta(1)), 422, "periodo_invalido", "segunda-feira"),
        (_tela(ctx, inicio=em_curso), 422, "periodo_invalido", "ainda não terminou"),
        (_tela(ctx, inicio=ctx["velha"]), 422, "periodo_invalido", "últimas 12 semanas"),
        (_req(ctx, "get", f"/professores/1/alunos/1/feedbacks?escopo=semana&atividade_id=1", "professor1"), 422, "alvo_invalido", None),
    )
    for r, status, tipo, trecho in casos:
        assert r.status_code == status and _erro(r) == tipo and r.headers["cache-control"] == "no-store", r.text
        assert trecho is None or trecho in r.json()["detail"][0]["msg"]
        assert not re.search(r"\d{4}-\d{2}-\d{2}", r.text)  # nunca repete a data enviada
    marina = _tela(ctx, quem="professor2", prof=2)  # a Marina no aluno do Carlos: o 404 unico
    assert marina.status_code == 404 and _erro(marina) == "atleta_nao_encontrado"
    assert _tela(ctx, quem="professor2", prof=1).status_code == 404 and _erro(_tela(ctx, quem="professor2", prof=1)) == "professor_inexistente"
    assert _tela(ctx, quem="atleta1").status_code == 404  # o atleta na rota do professor


def test_no_treino_nada_de_periodo_aparece(ctx):
    j = _req(ctx, "get", "/professores/1/alunos/1/feedbacks?escopo=treino&atividade_id=1", "professor1").json()
    assert j["periodos"] == [] and j["periodos_enviados"] == [] and j["resumo_periodo"] is None and j["limite_caracteres"] == 700


# ---------------------------------------------------------------------------------------------------------------------------------
# Passo 8: escrever, editar e apagar
# ---------------------------------------------------------------------------------------------------------------------------------

def test_enviar_aparado_editar_e_repetir_sem_mudar_na_semana(ctx):
    seg = ctx["seg"]
    r = _envia(ctx, "  Semana regular, bom volume (texto sintético).  ", inicio=seg)
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
    j = r.json()
    assert j["texto"] == "Semana regular, bom volume (texto sintético)."  # sem as pontas
    assert j["origem_texto"] == "professor" and re.fullmatch(r"Carlos Fixture · " + DATA, j["autor_texto"]) and j["editado_texto"] is None
    assert re.fullmatch(r"Você enviou este feedback em " + DATA + r"\.", j["enviado_texto"])
    enviado = j["enviado_em"]
    visto = _tela(ctx, inicio=seg).json()
    assert visto["periodos_enviados"] == [{"periodo_inicio": str(seg), "periodo_texto": visto["alvo_texto"]}]
    assert [f["texto"] for f in visto["feedback_professor"]] == [j["texto"]]
    r2 = _envia(ctx, "Semana regular, bom volume (texto sintético).", inicio=seg).json()  # o mesmo texto de novo
    assert r2["editado_texto"] is None and r2["enviado_em"] == enviado
    r3 = _envia(ctx, "Outra leitura da semana (sintético, editado).", inicio=seg)  # editar
    assert r3.status_code == 200 and re.fullmatch(r"editado em " + DATA, r3.json()["editado_texto"]) and r3.json()["enviado_em"] == enviado
    assert _sql(ctx, "select count(*) from feedback_professor where escopo = 'semana'") == [(1,)]


def test_semana_e_quinzena_sao_textos_separados(ctx):
    seg, ant = ctx["seg"], ctx["ant"]
    q = _envia(ctx, "Quinzena de retomada (texto sintético).", "quinzena", ant)
    assert q.status_code == 200 and q.json()["editado_texto"] is None
    assert _tela(ctx, inicio=ant).json()["feedback_professor"] == []  # a semana de `ant` segue sem texto
    jq = _tela(ctx, "quinzena").json()
    assert [f["texto"] for f in jq["feedback_professor"]] == ["Quinzena de retomada (texto sintético)."]
    assert [p["periodo_inicio"] for p in jq["periodos_enviados"]] == [str(ant)] and jq["periodos_enviados"][0]["periodo_texto"].startswith("Quinzena")
    js = _tela(ctx).json()
    assert [p["periodo_inicio"] for p in js["periodos_enviados"]] == [str(seg)]  # a semana so lista semanas
    assert _sql(ctx, "select count(*) from feedback_professor where atleta_id = 1") == [(2,)]


def test_o_limite_e_1000_e_conta_caracteres_nao_bytes(ctx):
    seg = ctx["seg"]
    assert _envia(ctx, "a" * 1000, inicio=seg).status_code == 200
    assert _envia(ctx, "é" * 1000, inicio=seg).status_code == 200  # 2.000 bytes em UTF-8: o limite e de caracteres
    assert _envia(ctx, "😀" * 1000, inicio=seg).status_code == 200  # um emoji e 1 caractere
    for texto, tipo in (("a" * 1001, "texto_longo"), ("é" * 1001, "texto_longo"), ("   ", "texto_vazio"), ("\n\t ", "texto_vazio")):
        r = _envia(ctx, texto, inicio=seg)
        assert r.status_code == 422 and _erro(r) == tipo and r.headers["cache-control"] == "no-store", (tipo, r.text[:200])
        assert "aaaa" not in r.text and "éé" not in r.text and str(seg) not in r.text  # nunca repete o texto nem a data
    assert "texto passa de 1000 caracteres" in _envia(ctx, "a" * 1001, inicio=seg).json()["detail"][0]["msg"]
    assert _envia(ctx, "a" * 1000, "quinzena", ctx["ant"]).status_code == 200 and _envia(ctx, "a" * 1001, "quinzena", ctx["ant"]).status_code == 422
    assert len(_sql(ctx, "select texto from feedback_professor where escopo = 'semana'")[0][0]) == 1000  # o 422 nao mexeu no guardado
    _envia(ctx, "Outra leitura da semana (sintético, editado).", inicio=seg)
    _envia(ctx, "Quinzena de retomada (texto sintético).", "quinzena", ctx["ant"])


def test_erros_do_put_e_a_ordem_das_checagens(ctx):
    seg, hoje, velha, limite = ctx["seg"], ctx["hoje"], ctx["velha"], ctx["limite"]
    em_curso = hoje - timedelta(days=hoje.weekday())
    segredo = "texto-sintetico-que-nao-pode-voltar"
    for inicio in (seg + timedelta(1), em_curso, velha):  # fora da segunda, em curso, fora das 12 semanas (primeiro texto)
        r = _envia(ctx, segredo, inicio=inicio)
        assert r.status_code == 422 and _erro(r) == "periodo_invalido" and segredo not in r.text
    assert _envia(ctx, segredo, "quinzena", velha).status_code == 422  # a quinzena com a primeira semana fora
    ok = _envia(ctx, "Quinzena do limite (texto sintético).", "quinzena", limite)  # a quinzena com a primeira semana EM `limite` vale
    assert ok.status_code == 200
    assert _apaga(ctx, "quinzena", limite).status_code == 204
    for corpo in ({"escopo": "semana", "periodo_inicio": str(seg), "atividade_id": 1, "texto": segredo}, {"escopo": "semana", "texto": segredo},
                  {"escopo": "treino", "periodo_inicio": str(seg), "atividade_id": 1, "texto": segredo}, {"escopo": "treino", "texto": segredo}):
        r = _req(ctx, "put", "/professores/1/alunos/1/feedbacks", "professor1", json=corpo)
        assert r.status_code == 422 and _erro(r) == "alvo_invalido" and segredo not in r.text, corpo
    # a ordem: vinculo (404) antes de alvo_invalido, alvo_invalido antes de periodo_invalido, periodo_invalido antes de texto_vazio e texto_longo
    assert _envia(ctx, segredo, escopo="semana", quem="professor2", prof=2).status_code == 404
    assert _erro(_envia(ctx, "   ", inicio=velha)) == "periodo_invalido"
    assert _erro(_envia(ctx, "a" * 1001, inicio=velha)) == "periodo_invalido"
    assert _erro(_envia(ctx, "   ", inicio=seg)) == "texto_vazio"
    assert _erro(_req(ctx, "put", "/professores/1/alunos/1/feedbacks", "professor1",
                      json={"escopo": "semana", "atividade_id": 1, "texto": "   "})) == "alvo_invalido"
    assert _sql(ctx, "select count(*) from feedback_professor where texto like '%sintetico-que-nao%'") == [(0,)]
    marina = _envia(ctx, segredo, inicio=seg, quem="professor2")  # a Marina na rota do Carlos
    assert marina.status_code == 404 and segredo not in marina.text


def test_apagar_e_idempotente_e_apagar_a_semana_nao_apaga_a_quinzena(ctx):
    seg, hoje = ctx["seg"], ctx["hoje"]
    assert _apaga(ctx, inicio=seg).status_code == 204 and _apaga(ctx, inicio=seg).status_code == 204
    assert _tela(ctx, inicio=seg).json()["feedback_professor"] == [] and _tela(ctx).json()["periodos_enviados"] == []
    assert len(_tela(ctx, "quinzena").json()["feedback_professor"]) == 1  # a quinzena ficou
    em_curso = hoje - timedelta(days=hoje.weekday())
    r = _apaga(ctx, inicio=em_curso)
    assert r.status_code == 422 and _erro(r) == "periodo_invalido"  # semana em curso, mesmo no DELETE
    assert _apaga(ctx, "quinzena", ctx["ant"]).status_code == 204
    assert _sql(ctx, "select count(*) from feedback_professor") == [(0,)]


# ---------------------------------------------------------------------------------------------------------------------------------
# Passo 9: o texto antigo, fora das 12 semanas
# ---------------------------------------------------------------------------------------------------------------------------------

def test_texto_antigo_fora_das_12_semanas_abre_edita_e_apaga_mas_nao_rascunha(ctx):
    seg, velha = ctx["seg"], ctx["velha"]
    assert _envia(ctx, "Semana para virar antiga (texto sintético).", inicio=seg).status_code == 200
    _sql(ctx, "update feedback_professor set periodo_inicio = :v where escopo = 'semana'", v=velha.isoformat())  # so o banco da rodada, sintetico
    j = _tela(ctx, inicio=velha)  # sem texto, daria 422
    assert j.status_code == 200
    j = j.json()
    assert j["alvo_texto"] == f"Semana de {_dm(velha)} a {_dm(velha + timedelta(6))}" and j["rascunho_disponivel"] is False
    assert len(j["periodos"]) == 12 and str(velha) not in [p["periodo_inicio"] for p in j["periodos"]]  # a antiga nao entra nos recentes
    assert [p["periodo_inicio"] for p in j["periodos_enviados"]] == [str(velha)]  # e e como a tela lista "Já enviados"
    assert [f["texto"] for f in j["feedback_professor"]] == ["Semana para virar antiga (texto sintético)."]
    assert _tela(ctx).json()["periodos_enviados"][0]["periodo_inicio"] == str(velha)
    assert j["resumo_periodo"]["sem_treinos_texto"] in (SEM_TREINOS, None)  # sem treino nessa semana (fixtures a no maximo 75 dias)
    novo = _envia(ctx, "Antigo editado (sintético).", inicio=velha)
    assert novo.status_code == 200 and re.fullmatch(r"editado em " + DATA, novo.json()["editado_texto"])
    r = _rascunho(ctx, inicio=velha)  # o rascunho nao tem a excecao do GET
    assert r.status_code == 422 and _erro(r) == "periodo_invalido"
    assert _tela(ctx, inicio=velha, quem="professor2", prof=2).status_code == 404  # a Marina nao abre o texto do Carlos
    assert _apaga(ctx, inicio=velha).status_code == 204
    assert _tela(ctx, inicio=velha).status_code == 422 and _envia(ctx, "x", inicio=velha).status_code == 422  # apagado: nao se escreve outro no lugar
    assert _sql(ctx, "select count(*) from feedback_professor") == [(0,)]


# ---------------------------------------------------------------------------------------------------------------------------------
# #857: o corpo ilegivel
# ---------------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("conteudo", [
    "Vi o semana, nao foi nada MARCA-SINTETICA-857 é".encode("cp1252"),  # o `curl -d` do Git Bash no Windows: bytes invalidos em UTF-8
    b'{"escopo": "semana", "texto": "MARCA-SINTETICA-857"',  # JSON malformado
    b"",  # corpo vazio
], ids=["bytes_invalidos", "json_malformado", "corpo_vazio"])
@pytest.mark.parametrize("metodo,sufixo", [("put", ""), ("post", "/rascunho")])
def test_corpo_ilegivel_responde_400_nao_500_e_nao_repete_nada(ctx, conteudo, metodo, sufixo):
    antes = len(ctx["log"].linhas)
    h = {**_h(ctx, "professor1"), "Content-Type": "application/json"}
    r = getattr(ctx["client"], metodo)("/professores/1/alunos/1/feedbacks" + sufixo, content=conteudo, headers=h)
    assert r.status_code in (400, 422) and r.status_code != 500, r.text
    if conteudo.startswith(b"Vi o"):
        assert r.status_code == 400  # #857: o `500` "erro ao processar o pedido" do guia acabou
    assert "MARCA-SINTETICA-857" not in r.text and "erro ao processar o pedido" not in r.text and r.headers["cache-control"] == "no-store"
    novas = " ".join(ctx["log"].linhas[antes:])
    assert "MARCA-SINTETICA-857" not in novas and "erro inesperado" not in novas
    assert _sql(ctx, "select count(*) from feedback_professor") == [(0,)]


# ---------------------------------------------------------------------------------------------------------------------------------
# O atleta ainda nao ve o resumo (Meta 19) e o texto da tela do professor nao tem segunda pessoa
# ---------------------------------------------------------------------------------------------------------------------------------

def test_o_atleta_ainda_nao_ve_o_resumo_que_o_professor_escreveu(ctx):
    seg, ant = ctx["seg"], ctx["ant"]
    assert _envia(ctx, "MARCA-SEMANA-18 so o professor le (sintético).", inicio=seg).status_code == 200
    assert _envia(ctx, "MARCA-QUINZENA-18 so o professor le (sintético).", "quinzena", ant).status_code == 200
    # #824 (Meta 19): o atleta dono ve o texto do professor nos resumos; outro atleta recebe o 404 uniforme e nao ve nada
    lista = _req(ctx, "get", "/atletas/1/resumos", "atleta1")
    assert lista.status_code == 200 and lista.headers["cache-control"] == "no-store"
    assert {(i["escopo"], i["periodo_inicio"]) for i in lista.json()["itens"]} == {("semana", str(seg)), ("quinzena", str(ant))}
    assert all(i["do_professor"] for i in lista.json()["itens"]) and "MARCA-" not in lista.text  # a lista nao leva o texto
    um = _req(ctx, "get", f"/atletas/1/resumos/semana/{seg}", "atleta1")
    assert um.status_code == 200 and [f["texto"] for f in um.json()["feedback_professor"]] == ["MARCA-SEMANA-18 so o professor le (sintético)."]
    paths = ctx["client"].get("/openapi.json").json()["paths"]
    assert sorted(p for p in paths if "resumo" in p and "/atletas/" in p) == [
        "/atletas/{atleta_id}/resumos", "/atletas/{atleta_id}/resumos/{escopo}/{periodo_inicio}",
        "/atletas/{atleta_id}/resumos/{escopo}/{periodo_inicio}/visto"]
    assert not [p for p in paths if "/professores/" in p and "resumos" in p]  # nenhuma rota do professor devolve o resumo do atleta
    r = _req(ctx, "post", "/atletas/1/feedback-ia", "atleta1", json={"escopo": "semana", "periodo_inicio": str(seg)})
    assert r.status_code == 200 and r.json()["estado"] == "pronto" and r.json()["origem_texto"] == "ia"  # #822: o botao de periodo existe (provedor falso)
    _sql(ctx, "delete from feedback_ia_periodo")  # o ctx e compartilhado: os testes seguintes partem sem pedido da IA
    _sql(ctx, "delete from uso_ia")
    for url in ("/atletas/1/resumos", f"/atletas/1/resumos/semana/{seg}"):
        r = _req(ctx, "get", url, "atleta2")
        assert r.status_code == 404 and "MARCA-" not in r.text
    # nenhuma resposta do atleta carrega o texto: nem a lista, nem o treino, nem o Inicio, nem a conta
    rotas = ["/atletas/1/atividades", "/atletas/1/inicio/cartoes", "/atletas/1/professores", "/atletas/1/carga", "/atletas/1/semana-padrao",
             "/atletas/1/checkins/pendentes", "/atletas/1/conversas", "/atletas/1/treinos-de-transicao"]
    rotas += [f"/atletas/1/atividades/{i}" for i in range(1, 12)]
    for rota in rotas:
        r = _req(ctx, "get", rota, "atleta1")
        assert r.status_code < 500 and "MARCA-" not in r.text, (rota, r.status_code)
        if rota.startswith("/atletas/1/atividades/"):
            j = r.json()
            assert j["feedback_professor"] == [] and j["feedback_ia"]["estado"] == "nao_pedido", rota
            assert not [t for t in _varre(j) if re.search(r"quinzena|resumo_periodo|resumo_visto", t, re.I)], rota
    # e o professor de volta: o texto esta la, so ele o le
    assert [f["texto"].startswith("MARCA-SEMANA-18") for f in _tela(ctx).json()["feedback_professor"]] == [True]
    assert _apaga(ctx, inicio=seg).status_code == 204 and _apaga(ctx, "quinzena", ant).status_code == 204


def test_as_frases_e_os_textos_do_periodo_nao_tem_segunda_pessoa_nem_pronome(ctx):
    """Spec Parte 4, secoes 5 e 6: frases do resumo e textos fixos do periodo (os herdados da Parte 1 ficam, ver a lista fixa abaixo)."""
    textos = []
    for escopo in ("semana", "quinzena"):
        j = _tela(ctx, escopo).json()
        textos += j["resumo_periodo"]["frases"] + [j["alvo_texto"]] + [p["periodo_texto"] for p in j["periodos"]]
    vazia = _tela(ctx, inicio=ctx["vazia"]).json()
    textos += [vazia["resumo_periodo"]["sem_treinos_texto"], vazia["alvo_texto"]]
    achados = [t for t in textos if PRONOMES.search(t)]
    assert achados == [], achados
    assert ctx["frases_semana"] and ctx["frases_quinzena"]
    # o app: os textos fixos das telas do professor (Parte 4) nao usam "ela/dele/dela" (o app nao tem o genero do aluno).
    app = RAIZ / "apps" / "mobile" / "src"
    arquivos = [app / "componentes" / n for n in ("CartaoResumoPeriodo.tsx", "FolhaPeriodo.tsx", "TelaFeedbackPeriodo.tsx")]
    arquivos += [app / "feedbackProfessor" / "periodo.ts", app / "feedbackProfessor" / "RotaFeedbackPeriodo.tsx"]
    terceira = re.compile(r"\b(ele|ela|eles|elas|dele|dela|deles|delas)\b", re.I)
    herdados = re.compile(r"Seu texto será perdido|o que você escreveu|Seu feedback para|Escreva o seu texto|O seu texto vai à IA|Você ainda não tem")
    lidos = 0
    for arq in arquivos:
        assert arq.exists(), arq
        for n, linha in enumerate(arq.read_text(encoding="utf-8").splitlines(), start=1):
            if linha.lstrip().startswith(("//", "*", "/*", "{/*")):
                continue  # comentario de codigo, nao tela
            codigo = re.sub(r"/\*.*?\*/|//.*$", "", linha)
            for literal in re.findall(r'"([^"\n]{3,})"|`([^`\n]{3,})`', codigo):
                lit = "".join(literal)
                if not re.search(r"[A-Za-zÀ-ú]{3,} [A-Za-zÀ-ú]{2,}", lit) or lit.startswith(("http", "@", "./")):
                    continue
                lidos += 1
                assert not terceira.search(lit), (arq.name, n, lit)  # nenhuma tela do professor supoe o genero do aluno
                if PRONOMES.search(lit):  # segunda pessoa: so os textos herdados da Parte 1, listados na spec
                    assert herdados.search(lit), (arq.name, n, lit)
    assert lidos >= 25, lidos  # o varredor leu os textos de verdade (nao passou por nao achar nada)


# ---------------------------------------------------------------------------------------------------------------------------------
# Passo 11: o rascunho de periodo com o provedor falso
# ---------------------------------------------------------------------------------------------------------------------------------

def test_rascunho_de_semana_e_de_quinzena_vem_do_provedor_falso_e_nao_grava_nem_envia(ctx):
    from app.llm.camada import ProvedorFalso

    antes_p, antes_u = ctx["provedor"].chamadas, _uso(ctx)
    for escopo, inicio in (("semana", ctx["seg"]), ("quinzena", ctx["ant"])):
        r = _rascunho(ctx, escopo, inicio)
        assert r.status_code == 200 and r.headers["cache-control"] == "no-store", r.text
        j = r.json()
        assert j["texto"] == ProvedorFalso.TEXTO_BOM and j["mensagem"] is None and j["motivo"] is None and j["sem_exemplos_texto"] == SEM_EXEMPLOS
    assert ctx["provedor"].chamadas == antes_p + 2 and _uso(ctx) == antes_u + 2  # o provedor falso, em processo: nenhuma rede
    assert _sql(ctx, "select count(*) from feedback_professor") == [(0,)] and _sql(ctx, "select count(*) from feedback_ia_periodo") == [(0,)]
    assert _tela(ctx).json()["feedback_professor"] == [] and _sql(ctx, "select count(*) from feedback_treino") == [(0,)]
    assert _req(ctx, "get", "/atletas/1/resumos", "atleta1").json()["itens"] == []  # o atleta nao ve o rascunho: nada foi gravado


def test_sem_treino_e_periodo_invalido_no_rascunho_nao_gastam_a_cota(ctx):
    antes, chamadas = _uso(ctx), ctx["provedor"].chamadas
    r = _rascunho(ctx, inicio=ctx["vazia"])
    assert r.status_code == 422 and _erro(r) == "periodo_sem_treino" and "não tem treinos" in r.json()["detail"][0]["msg"]
    hoje = ctx["hoje"]
    for inicio in (ctx["seg"] + timedelta(1), hoje - timedelta(days=hoje.weekday()), ctx["velha"]):
        r = _rascunho(ctx, inicio=inicio)
        assert r.status_code == 422 and _erro(r) == "periodo_invalido"
    for corpo in ({"escopo": "semana"}, {"escopo": "semana", "periodo_inicio": str(ctx["seg"]), "atividade_id": 1}):
        r = _req(ctx, "post", "/professores/1/alunos/1/feedbacks/rascunho", "professor1", json=corpo)
        assert r.status_code == 422 and _erro(r) == "alvo_invalido"
    assert _rascunho(ctx, inicio=ctx["seg"], quem="professor2", prof=2).status_code == 404
    assert _rascunho(ctx, inicio=ctx["seg"], quem="atleta1").status_code == 404  # o atleta nao gera rascunho do professor
    assert _uso(ctx) == antes and ctx["provedor"].chamadas == chamadas


def test_rascunho_recusado_sem_provedor_configurado_nao_gasta_a_cota(ctx):
    """O `.env` sem chave: o `Redator` sem provedor (o do passo 11 do guia, sem chamar o Groq). A tela segue com o rascunho disponivel."""
    antes, chamadas = _uso(ctx), ctx["provedor"].chamadas
    ctx["estado"]["configurado"] = False
    try:
        r = _rascunho(ctx, inicio=ctx["seg"])
        assert r.status_code == 200
        assert r.json()["texto"] is None and r.json()["mensagem"] == MSG_RECUSADO and r.json()["motivo"] == "provedor_nao_configurado"
        assert _tela(ctx).json()["rascunho_disponivel"] is True
    finally:
        ctx["estado"]["configurado"] = True
    assert _uso(ctx) == antes and ctx["provedor"].chamadas == chamadas


# ---------------------------------------------------------------------------------------------------------------------------------
# O que vai a IA no rascunho de periodo (o pedido GRAVADO pelo provedor falso)
# ---------------------------------------------------------------------------------------------------------------------------------

def _pacote_do_banco(ctx, escopo, inicio):
    from app.servicos.fatos_periodo_banco import fatos_do_periodo

    with Session(ctx["eng"]) as s:
        return fatos_do_periodo(s, 1, escopo, inicio)


def _confere_recuperacao(fatos, escopo):
    """O bloco `recuperacao` do pedido: so estado, `n`, total e `*_texto` (lista fechada); a quinzena tem 14 noites, a semana 7."""
    bloco = fatos["recuperacao"]
    assert list(fatos)[-1] == "recuperacao" and bloco["estado"] in ("ok", "poucas_noites", "sem_dado")
    assert bloco["medidas"], "o teste semeia noites: o bloco nao e sem_dado"
    for medida in bloco["medidas"]:
        assert set(medida) <= {"medida", "estado", "n", "total", "valor_texto", "normal_texto", "diferenca_texto"}, medida
        assert medida["total"] == (14 if escopo == "quinzena" else 7) and 0 < medida["n"] <= medida["total"]


def test_o_pedido_de_periodo_nao_leva_datas_observacao_sono_vfc_nem_fc_de_repouso(ctx):
    from app.db.models import RecuperacaoDia
    from app.llm import limites_feedback as lim
    from app.llm import prompt_rascunho

    agora = datetime.now(UTC)
    seg = ctx["seg"]
    # dado de saude que existe no banco do atleta 1 e NAO pode ir: a observacao livre do check-in, sono, VFC e FC de repouso
    _sql(ctx, "update checkin_treino set texto = :t, dor = :v, nada_a_relatar = :f where atividade_id in (select id from atividade where atleta_id = 1)",
         t=OBS, v=True, f=False)
    with Session(ctx["eng"]) as s:
        for d in range(-1, 14):
            s.add(RecuperacaoDia(atleta_id=1, origem="garmin_connect", noite=seg + timedelta(days=d), sono_s=29117 + d, vfc_ms=73.37,
                                 fc_repouso_bpm=48, versao_leitura="recuperacao@1", importado_em=agora))
        s.commit()
    for escopo, inicio in (("semana", seg), ("quinzena", ctx["ant"])):
        n = len(ctx["provedor"].pedidos)
        assert _rascunho(ctx, escopo, inicio).status_code == 200
        assert len(ctx["provedor"].pedidos) == n + 1
        sistema, usuario = ctx["provedor"].pedidos[-1]
        assert sistema == prompt_rascunho.TEXTO and prompt_rascunho.VERSAO == "rascunho_prompt@2"
        corpo = json.loads(usuario)
        assert set(corpo) == {"fatos", "exemplos"} and corpo["fatos"] == _pacote_do_banco(ctx, escopo, inicio)  # o pacote da camada, sem mais nada
        assert corpo["fatos"]["versao"] == "fatos_periodo@2" and corpo["fatos"]["periodo"]["escopo"] == escopo
        assert corpo["fatos"]["checkins"]["atalhos"].get("dor", 0) >= 1  # a dor so como contagem
        _confere_recuperacao(corpo["fatos"], escopo)  # #895: a recuperacao vai ao pedido, de lista fechada de campos
        assert len(sistema) + len(usuario) <= lim.PEDIDO_MAX_CARACTERES and len(json.dumps(corpo["fatos"], separators=(",", ":"))) <= lim.PACOTE_MAX_CARACTERES
        tudo = sistema + usuario
        assert OBS not in tudo  # a observacao nunca vai
        assert not re.search(r"29\d{3}|73[.,]37|sono_s|vfc_ms|fc_repouso_bpm|variabilidade|frequ[eê]ncia|mediana|desvio|\"z\"|noite", usuario, re.I), re.findall(r"29\d{3}|73[.,]37", usuario)
        assert not re.search(r"\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}(?!\d)|\d{1,2}/\d{2}/\d{2,4}", usuario)  # nenhuma data
        assert not re.search(r"Fixture|Carlos|Marina|Chat A|Chat B|exemplo\.com|atleta_id|atividade_id|conta_id|professor_id|periodo_inicio", usuario)
        assert not re.search(r"\b(seg|ter|qua|qui|sex|s[aá]b|dom)\b,|janeiro|fevereiro|mar[cç]o|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro", usuario, re.I)
    ctx["pedido_quinzena"] = ctx["provedor"].pedidos[-1]
    ctx["pedido_semana"] = ctx["provedor"].pedidos[-2]
    _sql(ctx, "update checkin_treino set texto = null")  # nao deixa a marca no banco dos testes seguintes


def test_o_pacote_leva_so_as_chaves_que_o_termo_2_descreve(ctx):
    """O `termo@2` conferido contra o que vai a IA (Nina e Caio): cada bloco do pacote tem a sua frase no termo, e o termo nao descreve o que nao vai."""
    r = _req(ctx, "get", "/termo-de-consentimento", "atleta1")
    assert r.status_code == 200 and r.json()["versao"] == TERMO
    termo = r.json()["texto"]
    for pedido in (ctx["pedido_semana"], ctx["pedido_quinzena"]):
        fatos = json.loads(pedido[1])["fatos"]
        frase_do_termo = {  # bloco do `fatos_periodo@1` -> o que o `@2` diz que o resumo leva
            "periodo": "os treinos feitos", "semana_padrao": "a comparação com a sua semana-padrão", "normal": "com o seu normal",
            "carga": "a carga", "forma": "a forma do dia", "checkins": "quantos check-ins e opções rápidas (como dor) você marcou",
            "recuperacao": "o sono, a variabilidade da frequência cardíaca e a frequência cardíaca de repouso do período",
        }
        assert set(fatos) - {"versao"} == set(frase_do_termo), set(fatos)  # nenhum bloco sem frase no termo, nenhuma frase sem bloco
        for bloco, frase in frase_do_termo.items():
            assert frase in termo, (bloco, frase)
    assert "sem datas e sem a observação que você escreveu" in termo  # e o pedido gravado nao tem datas nem observacao (teste anterior)
    # sono, VFC e FC de repouso: o termo diz que o resumo leva (#898) e o pedido os leva, so como estado, n, total e texto pronto (#895)
    assert "O resumo também leva o sono, a variabilidade da frequência cardíaca e a frequência cardíaca de repouso do período" in termo
    assert "poderá incluir" not in termo  # a frase no presente (#898): sem isso a recuperacao nao pode ir ao pedido
    _confere_recuperacao(json.loads(ctx["pedido_quinzena"][1])["fatos"], "quinzena")
    # os exemplos: o termo diz 10, 500 caracteres, so depois da conexao atual, nunca de aluno desconectado (provado no teste dos exemplos)
    for trecho in ("os 10 últimos feedbacks", "até 500 caracteres", "Só entram textos escritos depois da sua conexão atual", "nunca os de aluno desconectado"):
        assert trecho in termo, trecho
    # A frase velha saiu (#826, #869): o termo diz que o resumo do periodo vai a IA a pedido do professor, com os textos de exemplo
    assert "esses resumos ainda não existem" not in termo and "nada deles é enviado hoje" not in termo
    assert "o professor pode escrever o resumo de uma semana ou de uma quinzena" in termo and "junto com os textos dele de exemplo" in termo
    # cada exemplo de treino leva modalidade e tipo no pedido, e o termo diz isso; semana e quinzena levam so o escopo
    assert "Junto de cada exemplo de treino vão a modalidade e o tipo daquele treino, de um aluno dele (que pode ser você), sem nome, sem identificação e sem data" in termo and "(de treino, de semana e de quinzena)" in termo
    assert "Hoje o aplicativo ainda não mostra esses resumos a você" not in termo  # saiu em 23/12/2026 (decisao do Angelo, #888)


# ---------------------------------------------------------------------------------------------------------------------------------
# Passo 10: os 10 exemplos de qualquer escopo, sem aluno desconectado
# ---------------------------------------------------------------------------------------------------------------------------------

def test_dez_exemplos_de_qualquer_escopo_e_o_aluno_desconectado_sai_do_pedido(ctx):
    seg, ant = ctx["seg"], ctx["ant"]
    _sql(ctx, "delete from feedback_professor")
    assert _exemplos(ctx) == []
    envios = [("treino", None, a, 1) for a in (1, 2, 3, 4)] + [("semana", seg, None, 1), ("semana", ant, None, 1), ("quinzena", ant, None, 1)]
    envios += [("treino", None, a, 2) for a in (12, 13, 14, 15, 16)] + [("semana", seg, None, 2)]
    for i, (escopo, inicio, atividade, aluno) in enumerate(envios, start=1):
        extra = {"atividade_id": atividade} if atividade else {}
        r = _envia(ctx, f"Feedback sintetico {i:02d} do aluno {aluno}.", escopo, inicio, aluno=aluno, **extra)
        assert r.status_code == 200, (i, r.text)
    assert len(envios) == 13 and _tela(ctx).json()["sem_exemplos_texto"] is None
    ex = _exemplos(ctx)
    assert len(ex) == 10 and ex[0].startswith("Feedback sintetico 04") and ex[-1].startswith("Feedback sintetico 13")  # os 3 primeiros ficam de fora
    assert ex == sorted(ex) and any("do aluno 2" in e for e in ex)
    n = len(ctx["provedor"].pedidos)
    assert _rascunho(ctx, inicio=seg).status_code == 200 and _rascunho(ctx, "quinzena", ant).status_code == 200
    for sistema, usuario in ctx["provedor"].pedidos[n:]:
        itens = json.loads(usuario)["exemplos"]
        assert len(itens) == 10 and all(len(i["texto"]) <= 500 for i in itens)
        for i in itens:  # so texto e rotulo: treino leva a modalidade e o tipo daquele treino; semana e quinzena, so o escopo
            assert set(i) == ({"escopo", "modalidade", "tipo", "texto"} if i["escopo"] == "treino" else {"escopo", "texto"}), i
        assert {i["escopo"] for i in itens} == {"treino", "semana", "quinzena"}  # os de periodo contam
        assert not re.search(r"atleta_id|atividade_id|periodo_inicio|\d{4}-\d{2}-\d{2}|Fixture", usuario)
    # desconectar o atleta 2: nenhum texto dele chega ao pedido; o atleta 2 segue vendo o que recebeu
    assert _req(ctx, "delete", "/professores/1/alunos/2", "professor1").status_code == 204
    ex = _exemplos(ctx)
    assert len(ex) == 7 and all("do aluno 1" in e for e in ex)
    n = len(ctx["provedor"].pedidos)
    assert _rascunho(ctx, inicio=seg).status_code == 200
    enviado = ctx["provedor"].pedidos[-1][0] + ctx["provedor"].pedidos[-1][1]
    assert "do aluno 2" not in enviado and len(json.loads(ctx["provedor"].pedidos[-1][1])["exemplos"]) == 7 and len(ctx["provedor"].pedidos) == n + 1
    assert _tela(ctx, aluno=2).status_code == 404 and _rascunho(ctx, aluno=2, inicio=seg).status_code == 404
    ver = _req(ctx, "get", "/atletas/2/atividades/12", "atleta2").json()["feedback_professor"]
    assert [f["texto"] for f in ver] == ["Feedback sintetico 08 do aluno 2."]
    # reconectar: o professor volta a ver e a editar (inclusive a semana), mas o texto antigo nao volta a ser exemplo
    assert _conecta(ctx, 2, "Chat B de novo")["termo_versao"] == TERMO
    s2 = _tela(ctx, aluno=2)
    assert s2.status_code == 200 and [p["periodo_inicio"] for p in s2.json()["periodos_enviados"]] == [str(seg)]
    assert _envia(ctx, "Semana do atleta 2 editada depois da reconexao (sintetico).", inicio=seg, aluno=2).status_code == 200
    ex = _exemplos(ctx)
    assert len(ex) == 7 and all("do aluno 1" in e for e in ex) and not [e for e in ex if "reconexao" in e]  # editar nao reenvia
    n = len(ctx["provedor"].pedidos)
    assert _rascunho(ctx, inicio=seg).status_code == 200
    assert "do aluno 2" not in ctx["provedor"].pedidos[n][1]
    assert _apaga(ctx, inicio=seg, aluno=2).status_code == 204  # apagar e enviar de novo e um envio novo, depois do consentimento vivo
    assert _envia(ctx, "Feedback sintetico 99 do aluno 2.", inicio=seg, aluno=2).status_code == 200
    assert "Feedback sintetico 99 do aluno 2." in _exemplos(ctx)


# ---------------------------------------------------------------------------------------------------------------------------------
# O 429: por ultimo (depois dele o Carlos nao pede rascunho por uma hora)
# ---------------------------------------------------------------------------------------------------------------------------------

def test_o_limite_de_10_por_hora_e_um_so_para_treino_e_periodo(ctx):
    seg, ant = ctx["seg"], ctx["ant"]
    usados = _uso(ctx)
    assert 0 < usados < 10
    status = []
    for i in range(10 - usados):  # treino e periodo somam
        r = _rascunho(ctx, "treino", None, atividade_id=3) if i % 2 == 0 else _rascunho(ctx, "quinzena", ant)
        status.append(r.status_code)
    assert status == [200] * (10 - usados) and _uso(ctx) == 10, status
    for r in (_rascunho(ctx, inicio=seg), _rascunho(ctx, "quinzena", ant), _rascunho(ctx, "treino", None, atividade_id=3)):
        assert r.status_code == 429 and r.headers["cache-control"] == "no-store"
        j = r.json()
        assert j["detail"] == "Você pediu 10 rascunhos na última hora." and re.fullmatch(r"Tente de novo em \d+ minutos?\.", j["espere_texto"])
        assert int(r.headers["retry-after"]) == j["espere_s"] > 0
    assert _uso(ctx) == 10  # o 429 nao gasta
    # escrever, editar e apagar seguem livres, e o `429` e da conta do Carlos: a Marina nao e afetada (nao tem alunos aqui, so o 404 de sempre)
    assert _tela(ctx).status_code == 200 and _envia(ctx, "Escrever segue livre (sintético).", inicio=seg).status_code == 200
    assert _apaga(ctx, inicio=seg).status_code == 204
    assert _rascunho(ctx, inicio=seg, quem="professor2", prof=2).status_code == 404  # a conta dela segue livre: 404 do vinculo, nao 429


def test_excluir_a_conta_do_atleta_apaga_os_textos_de_semana_e_quinzena_dele(ctx):
    seg, ant = ctx["seg"], ctx["ant"]
    assert _envia(ctx, "Semana do atleta 2 para a exclusao (sintético).", inicio=seg, aluno=2).status_code == 200
    assert _envia(ctx, "Quinzena do atleta 2 para a exclusao (sintético).", "quinzena", ant, aluno=2).status_code == 200
    assert _envia(ctx, "Semana do atleta 1 que fica (sintético).", inicio=seg).status_code == 200
    assert _sql(ctx, "select count(*) from feedback_professor where atleta_id = 2 and escopo in ('semana', 'quinzena')")[0][0] == 2
    ativ2 = [i for (i,) in _sql(ctx, "select id from atividade where atleta_id = 2")]
    insp = inspect(ctx["eng"])
    por_atividade = [t for t in insp.get_table_names() if t != "atividade" and "atividade_id" in {c["name"] for c in insp.get_columns(t)}]
    assert ativ2 and "checkin_sugestao_garmin" in por_atividade  # a tabela da 0024 entra na varredura (pendente da QA da Meta 17)
    registro = ctx["base"] / "exclusoes.jsonl"
    r = _roda(["-m", "worker.excluir_conta", "excluir", "--atleta", "2", "--confirmar", "2", "--registro", str(registro)], ctx["env"])
    assert "feedback_professor: apagadas=" in r.stdout
    for t in por_atividade:
        assert _sql(ctx, f"select count(*) from {t} where atividade_id in ({','.join(map(str, ativ2))})") == [(0,)], t
    for t in [t for t in insp.get_table_names() if t != "atleta" and "atleta_id" in {c["name"] for c in insp.get_columns(t)}]:
        assert _sql(ctx, f"select count(*) from {t} where atleta_id = 2") == [(0,)], t  # nenhuma tabela guarda linha do atleta excluido
    assert _sql(ctx, "select count(*) from feedback_professor where atleta_id = 1 and escopo = 'semana' and periodo_inicio = :s", s=seg.isoformat()) == [(1,)]  # so o atleta 2 saiu
    assert _tela(ctx, aluno=2).status_code == 404 and [a["atleta_id"] for a in _req(ctx, "get", "/professores/1/alunos", "professor1").json()] == [1]
    assert not [e for e in _exemplos(ctx) if "do atleta 2" in e]
    ctx["client"].cookies.clear()
    assert _apaga(ctx, inicio=seg).status_code == 204


def test_nada_de_texto_de_feedback_nem_dado_de_saude_nos_logs(ctx):
    vazou = [linha for linha in ctx["log"].linhas
             if re.search(r"Feedback sintetico|MARCA-|Semana regular|Quinzena de retomada|para a exclusao|Antigo editado|OBSERVACAO-SINTETICA|texto sint", linha)]
    assert vazou == []
