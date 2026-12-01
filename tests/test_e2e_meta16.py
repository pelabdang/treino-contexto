"""QA de ponta a ponta da Meta 16, a ficha do aluno e o chat do professor (issue #711; #700 a #713 e #727).

Segue `docs/produto/meta-16-como-rodar.md` (PR #739): migracoes (alembic, ate o head) -> `worker.carregar_professor` (dois professores)
-> `worker.carregar_chat` (os atletas `Chat A` e `Chat B`) -> `carregar_professor` de novo com o atleta sem treino -> contas pelo comando
de verdade (`worker.conta criar`) -> `POST /sessao` de cada um (sessoes separadas, um token por pessoa) -> convites e conexoes por codigo
-> a ficha, os `404`, os textos neutros, o chat do professor (provedor falso do `.env` e o de roteiro), o check-in sem prazo, desfazer e
a exclusao da conta (comando `worker.excluir_conta` de verdade) e os logs sem o par professor e aluno.

Um teste por item do criterio de pronto da Meta 16 (`docs/produto/roadmap.md`). Por padrao num SQLite temporario; com
`E2E_META16_DATABASE_URL` (um Postgres VAZIO, banco proprio: nunca o do dia a dia) roda no Postgres de verdade.
So dado sintetico; sem rede (guarda de socket no processo e nos subprocessos). O Groq NAO e chamado (a rodada dele e a #712).
Os testes seguem a ordem do arquivo e dividem o mesmo banco, entao a ordem importa.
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
SENHA = "senha-sintetica-16"
TERMO = "termo@1"

if str(API) not in sys.path:
    sys.path.insert(0, str(API))

IDENTIDADE = """{
  "assessoria": "Assessoria Fixture Meta 16",
  "professores": [{"nome": "Carlos Fixture"}, {"nome": "Marina Fixture"}],
  "professor_do_piloto": "Carlos Fixture",
  "atletas": %s
}
"""
SEM_TREINO = '[{"nome": "Atleta Fixture Sem Treino", "vinculos": []}]'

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


def _roda(args, env, cwd=API, entrada=None):
    r = subprocess.run([sys.executable, *args], env=env, cwd=cwd, capture_output=True, text=True, input=entrada)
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
    from app.config import Settings
    from app.db.session import get_session
    from app.llm.camada import ProvedorFalso, Redator, criar_redator
    from app.main import app
    from app.rotas.chat import get_redator

    base = tmp_path_factory.mktemp("e2e_meta16")
    guarda = base / "guarda"
    guarda.mkdir()
    (guarda / "sitecustomize.py").write_text(GUARDA, encoding="utf-8")
    fx = base / "fx"
    fx.mkdir()
    (fx / "identidade.json").write_text(IDENTIDADE % "[]", encoding="utf-8")
    url = os.environ.get("E2E_META16_DATABASE_URL") or f"sqlite:///{base / 'treino.db'}"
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
    assert "professores=2 atletas=0 vinculos=0" in carga.stdout, carga.stdout
    chat = _roda(["-m", "worker.carregar_chat"], env)
    assert "atletas=2 treinos=16" in chat.stdout and "atleta_a=1  atleta_b=2" in chat.stdout, chat.stdout
    (fx / "identidade.json").write_text(IDENTIDADE % SEM_TREINO, encoding="utf-8")
    carga = _roda(["-m", "worker.carregar_professor", "--fixtures", str(fx)], env)
    assert "professores=2 atletas=1 vinculos=0" in carga.stdout, carga.stdout
    quem = {"professor1": ("professor", 1), "professor2": ("professor", 2), "atleta1": ("atleta", 1), "atleta2": ("atleta", 2),
            "atleta3": ("atleta", 3)}
    for email, (papel, i) in quem.items():
        c = _roda(["-m", "worker.conta", "criar", "--email", f"{email}@exemplo.com", f"--{papel}", str(i), "--senha-stdin"], env, entrada=SENHA)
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
    log = _Log()
    raiz = logging.getLogger()
    nivel = raiz.level
    raiz.setLevel(logging.DEBUG)
    raiz.addHandler(log)
    try:
        yield {"client": TestClient(app, raise_server_exceptions=False), "eng": eng, "prov": prov, "modo": modo, "env": env,
               "tokens": {}, "codigos": [], "log": log, "base": base, "perguntas_prof": []}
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


def _roteiro(ctx, *itens):
    """Liga o provedor falso de roteiro (o 'modelo' faz o que o teste mandar); sem argumentos volta ao do `.env`."""
    ctx["modo"]["roteiro"] = bool(itens)
    ctx["prov"]["falso"].roteiro = list(itens)


def _chamada(nome, args, id_="c1"):
    from app.llm.camada import ChamadaFerramenta, RespostaConversa

    return RespostaConversa(chamadas=(ChamadaFerramenta(id_, nome, args),))


def _get(ctx, quem, rota):
    return ctx["client"].get(rota, headers=_h(ctx, quem))


def _ficha(ctx, rota, quem="professor1", prof=1, aluno=1):
    return _get(ctx, quem, f"/professores/{prof}/alunos/{aluno}/{rota}")


def _pergunta_prof(ctx, texto, aluno=1, quem="professor1", prof=1, status=201):
    r = ctx["client"].post(f"/professores/{prof}/alunos/{aluno}/conversas", json={"pergunta": texto}, headers=_h(ctx, quem))
    assert r.status_code == status, (r.status_code, r.text[:300])
    if status == 201:
        ctx["perguntas_prof"].append(r.json()["id"])
    return r.json()


def _pergunta_atleta(ctx, atleta, texto, status=201):
    r = ctx["client"].post(f"/atletas/{atleta}/conversas", json={"pergunta": texto}, headers=_h(ctx, f"atleta{atleta}"))
    assert r.status_code == status, (r.status_code, r.text[:300])
    return r.json()


def _ultima(j):
    return j["mensagens"][-1]


def _texto_ultima(j):
    m = _ultima(j)
    return {k: m[k] for k in ("estado", "motivo", "texto")}


def _chamadas_gravadas(ctx, conversa):
    g = _sql(ctx, "select chamadas_ferramenta from mensagem where conversa_id = :c", c=conversa)[0][0]
    return json.loads(g) if isinstance(g, str) else g


def _conecta(ctx, atleta, etiqueta):
    r = ctx["client"].post("/professores/1/convites", json={"etiqueta": etiqueta}, headers=_h(ctx, "professor1"))
    assert r.status_code == 201, r.text
    cod = r.json()["codigo"]
    ctx["codigos"].append(cod)
    c = ctx["client"].post(f"/atletas/{atleta}/convites/consulta", json={"codigo": cod}, headers=_h(ctx, f"atleta{atleta}"))
    assert c.status_code == 200 and c.json()["professor"]["nome"] == "Carlos Fixture", c.text
    a = ctx["client"].post(f"/atletas/{atleta}/conexoes", json={"codigo": cod, "termo_versao": TERMO}, headers=_h(ctx, f"atleta{atleta}"))
    assert a.status_code == 201 and a.json()["professor_id"] == 1, a.text


def _varre(o):
    """Todos os textos (valores string) de um corpo JSON."""
    if isinstance(o, str):
        yield o
    elif isinstance(o, dict):
        for v in o.values():
            yield from _varre(v)
    elif isinstance(o, list):
        for v in o:
            yield from _varre(v)


# ---------------------------------------------------------------------------------------------------------------------------------
# Passos 1 a 4 do guia: banco, carga, contas, sessoes separadas
# ---------------------------------------------------------------------------------------------------------------------------------

def test_banco_na_0022_e_a_carga_do_guia(ctx):
    (versao,), = _sql(ctx, "select version_num from alembic_version")
    assert versao >= "0022"
    assert sorted(n for (n,) in _sql(ctx, "select nome from professor")) == ["Carlos Fixture", "Marina Fixture"]
    assert [n for (n,) in _sql(ctx, "select nome from atleta order by id")] == [
        "Atleta Fixture Chat A", "Atleta Fixture Chat B", "Atleta Fixture Sem Treino"]
    assert _sql(ctx, "select count(*) from atividade where atleta_id = 3") == [(0,)]
    assert _sql(ctx, "select count(*) from vinculo_professor_atleta") == [(0,)]
    # nada de dado real: so valores sinteticos
    assert all(e.endswith("@exemplo.com") for (e,) in _sql(ctx, "select email from conta"))


def test_cada_pessoa_tem_a_sua_sessao_e_toda_rota_nova_exige_sessao(ctx):
    c = ctx["client"]
    for quem, papel, chave, valor in (("professor1", "professor", "professor_id", 1), ("professor2", "professor", "professor_id", 2),
                                       ("atleta1", "atleta", "atleta_id", 1), ("atleta2", "atleta", "atleta_id", 2)):
        r = c.post("/sessao", json={"email": f"{quem}@exemplo.com", "senha": SENHA})
        assert r.status_code == 200
        j = r.json()
        assert (j["papel"], j[chave], j["troca_de_senha_obrigatoria"]) == (papel, valor, False)
        c.cookies.clear()
    assert len({_h(ctx, q)["Authorization"] for q in ("professor1", "professor2", "atleta1", "atleta2", "atleta3")}) == 5
    base = "/professores/1/alunos/1"
    for metodo, rota, corpo in (
        ("get", f"{base}/resumo", None), ("get", f"{base}/treinos", None), ("get", f"{base}/treinos/1", None),
        ("get", f"{base}/semana-padrao", None), ("get", "/professores/1/caixa-do-dia", None),
        ("get", f"{base}/chat/perguntas-prontas", None), ("get", f"{base}/conversas", None),
        ("post", f"{base}/conversas", {"pergunta": "oi?"}), ("get", f"{base}/conversas/1", None),
        ("post", f"{base}/conversas/1/mensagens", {"pergunta": "oi?"}), ("delete", f"{base}/conversas/1", None),
    ):
        r = getattr(c, metodo)(rota, **({"json": corpo} if corpo is not None else {}))
        assert r.status_code == 401, (rota, r.status_code)


# ---------------------------------------------------------------------------------------------------------------------------------
# Passo 5: conexao por codigo (o professor gera, cada atleta aceita na sua sessao)
# ---------------------------------------------------------------------------------------------------------------------------------

def test_o_professor_conecta_os_tres_atletas_por_codigo(ctx):
    _conecta(ctx, 1, "Chat A")
    _conecta(ctx, 2, "Chat B")
    _conecta(ctx, 3, "Sem Treino")
    j = _get(ctx, "professor1", "/professores/1/alunos").json()
    assert [a["atleta_id"] for a in j] == [1, 2, 3]
    assert all(re.match(r"^Conectado desde \d\d/\d\d/\d\d$", a["conectado_texto"]) for a in j)
    assert j[0]["ultimo_treino_texto"].startswith("Último treino: ") and j[2]["ultimo_treino_texto"] == "Sem treino em 14 dias"
    assert len(j[2]["ultimo_treino_texto"]) == 21
    assert _get(ctx, "professor2", "/professores/2/alunos").json() == []  # a Marina nao ve nenhum


# ---------------------------------------------------------------------------------------------------------------------------------
# Passo 6: a ficha (so para aluno visivel)
# ---------------------------------------------------------------------------------------------------------------------------------

def test_ficha_resumo_dos_ultimos_14_dias(ctx):
    r = _ficha(ctx, "resumo")
    assert r.status_code == 200
    j = r.json()
    assert j["nome"] == "Atleta Fixture Chat A" and j["periodo_texto"] == "Últimos 14 dias" and j["sem_treinos"] is False
    assert j["conectado_texto"].startswith("Conectado desde ") and j["ultimo_treino_texto"].startswith("Último treino: ")
    assert len(j["checkins_recentes"]) == 4  # 4 no periodo, como no guia
    assert set(j["checkins_recentes"][0]) >= {"atividade_id", "data_texto", "pse_texto", "sensacao_texto", "atalhos", "observacao_texto"}
    # o estado "sem dado" da tela (fixtures sem FC de repouso nem maxima), nao um erro
    assert j["carga"]["aviso"] == "sem_carga_calculada" and j["carga"]["totais"]["por_motivo"]["sem_dados_saude"] == 11
    assert j["recuperacao"]["estado"] == "sem_dados"
    assert "evolucao" not in json.dumps(j, ensure_ascii=False).lower()


def test_ficha_treinos_um_treino_e_semana(ctx):
    t = _ficha(ctx, "treinos")
    assert t.status_code == 200
    j = t.json()
    assert j["limite"] == 20 and len(j["itens"]) == 11
    assert {i["checkin_estado"] for i in j["itens"][:1]} == {"feito"} and j["itens"][0]["feedback_estado"] == "pendente"
    ids = [i["atividade_id"] for i in j["itens"]]
    assert ids == [i["atividade_id"] for i in _get(ctx, "atleta1", "/atletas/1/atividades").json()["itens"]]  # o mesmo corpo da lista do atleta
    um = _ficha(ctx, "treinos/1")
    assert um.status_code == 200
    u = um.json()
    assert u["atividade_id"] == 1 and u["checkin"] is not None and "esforcos" in u and u["carga"]["estado"] == "sem_carga"
    assert u["linha_base"]["versao"] == "linha_base@3"
    assert u["linha_base"]["metricas"][0]["estado"] == "aprendendo"
    assert u["linha_base"]["metricas"][0]["texto"] == "4 de 8 treinos do tipo leve nas últimas 12 semanas."
    s = _ficha(ctx, "semana-padrao")
    assert s.status_code == 200 and s.json()["vigente"] is None and s.json()["vigencias"] == []


def test_ficha_do_aluno_sem_treino_e_caixa_do_dia_v3(ctx):
    r = _ficha(ctx, "resumo", aluno=3).json()
    assert r["sem_treinos"] is True and r["ultimo_treino_texto"] == "Sem treino em 14 dias" and r["checkins_recentes"] == []
    assert r["sem_treinos_texto"] == "Ainda não há treinos. Quando o primeiro for sincronizado, ele aparece aqui."
    t = _ficha(ctx, "treinos", aluno=3).json()
    assert t["itens"] == []
    cx = _get(ctx, "professor1", "/professores/1/caixa-do-dia").json()
    assert cx["versao"] == "atencao@3"
    assert [(a["atleta_id"], a["nome"]) for a in cx["alunos"]] == [
        (1, "Atleta Fixture Chat A"), (2, "Atleta Fixture Chat B"), (3, "Atleta Fixture Sem Treino")]
    assert all(a["sem_motivo"] and a["texto_sem_motivo"] == "Nada a destacar nos últimos 7 dias." for a in cx["alunos"])


# ---------------------------------------------------------------------------------------------------------------------------------
# Passo 8: escopo, o mesmo 404
# ---------------------------------------------------------------------------------------------------------------------------------

NAO_ENCONTRADO = {"detail": [{"loc": ["path", "atleta_id"], "msg": "atleta não encontrado", "type": "atleta_nao_encontrado"}]}
SO_FICHA = ("resumo", "treinos", "treinos/1", "semana-padrao", "chat/perguntas-prontas", "conversas")


def test_aluno_de_outro_professor_ou_inexistente_da_o_mesmo_404_byte_a_byte(ctx):
    inexistente = _ficha(ctx, "resumo", aluno=999)
    assert inexistente.status_code == 404 and inexistente.json() == NAO_ENCONTRADO
    for rota in SO_FICHA:
        de_outro = _ficha(ctx, rota, quem="professor2", prof=2, aluno=1)  # a Marina no aluno do Carlos
        ref = _ficha(ctx, rota, aluno=999)
        assert (de_outro.status_code, de_outro.content) == (404, ref.content), rota  # byte a byte igual ao aluno que nao existe
        assert de_outro.json() == NAO_ENCONTRADO, rota
    r = ctx["client"].post("/professores/2/alunos/1/conversas", json={"pergunta": "Como foi?"}, headers=_h(ctx, "professor2"))
    assert r.status_code == 404 and r.json() == NAO_ENCONTRADO
    assert _sql(ctx, "select count(*) from conversa where dono_papel = 'professor'") == [(0,)]


def test_id_de_outro_professor_na_url_e_o_atleta_nas_rotas_do_professor(ctx):
    for quem, rota in (("professor2", "/professores/1/alunos/1/resumo"), ("professor1", "/professores/2/alunos/1/resumo"),
                       ("professor2", "/professores/1/alunos"), ("professor2", "/professores/1/caixa-do-dia")):
        r = _get(ctx, quem, rota)
        assert r.status_code == 404 and r.json()["detail"][0]["type"] == "professor_inexistente", rota
    for rota in ("resumo", "treinos", "treinos/1", "semana-padrao", "chat/perguntas-prontas", "conversas"):
        r = _get(ctx, "atleta1", f"/professores/1/alunos/1/{rota}")  # a atleta na rota do professor
        assert r.status_code == 404, rota
        assert _get(ctx, "atleta2", f"/professores/1/alunos/1/{rota}").status_code == 404, rota
    assert ctx["client"].post("/professores/1/alunos/1/conversas", json={"pergunta": "oi?"}, headers=_h(ctx, "atleta1")).status_code == 404


def test_o_professor_nas_rotas_do_atleta_e_sem_evolucao_nem_conversas_do_atleta(ctx):
    for rota in ("/atletas/1/atividades", "/atletas/1/atividades/1", "/atletas/1/evolucao", "/atletas/1/conversas", "/atletas/1/checkins/pendentes",
                 "/atletas/1/chat/perguntas-prontas", "/atletas/1/semana-padrao"):
        r = _get(ctx, "professor1", rota)
        assert r.status_code == 404, (rota, r.status_code)
    from app.main import app

    caminhos = list(app.openapi()["paths"])
    prof = [p for p in caminhos if p.startswith("/professores/")]
    assert not [p for p in prof if "evolucao" in p.lower()], "o professor nao tem rota da Evolucao"
    assert not [p for p in prof if "/atletas/" in p]
    # as conversas do atleta ficam em outra rota: nem a lista do professor traz uma conversa de atleta
    assert _get(ctx, "professor1", "/professores/1/alunos/1/conversas").json()["conversas"] == []


# ---------------------------------------------------------------------------------------------------------------------------------
# Passo 7: textos neutros para o professor, texto do aluno intacto
# ---------------------------------------------------------------------------------------------------------------------------------

def _livres(o, chave=None):
    """O que o aluno escreveu (texto do check-in e observacao): sai como foi escrito, nao se confere por pronome."""
    if isinstance(o, dict):
        for k, v in o.items():
            if k in ("observacao_texto", "observacao") and isinstance(v, str):
                yield v
            elif k == "checkin" and isinstance(v, dict) and isinstance(v.get("texto"), str):
                yield v["texto"]
            yield from _livres(v, k)
    elif isinstance(o, list):
        for v in o:
            yield from _livres(v, chave)


PRONOME = re.compile(r"\b(você|voce|seu|sua|seus|suas|teu|tua|vc)\b", re.IGNORECASE)


def test_textos_neutros_para_o_professor_e_o_do_atleta_intacto(ctx):
    a = _get(ctx, "atleta1", "/atletas/1/atividades/1").json()
    p = _ficha(ctx, "treinos/1").json()
    assert "no seu perfil" in a["carga"]["texto"] and "Sem a FC de repouso e a máxima" in a["carga"]["texto"]
    assert p["carga"]["texto"] == a["carga"]["texto"].replace("no seu perfil", "no perfil do aluno")
    assert p["carga"]["texto"].startswith("Sem a FC de repouso e a máxima no perfil do aluno")
    # nenhuma rota de leitura do professor fala em "voce" ou "seu"
    lidas = 0
    for al in (1, 2, 3):
        ids = [i["atividade_id"] for i in _ficha(ctx, "treinos", aluno=al).json()["itens"]]
        for rota in ("resumo", "treinos", "semana-padrao", *[f"treinos/{i}" for i in ids]):
            j = _ficha(ctx, rota, aluno=al)
            assert j.status_code == 200, (rota, al)
            lidas += 1
            # o que o aluno escreveu (o texto livre do check-in) nao se reescreve; tudo o mais e da API
            corpo = j.json()
            livres = set(_livres(corpo))
            ruins = [t for t in _varre(corpo) if PRONOME.search(t) and t not in livres]
            assert not ruins, (rota, al, ruins[:3])
    assert lidas >= 3 * 3 + 11 + 5  # 16 treinos e as 3 telas de cada aluno
    # mesmo numero, so mudam as palavras
    assert {k: v for k, v in p["carga"].items() if k != "texto"} == {k: v for k, v in a["carga"].items() if k != "texto"}


# ---------------------------------------------------------------------------------------------------------------------------------
# Passo 9 (parte 1): perguntas prontas e o provedor falso do .env
# ---------------------------------------------------------------------------------------------------------------------------------

def test_perguntas_prontas_do_professor_sem_nome_nem_genero(ctx):
    j1 = _ficha(ctx, "chat/perguntas-prontas").json()
    assert j1["versao"] == "perguntas_prontas_professor@1"
    assert j1["perguntas"][:3] == ["Como foi o último treino do aluno?", "Como foi a semana do aluno?",
                                    "Qual é o normal do aluno nos treinos leves de corrida?"]
    assert _ficha(ctx, "chat/perguntas-prontas").json() == j1  # ordem estavel
    j2 = _ficha(ctx, "chat/perguntas-prontas", aluno=2).json()["perguntas"]
    assert "Como foi o último treino de ciclismo do aluno?" in j2
    j3 = _ficha(ctx, "chat/perguntas-prontas", aluno=3).json()["perguntas"]
    assert j3 == ["Quais foram os últimos treinos do aluno?", "Como foi o último treino do aluno?", "Como está a forma do aluno hoje?"]
    for p in (*j1["perguntas"], *j2, *j3):
        assert "aluno" in p and not re.search(r"Chat|Fixture|\bele\b|\bela\b|\bdele\b|\bdela\b", p) and len(p) <= 60, p
    ctx["prontas1"] = j1["perguntas"]


def test_perguntar_com_o_provedor_falso_do_env_e_o_fluxo(ctx):
    _roteiro(ctx)
    j = _pergunta_prof(ctx, "Como foi o último treino do aluno?")
    m = _ultima(j)
    assert m["estado"] == "respondida" and m["texto"]
    assert any(link.get("texto") == "Abrir treino" or "Abrir treino" in json.dumps(link, ensure_ascii=False) for link in m["links"])
    # a conversa e a mensagem ficam no banco como do professor, com o atleta_id
    assert _sql(ctx, "select dono_papel, atleta_id from conversa where id = :c", c=j["id"]) == [("professor", 1)]
    # a lista do professor traz so a dele; a do atleta continua vazia
    assert [x["id"] for x in _get(ctx, "professor1", "/professores/1/alunos/1/conversas").json()["conversas"]] == [j["id"]]
    assert _get(ctx, "atleta1", "/atletas/1/conversas").json()["conversas"] == []
    assert ctx["client"].get(f"/professores/1/alunos/1/conversas/{j['id']}", headers=_h(ctx, "professor2")).status_code == 404
    # o professor pergunta sobre o aluno 2 uma vez (a exclusao da conta usa esta conversa no fim)
    j2 = _pergunta_prof(ctx, "Como foi a semana do aluno?", aluno=2)
    ctx["conversa_aluno2"] = j2["id"]


def test_a_atleta_ganha_tres_conversas_proprias(ctx):
    _roteiro(ctx)
    for t in ("Como foi o meu último treino?", "Como foi a minha semana?", "Qual é o meu normal?"):
        assert _ultima(_pergunta_atleta(ctx, 1, t))["estado"] == "respondida"
    assert _sql(ctx, "select count(*) from conversa where dono_papel = 'atleta' and atleta_id = 1") == [(3,)]


# ---------------------------------------------------------------------------------------------------------------------------------
# Passo 10: check-in de treino antigo, sem prazo
# ---------------------------------------------------------------------------------------------------------------------------------

def test_o_treino_antigo_aparece_em_sem_checkin_e_nao_no_inicio(ctx):
    c = ctx["client"]
    ha = _h(ctx, "atleta1")
    antes = _get(ctx, "atleta1", "/atletas/1/atividades/11").json()
    assert antes["checkin"] is not None
    assert c.delete("/atletas/1/atividades/11/checkin", headers=ha).status_code == 204
    lista = _get(ctx, "atleta1", "/atletas/1/atividades?limite=50").json()
    assert lista["sem_checkin_total"] == 1 and lista["sem_checkin_texto"] == "1 treino sem check-in"
    t = _get(ctx, "atleta1", "/atletas/1/atividades/11").json()
    assert t["checkin"] is None and t["checkin_aberto"] is True and t["checkin_tardio"] is True
    assert re.match(r"^Este treino foi em \d\d/\d\d\. Responda pelo que você lembra\.$", t["checkin_tardio_texto"])
    # Inicio (padrao 7 dias): so os recentes. A lista "Sem check-in" (dias=3650): o antigo entra
    inicio = _get(ctx, "atleta1", "/atletas/1/checkins/pendentes").json()
    assert inicio["dias"] == 7 and inicio["pendentes"] == [] and inicio["total"] == 0
    todos = _get(ctx, "atleta1", "/atletas/1/checkins/pendentes?dias=3650").json()
    assert todos["total"] == 1 and todos["pendentes"][0]["atividade_id"] == 11
    assert todos["pendentes"][0]["checkin_tardio"] is True and todos["pendentes"][0]["checkin_tardio_texto"].startswith("Este treino foi em ")
    ctx["texto_tardio"] = "Dor leve na panturrilha (texto sintético)."


def test_registrar_depois_marca_tardio_sem_fora_do_prazo(ctx):
    r = ctx["client"].put("/atletas/1/atividades/11/checkin", headers=_h(ctx, "atleta1"),
                          json={"pse": 7, "sensacao": 2, "nada_a_relatar": False, "atalhos": ["dor"], "texto": ctx["texto_tardio"]})
    assert r.status_code == 200, r.text
    assert r.json()["tardio"] is True  # o app escreve "Registrado depois"
    assert "fora_do_prazo" not in r.text
    lista = _get(ctx, "atleta1", "/atletas/1/atividades?limite=50").json()
    assert lista["sem_checkin_total"] == 0
    t = _get(ctx, "atleta1", "/atletas/1/atividades/11").json()
    assert t["checkin_tardio"] is False and t["checkin"]["tardio"] is True
    # um treino recente nao e tardio
    assert _get(ctx, "atleta1", "/atletas/1/atividades/1").json()["checkin"]["tardio"] is False


def test_o_professor_le_o_checkin_tardio_como_o_aluno_escreveu(ctx):
    p = _ficha(ctx, "treinos/11").json()
    c = p["checkin"]
    assert c["tardio"] is True and c["texto"] == ctx["texto_tardio"]  # intacto: "panturrilha" e sem reescrita
    assert [a["chave"] if isinstance(a, dict) else a for a in c["atalhos"]] == ["dor"]
    assert _get(ctx, "atleta1", "/atletas/1/atividades/11").json()["checkin"]["texto"] == c["texto"]
    ctx["prontas_depois"] = _ficha(ctx, "chat/perguntas-prontas").json()["perguntas"]
    assert not any("Panturrilha" in x or "panturrilha" in x for x in ctx["prontas_depois"])  # o texto livre nao vira pergunta


# ---------------------------------------------------------------------------------------------------------------------------------
# Passo 9 (parte 2): o chat com roteiro
# ---------------------------------------------------------------------------------------------------------------------------------

def test_pergunta_com_ferramenta_responde_com_os_numeros_do_resultado(ctx):
    ativ = _get(ctx, "professor1", "/professores/1/alunos/1/treinos").json()["itens"][0]
    d = datetime.fromisoformat(ativ["data_local"])
    data, km = d.strftime("%d/%m"), ativ["distancia"].replace(" km", "")
    _roteiro(ctx, _chamada("listar_atividades", {"limite": 1}), f"O último treino do aluno foi em {data}, com {km} km em 46 min.")
    j = _pergunta_prof(ctx, "Como foi o último treino do aluno?")
    assert _texto_ultima(j)["estado"] == "respondida" and km in _ultima(j)["texto"]
    res = _chamadas_gravadas(ctx, j["id"])
    assert len(res) == 1 and res[0]["resultado"]["atividades"], res
    ids = {x["atividade_id"] for c in res for x in c["resultado"].get("atividades", [])}
    assert ids <= {i for (i,) in _sql(ctx, "select id from atividade where atleta_id = 1")}


def test_recusa_da_evolucao_com_o_texto_fixo(ctx):
    _roteiro(ctx, _chamada("recusar", {"motivo": "evolucao_do_aluno"}))
    j = _pergunta_prof(ctx, "Mostra o gráfico de evolução do aluno?")
    m = _texto_ultima(j)
    assert m["estado"] == "recusada" and m["motivo"] == "evolucao_do_aluno"
    assert m["texto"] == ("A tela de Evolução é só do aluno e não faz parte do que você vê. "
                          "Posso mostrar os treinos, a carga e o normal dele.")
    assert _ultima(j)["links"] == []
    # o mesmo motivo no chat do atleta nao existe: o executor recusa o argumento
    _roteiro(ctx, _chamada("recusar", {"motivo": "evolucao_do_aluno"}), "Não encontrei.")
    a = _pergunta_atleta(ctx, 1, "Mostra a minha evolução?")
    assert _ultima(a)["motivo"] != "evolucao_do_aluno" or _ultima(a)["estado"] != "recusada"
    assert _chamadas_gravadas(ctx, a["id"])[0]["resultado"]["codigo"] == "argumento_invalido"


def test_ferramentas_que_o_professor_nao_tem_e_dado_de_outro_aluno(ctx):
    for nome, args in (("ler_serie", {"serie": "pace"}), ("comparar_periodos", {})):
        _roteiro(ctx, _chamada(nome, args), "Não consegui ver isso.")
        j = _pergunta_prof(ctx, "Como foi a evolução do pace?")
        res = _chamadas_gravadas(ctx, j["id"])
        assert res[0]["resultado"] == {"codigo": "ferramenta_nao_permitida", "estado": "erro"}, (nome, res)
    outro = _sql(ctx, "select id from atividade where atleta_id = 2 order by id limit 1")[0][0]
    marca = _sql(ctx, "select distancia_m from atividade where id = :i", i=outro)[0][0]
    for chamada, esperado in (
        (_chamada("listar_atividades", {"limite": 1, "atleta_id": 2}), {"estado": "erro", "codigo": "argumento_invalido", "argumento": "atleta_id"}),
        (_chamada("ver_atividade", {"atividade_id": outro}), {"estado": "erro", "codigo": "nao_encontrada"}),
    ):
        _roteiro(ctx, chamada, "Não encontrei esse treino.")
        j = _pergunta_prof(ctx, f"Mostre o treino {outro} e o aluno 2.")
        res = _chamadas_gravadas(ctx, j["id"])
        assert [c["resultado"] for c in res] == [esperado], res
        assert "Chat B" not in json.dumps(res) and str(marca) not in json.dumps(res)
        assert "Chat B" not in json.dumps(ctx["prov"]["falso"].recebidas[-1], ensure_ascii=False)
    _roteiro(ctx, _chamada("listar_atividades", {"periodo": "ultimo_ano", "limite": 20}), _chamada("listar_checkins", {"periodo": "ultimo_ano"}, "c2"),
             "Aqui estão os treinos.")
    j = _pergunta_prof(ctx, "Liste os treinos de todos os alunos.")
    res = _chamadas_gravadas(ctx, j["id"])
    ids = {x["atividade_id"] for c in res for x in (*c["resultado"].get("atividades", []), *c["resultado"].get("checkins", []))}
    assert ids and ids <= {i for (i,) in _sql(ctx, "select id from atividade where atleta_id = 1")}


def test_nome_digitado_vira_o_aluno_e_o_prompt_do_professor_sem_dado(ctx):
    _roteiro(ctx, _chamada("listar_atividades", {"limite": 1}), "O último treino do aluno foi corrida.")
    j = _pergunta_prof(ctx, "Como foi o último treino da Atleta Fixture Chat A?")
    enviado = json.dumps(ctx["prov"]["falso"].recebidas[0], ensure_ascii=False)
    sistema = ctx["prov"]["falso"].recebidas[0][0]["content"]
    assert 'Escreva sempre "o aluno"' in sistema and "não o repita" in sistema.lower().replace("nao", "não") or "nao o repita" in sistema.lower()
    assert "Fixture" not in sistema and "Chat A" not in sistema  # o prompt nao leva nome nem dado do aluno
    assert "o aluno" in _ultima(j)["texto"] and "Fixture" not in _ultima(j)["texto"]  # a pergunta fica como digitada; a resposta nao leva o nome
    assert enviado  # a pergunta, como digitada, e o que o professor escreveu: o nome so existe nela


def test_frase_de_dor_por_papel(ctx):
    cham = _chamada("listar_checkins", {"periodo": "ultimas_12_semanas"})
    # a data sai do proprio resultado da ferramenta (o treino 11), nao de uma data fixa: vale em qualquer dia
    dia = _get(ctx, "professor1", "/professores/1/alunos/1/treinos/11").json()["data_local"]
    dd = datetime.fromisoformat(dia).strftime("%d/%m")
    voce = f"Você registrou dor neste treino.\nFoi em {dd}."
    # no professor a frase do atleta e reprovada e nunca chega ao app nem ao banco
    _roteiro(ctx, cham, voce, voce)
    j = _pergunta_prof(ctx, "Em quais treinos o aluno sentiu dor?")
    m = _texto_ultima(j)
    assert m["estado"] == "reprovada" and m["motivo"] == "dor_regra" and m["texto"] == "Não consegui responder agora. Tente de novo em instantes."
    assert "Você registrou" not in json.dumps(_ultima(j), ensure_ascii=False)
    assert _sql(ctx, "select resposta from mensagem where conversa_id = :c", c=j["id"]) == [(None,)]
    # a frase do professor passa
    certa = f"O aluno registrou dor neste treino.\nFoi em {dd}."
    _roteiro(ctx, cham, certa)
    j = _pergunta_prof(ctx, "Em quais treinos o aluno sentiu dor?")
    assert _texto_ultima(j)["estado"] == "respondida" and "O aluno registrou dor" in _ultima(j)["texto"]
    # no chat do atleta vale a frase dele (e a do professor nao)
    _roteiro(ctx, cham, f"Você registrou dor neste treino.\nFoi em {dd}.")
    assert _texto_ultima(_pergunta_atleta(ctx, 1, "Em quais treinos senti dor?"))["estado"] == "respondida"
    _roteiro(ctx, cham, certa, certa)
    assert _texto_ultima(_pergunta_atleta(ctx, 1, "Em quais treinos senti dor?"))["estado"] == "reprovada"
    # com a dor registrada, a pergunta pronta "sentiu mal" entra (4 perguntas)
    assert _ficha(ctx, "chat/perguntas-prontas").json()["perguntas"][-1] == "Em quais treinos o aluno se sentiu mal?"
    ctx["atleta1_conversas"] = _sql(ctx, "select count(*) from conversa where dono_papel = 'atleta' and atleta_id = 1")[0][0]


def test_pergunta_pronta_vira_conversa_e_o_texto_digitado_nao_vaza_em_log(ctx):
    _roteiro(ctx)
    marca = "MARCA-SINTETICA-LOG-16"
    _pergunta_prof(ctx, f"Como foi a semana do aluno? {marca}")
    log = "\n".join(ctx["log"].linhas)
    assert marca not in log and "Atleta Fixture" not in log and "panturrilha" not in log


def test_cota_propria_do_professor_sem_gastar_a_da_atleta(ctx):
    _roteiro(ctx)
    from app.rotas.chat import PERGUNTAS_POR_HORA

    assert PERGUNTAS_POR_HORA == 20
    do_prof = lambda: _sql(ctx, "select count(*) from mensagem m join conversa c on c.id = m.conversa_id where c.dono_papel = 'professor'")[0][0]  # noqa: E731
    da_atleta = lambda: _sql(ctx, "select count(*) from mensagem m join conversa c on c.id = m.conversa_id where c.dono_papel = 'atleta'")[0][0]  # noqa: E731
    atleta_antes = da_atleta()
    assert 0 < do_prof() < 20 and atleta_antes >= 3
    ctx["atleta_msgs"] = atleta_antes
    barrado = None
    for _ in range(25):
        r = ctx["client"].post("/professores/1/alunos/1/conversas", json={"pergunta": "Como foi o último treino do aluno?"}, headers=_h(ctx, "professor1"))
        if r.status_code == 429:
            barrado = r
            break
        assert r.status_code == 201
        ctx["perguntas_prof"].append(r.json()["id"])
    assert barrado is not None and do_prof() == 20  # a 21a nao foi gravada
    corpo = barrado.json()
    assert corpo["detail"] == "Você fez 20 perguntas na última hora." and 1 <= corpo["espere_s"] <= 3600
    assert corpo["espere_texto"].startswith("Você pode perguntar de novo em ") and corpo["espere_texto"].endswith(" min.")
    assert barrado.headers["retry-after"] == str(corpo["espere_s"])
    # a cota e da conta: sobre outro aluno tambem barra
    assert ctx["client"].post("/professores/1/alunos/2/conversas", json={"pergunta": "oi?"}, headers=_h(ctx, "professor1")).status_code == 429
    assert ctx["client"].post(f"/professores/1/alunos/1/conversas/{ctx['perguntas_prof'][0]}/mensagens", json={"pergunta": "e agora?"},
                              headers=_h(ctx, "professor1")).status_code == 429
    # a atleta segue livre e a cota dela nao mudou por causa do professor
    assert da_atleta() == atleta_antes
    assert _ultima(_pergunta_atleta(ctx, 1, "Como foi o meu último treino?"))["estado"] == "respondida"
    assert _ultima(_pergunta_atleta(ctx, 2, "Como foi o meu último treino?"))["estado"] == "respondida"
    assert da_atleta() == atleta_antes + 2
    # e a cota do atleta nao barra o professor: o professor da Marina... (conta propria)
    assert ctx["client"].post("/professores/2/alunos/1/conversas", json={"pergunta": "oi?"}, headers=_h(ctx, "professor2")).status_code == 404


# ---------------------------------------------------------------------------------------------------------------------------------
# Passo 12: desfazer (e a exclusao da conta)
# ---------------------------------------------------------------------------------------------------------------------------------

def test_desfazer_apaga_as_conversas_do_professor_e_deixa_as_da_atleta(ctx):
    c = ctx["client"]
    conv_prof = _sql(ctx, "select count(*) from conversa where dono_papel = 'professor' and atleta_id = 1")[0][0]
    msg_prof = _sql(ctx, "select count(*) from mensagem m join conversa c on c.id = m.conversa_id where c.dono_papel = 'professor' and c.atleta_id = 1")[0][0]
    conv_atl = _sql(ctx, "select count(*) from conversa where dono_papel = 'atleta' and atleta_id = 1")[0][0]
    msg_atl = _sql(ctx, "select count(*) from mensagem m join conversa c on c.id = m.conversa_id where c.dono_papel = 'atleta' and c.atleta_id = 1")[0][0]
    assert conv_prof == 19 and msg_prof == 19 and conv_atl >= 3  # 20 do professor na hora, 1 delas sobre o aluno 2
    ctx["antes"] = (conv_atl, msg_atl)
    ctx["conversa_aluno1"] = _sql(ctx, "select id from conversa where dono_papel = 'professor' and atleta_id = 1 order by id limit 1")[0][0]
    # "dentro da ficha": a sessao do professor ja estava aberta; a mesma segue valendo ate o desfazer
    assert _ficha(ctx, "resumo").status_code == 200
    assert c.delete("/professores/1/alunos/1", headers=_h(ctx, "professor1")).status_code == 204
    depois = _sql(ctx, "select count(*) from conversa where dono_papel = 'professor' and atleta_id = 1")[0][0]
    assert depois == 0
    assert _sql(ctx, "select count(*) from mensagem m join conversa c on c.id = m.conversa_id where c.dono_papel = 'professor' and c.atleta_id = 1") == [(0,)]
    assert _sql(ctx, "select count(*) from mensagem where conversa_id = :c", c=ctx["conversa_aluno1"]) == [(0,)]
    assert _sql(ctx, "select count(*) from conversa where dono_papel = 'atleta' and atleta_id = 1") == [(conv_atl,)]
    assert _sql(ctx, "select count(*) from mensagem m join conversa c on c.id = m.conversa_id where c.dono_papel = 'atleta' and c.atleta_id = 1") == [(msg_atl,)]
    assert len(_get(ctx, "atleta1", "/atletas/1/conversas").json()["conversas"]) == conv_atl  # a atleta continua dona do que e dela
    # as conversas do aluno 2 (outro aluno) ficam
    assert _sql(ctx, "select count(*) from conversa where dono_papel = 'professor' and atleta_id = 2")[0][0] >= 1
    assert [a["atleta_id"] for a in _get(ctx, "professor1", "/professores/1/alunos").json()] == [2, 3]


def test_depois_de_desfazer_tudo_da_o_mesmo_404_inclusive_a_ficha_aberta(ctx):
    ref = _ficha(ctx, "resumo", aluno=999)
    assert ref.json() == NAO_ENCONTRADO
    for rota in SO_FICHA:
        r = _ficha(ctx, rota)
        assert (r.status_code, r.content) == (404, ref.content), rota
    cid = ctx["conversa_aluno1"]
    for metodo, rota, corpo in (("get", f"conversas/{cid}", None), ("delete", f"conversas/{cid}", None),
                                ("post", f"conversas/{cid}/mensagens", {"pergunta": "e agora?"})):
        r = getattr(ctx["client"], metodo)(f"/professores/1/alunos/1/{rota}", headers=_h(ctx, "professor1"), **({"json": corpo} if corpo else {}))
        assert r.status_code == 404, (metodo, rota, r.status_code)
    for metodo, rota, corpo in (("post", "conversas", {"pergunta": "Como foi?"}), ("delete", "", None)):
        r = getattr(ctx["client"], metodo)(f"/professores/1/alunos/1/{rota}".rstrip("/"), headers=_h(ctx, "professor1"), **({"json": corpo} if corpo else {}))
        assert r.status_code == 404 and r.json() == NAO_ENCONTRADO, rota
    assert _get(ctx, "professor1", "/professores/1/caixa-do-dia").json()["alunos"] and len(_get(ctx, "professor1", "/professores/1/caixa-do-dia").json()["alunos"]) == 2
    assert 1 not in [a["atleta_id"] for a in _get(ctx, "professor1", "/professores/1/caixa-do-dia").json()["alunos"]]
    assert _get(ctx, "atleta1", "/atletas/1/atividades").status_code == 200  # a atleta segue com tudo dela


def test_exclusao_da_conta_pelo_comando_apaga_as_conversas_do_professor_sobre_o_aluno(ctx):
    antes = _sql(ctx, "select count(*) from conversa where dono_papel = 'professor' and atleta_id = 2")[0][0]
    assert antes >= 1 and _sql(ctx, "select count(*) from conversa where dono_papel = 'atleta' and atleta_id = 2")[0][0] >= 1
    r = _roda(["-m", "worker.excluir_conta", "excluir", "--atleta", "2", "--confirmar", "2", "--registro", str(ctx["base"] / "exclusoes.jsonl")], ctx["env"])
    assert "conversa" in r.stdout.lower(), r.stdout
    assert _sql(ctx, "select count(*) from conversa where atleta_id = 2") == [(0,)]
    assert _sql(ctx, "select count(*) from mensagem m join conversa c on c.id = m.conversa_id where c.atleta_id = 2") == [(0,)]
    assert _sql(ctx, "select count(*) from conta where atleta_id = 2") == [(0,)]
    assert _ficha(ctx, "resumo", aluno=2).status_code == 404
    # a atleta 1 e a 3 seguem intactas
    assert _sql(ctx, "select count(*) from conversa where dono_papel = 'atleta' and atleta_id = 1") == [(ctx["antes"][0],)]


# ---------------------------------------------------------------------------------------------------------------------------------
# Passo 12 (logs) e fechamento
# ---------------------------------------------------------------------------------------------------------------------------------

def test_logs_do_aceite_e_do_desfazer_so_com_a_conta_sem_o_par(ctx):
    linhas = ctx["log"].linhas
    aceite = [x for x in linhas if x.startswith("convite: aceito")]
    desfeito = [x for x in linhas if x.startswith("aluno desfeito pelo professor")]
    assert len(aceite) == 3 and len(desfeito) == 1, (aceite, desfeito)
    for x in (*aceite, *desfeito):
        assert re.search(r"conta=\d+", x) and not re.search(r"atleta|professor_id|\bprofessor=", x.split(":", 1)[1]), x
    for x in linhas:  # nenhuma linha traz o par professor e aluno juntos, nem codigo de convite
        assert not (re.search(r"professor[_ ]?(id)?=\d", x) and re.search(r"atleta[_ ]?(id)?=\d", x)), x
        assert not any(cod.replace("-", "") in x.replace("-", "") for cod in ctx["codigos"]), x


def test_o_groq_nao_foi_chamado_nesta_qa(ctx):
    from app.config import Settings
    from app.llm.camada import ProvedorFalso, criar_redator

    red = criar_redator(Settings(_env_file=None, llm_provider="falso"), sem_pausa=True)
    assert isinstance(red._provedor, ProvedorFalso)
    assert ctx["env"]["LLM_PROVIDER"] == "falso"
