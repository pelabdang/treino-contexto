"""QA de ponta a ponta da Meta 17, o feedback escrito pelo professor, o rascunho e o botao da IA (issue #762; #753 a #761).

Segue `docs/produto/meta-17-como-rodar.md` (PR #798): migracoes (alembic, ate o head) -> `worker.carregar_professor` (dois professores)
-> `worker.carregar_chat` (os atletas `Chat A` e `Chat B`) -> `carregar_professor` de novo com o atleta sem treino -> contas pelo comando de
verdade (`worker.conta criar`) -> `POST /sessao` de cada um -> convites e conexoes por codigo no `termo@2` -> o professor escreve, edita e apaga
o feedback do treino -> o rascunho (provedor falso) -> os exemplos de estilo sem aluno desconectado -> o botao "Gerar feedback da IA" (com e
sem professor, sem check-in) -> os automaticos antigos so no toque e o worker que nao gera sozinho (comando `worker.gerar_feedback` de
verdade) -> o `termo@2` (queda do vinculo na `@1` e reaceite) -> a exclusao da conta (comando `worker.excluir_conta` de verdade).

Um teste por item do criterio de pronto da Meta 17 (`docs/produto/roadmap.md`). Semana, quinzena e resumos NAO entram (Meta 18): so o que
a API responde hoje (`422 alvo_invalido`) e que nenhuma entrada de periodo aparece. Por padrao num SQLite temporario; com
`E2E_META17_DATABASE_URL` (um Postgres VAZIO, banco proprio: nunca o do dia a dia) roda no Postgres de verdade. Sem data fixa: as datas
saem do dia em que se roda. So dado sintetico; sem rede (guarda de socket no processo e nos subprocessos). O Groq NAO e chamado (a rodada
dele e a #763). A tabela `checkin_sugestao_garmin` (migracao 0024) ainda nao esta no `main`: o teste da exclusao a inclui quando existir.
Os testes seguem a ordem do arquivo e dividem o mesmo banco, entao a ordem importa.
"""

import json
import logging
import os
import re
import socket
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import Session

RAIZ = Path(__file__).resolve().parents[1]
API = RAIZ / "services" / "api"
SENHA = "senha-sintetica-17"
TERMO = "termo@2"
DATA = r"\d\d/\d\d"  # dd/mm do dia em que se roda (sem data fixa)
AVISO_NOMES = "O seu texto vai à IA como exemplo; evite nomes."
SEM_EXEMPLOS = "Você ainda não tem feedbacks enviados; o rascunho vem sem o seu estilo."

if str(API) not in sys.path:
    sys.path.insert(0, str(API))

IDENTIDADE = """{
  "assessoria": "Assessoria Fixture Meta 17",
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

    base = tmp_path_factory.mktemp("e2e_meta17")
    guarda = base / "guarda"
    guarda.mkdir()
    (guarda / "sitecustomize.py").write_text(GUARDA, encoding="utf-8")
    fx = base / "fx"
    fx.mkdir()
    (fx / "identidade.json").write_text(IDENTIDADE % "[]", encoding="utf-8")
    url = os.environ.get("E2E_META17_DATABASE_URL") or f"sqlite:///{base / 'treino.db'}"
    assert url.startswith(("sqlite:///", "postgresql+psycopg://"))
    assert ":5433/" not in url and ":8001" not in url and ":8082" not in url  # nunca o banco nem as portas do dia a dia
    env = {**os.environ, "DATABASE_URL": url, "PYTHONPATH": str(guarda), "LLM_PROVIDER": "falso", "PYTHONIOENCODING": "utf-8"}
    env.pop("VIRTUAL_ENV", None)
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
    (fx / "identidade.json").write_text(IDENTIDADE % SEM_TREINO, encoding="utf-8")
    carga = _roda(["-m", "worker.carregar_professor", "--fixtures", str(fx)], env)
    assert "professores=2 atletas=1 vinculos=0" in carga.stdout, carga.stdout
    quem = {"professor1": ("professor", 1), "professor2": ("professor", 2), "atleta1": ("atleta", 1), "atleta2": ("atleta", 2),
            "atleta3": ("atleta", 3)}
    for email, (papel, i) in quem.items():
        c = _roda(["-m", "worker.conta", "criar", "--email", f"{email}@exemplo.com", f"--{papel}", str(i), "--senha-stdin"], env, entrada=SENHA)
        assert "conta criada" in c.stdout
    eng = create_engine(url)
    provedor = ProvedorFalso()  # um so, com contador: prova que o toque do texto antigo nao chama o provedor

    def sessao():
        with Session(eng) as s:
            yield s

    def redator():
        return Redator(provedor, "falso", "falso-1", timeout_s=5, limite_chamadas=3, intervalo_s=0.0)

    app.dependency_overrides[get_session] = sessao
    app.dependency_overrides[chat.get_redator] = redator
    app.dependency_overrides[feedback_ia.get_redator] = redator
    log = _Log()
    raiz = logging.getLogger()
    nivel = raiz.level
    raiz.setLevel(logging.DEBUG)
    raiz.addHandler(log)
    try:
        yield {"client": TestClient(app, raise_server_exceptions=False), "eng": eng, "provedor": provedor, "env": env, "tokens": {},
               "log": log, "base": base, "url": url}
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


def _tela(ctx, atividade=1, aluno=1, quem="professor1", prof=1):
    return _req(ctx, "get", f"/professores/{prof}/alunos/{aluno}/feedbacks?escopo=treino&atividade_id={atividade}", quem)


def _envia(ctx, texto, atividade=1, aluno=1, quem="professor1", prof=1, **extra):
    corpo = {"escopo": "treino", "atividade_id": atividade, "texto": texto, **extra}
    return _req(ctx, "put", f"/professores/{prof}/alunos/{aluno}/feedbacks", quem, json=corpo)


def _apaga(ctx, atividade=1, aluno=1):
    return _req(ctx, "delete", f"/professores/1/alunos/{aluno}/feedbacks?escopo=treino&atividade_id={atividade}", "professor1")


def _rascunho(ctx, atividade=1, aluno=1):
    return _req(ctx, "post", f"/professores/1/alunos/{aluno}/feedbacks/rascunho", "professor1", json={"escopo": "treino", "atividade_id": atividade})


def _atividade(ctx, n, atividade):
    return _req(ctx, "get", f"/atletas/{n}/atividades/{atividade}", f"atleta{n}")


def _botao(ctx, n, atividade):
    return _req(ctx, "post", f"/atletas/{n}/feedback-ia", f"atleta{n}", json={"escopo": "treino", "atividade_id": atividade})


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


def _uso(ctx, tipo=None):
    if tipo:
        return _sql(ctx, "select count(*) from uso_ia where tipo = :t", t=tipo)[0][0]
    return _sql(ctx, "select count(*) from uso_ia")[0][0]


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


# ---------------------------------------------------------------------------------------------------------------------------------
# Passos 1 a 5: banco, carga, contas, conexao no termo@2
# ---------------------------------------------------------------------------------------------------------------------------------

def test_banco_na_0023_e_a_carga_do_guia(ctx):
    (versao,), = _sql(ctx, "select version_num from alembic_version")
    assert versao >= "0023"
    tabelas = set(inspect(ctx["eng"]).get_table_names())
    assert {"feedback_professor", "feedback_ia_periodo", "resumo_visto", "uso_ia"} <= tabelas
    assert [n for (n,) in _sql(ctx, "select nome from atleta order by id")] == [
        "Atleta Fixture Chat A", "Atleta Fixture Chat B", "Atleta Fixture Sem Treino"]
    assert _sql(ctx, "select count(*) from atividade where atleta_id = 1") == [(11,)]
    assert _sql(ctx, "select count(*) from atividade where atleta_id = 2") == [(5,)]
    assert all(e.endswith("@exemplo.com") for (e,) in _sql(ctx, "select email from conta"))  # so dado sintetico


def test_toda_rota_nova_exige_sessao_e_o_termo_e_o_2(ctx):
    c = ctx["client"]
    base = "/professores/1/alunos/1/feedbacks"
    for metodo, rota, corpo in (
        ("get", f"{base}?escopo=treino&atividade_id=1", None), ("put", base, {"escopo": "treino", "atividade_id": 1, "texto": "x"}),
        ("delete", f"{base}?escopo=treino&atividade_id=1", None), ("post", f"{base}/rascunho", {"escopo": "treino", "atividade_id": 1}),
        ("post", "/atletas/1/feedback-ia", {"escopo": "treino", "atividade_id": 1}), ("get", "/atletas/1/atividades/1", None),
    ):
        r = getattr(c, metodo)(rota, **({"json": corpo} if corpo is not None else {}))
        assert r.status_code == 401, (rota, r.status_code)
    t = _req(ctx, "get", "/termo-de-consentimento", "atleta1")  # o guia nao diz que esta rota tambem pede sessao (achado)
    assert t.status_code == 200 and t.json()["versao"] == TERMO and t.json()["provisorio"] is True
    assert c.get("/termo-de-consentimento").status_code == 401


def test_o_professor_conecta_os_tres_atletas_no_termo_2(ctx):
    for atleta, etiqueta in ((1, "Chat A"), (2, "Chat B"), (3, "Sem Treino")):
        assert _conecta(ctx, atleta, etiqueta)["termo_versao"] == TERMO
    assert _sql(ctx, "select distinct termo_versao from vinculo_professor_atleta") == [(TERMO,)]
    assert [a["atleta_id"] for a in _req(ctx, "get", "/professores/1/alunos", "professor1").json()] == [1, 2, 3]


# ---------------------------------------------------------------------------------------------------------------------------------
# Passo 6: escrever, editar, apagar e o aviso de nomes
# ---------------------------------------------------------------------------------------------------------------------------------

def test_a_tela_de_escrever_traz_o_aviso_de_nomes_e_o_limite(ctx):
    r = _tela(ctx)
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
    j = r.json()
    assert j["aluno_nome"] == "Atleta Fixture Chat A" and re.match(r"^Corrida · \w{3}, " + DATA + "$", j["alvo_texto"])
    assert j["aviso_nomes"] == AVISO_NOMES and j["limite_caracteres"] == 700 and j["rascunho_disponivel"] is True
    assert j["feedback_professor"] == [] and j["periodos"] == [] and j["periodos_enviados"] == [] and j["resumo_periodo"] is None
    assert j["sem_exemplos_texto"] == SEM_EXEMPLOS


def test_antes_de_enviar_o_atleta_nao_ve_nada(ctx):
    j = _atividade(ctx, 1, 1).json()
    assert j["feedback_professor"] == [] and j["feedback_ia"]["estado"] == "nao_pedido" and j["feedback"] is None
    assert j["feedback_ia"]["texto"] is None


def test_enviar_aparado_editar_com_marca_e_repetir_sem_mudar(ctx):
    r = _envia(ctx, "  Bom treino leve, ritmo constante (texto sintético).  ")
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
    j = r.json()
    assert j["texto"] == "Bom treino leve, ritmo constante (texto sintético)."  # sem as pontas
    assert j["origem_texto"] == "professor" and re.fullmatch(r"Carlos Fixture · " + DATA, j["autor_texto"])
    assert re.fullmatch(r"Você enviou este feedback em " + DATA + r"\.", j["enviado_texto"]) and j["editado_texto"] is None
    enviado = j["enviado_em"]
    v = _atividade(ctx, 1, 1).json()["feedback_professor"]
    assert len(v) == 1 and v[0]["texto"] == j["texto"] and v[0]["enviado_texto"] is None  # so o autor recebe o "voce enviou"
    # o mesmo texto de novo nao muda nada
    r2 = _envia(ctx, "Bom treino leve, ritmo constante (texto sintético).").json()
    assert r2["editado_texto"] is None and r2["enviado_em"] == enviado
    # editar: "editado em dd/mm", `enviado_em` igual; o atleta ve a marca
    r3 = _envia(ctx, "Treino leve e constante, bom trabalho (texto sintético, editado).")
    assert r3.status_code == 200 and re.fullmatch(r"editado em " + DATA, r3.json()["editado_texto"]) and r3.json()["enviado_em"] == enviado
    v = _atividade(ctx, 1, 1).json()["feedback_professor"]
    assert v[0]["texto"].endswith("editado).") and re.fullmatch(r"editado em " + DATA, v[0]["editado_texto"])
    assert _sql(ctx, "select count(*) from feedback_professor where atleta_id = 1") == [(1,)]


def test_erros_sem_eco_do_que_foi_enviado(ctx):
    segredo = "texto-sintetico-que-nao-pode-voltar"
    for r, tipo in ((_envia(ctx, "   "), "texto_vazio"), (_envia(ctx, "a" * 701), "texto_longo"),
                    (_envia(ctx, segredo, escopo="semana"), "alvo_invalido"), (_envia(ctx, segredo, escopo="quinzena"), "alvo_invalido")):
        assert r.status_code == 422 and r.json()["detail"][0]["type"] == tipo, (tipo, r.text[:200])
        assert segredo not in r.text and "aaaa" not in r.text
    assert _envia(ctx, "a" * 700).status_code == 200  # no limite passa (depois volta ao texto de antes)
    _envia(ctx, "Treino leve e constante, bom trabalho (texto sintético, editado).")
    r = _envia(ctx, segredo, atividade=999999)
    assert r.status_code == 404 and r.json() == {"detail": "atividade não encontrada"} and segredo not in r.text
    assert _envia(ctx, segredo, atividade=12).status_code == 404  # treino do atleta 2 na ficha do atleta 1
    assert ctx["client"].put("/professores/1/alunos/1/feedbacks", json={"escopo": "treino", "atividade_id": 1, "texto": "x"}).status_code == 401
    ctx["client"].cookies.clear()
    marina = _envia(ctx, segredo, quem="professor2", prof=2)  # a Marina no aluno do Carlos: o 404 unico
    assert marina.status_code == 404 and marina.json()["detail"][0]["type"] == "atleta_nao_encontrado" and segredo not in marina.text
    assert _tela(ctx, quem="professor2", prof=2).json() == marina.json()
    prof_errado = _envia(ctx, segredo, quem="atleta1")  # o atleta na rota do professor
    assert prof_errado.status_code == 404 and prof_errado.json()["detail"][0]["type"] == "professor_inexistente"
    assert _envia(ctx, segredo, quem="professor2").status_code == 404  # a Marina na rota do Carlos
    assert _sql(ctx, "select count(*) from feedback_professor where texto like '%sintetico-que-nao%'") == [(0,)]


def test_apagar_duas_vezes_204_e_o_atleta_volta_ao_vazio(ctx):
    assert _apaga(ctx).status_code == 204
    assert _apaga(ctx).status_code == 204
    assert _atividade(ctx, 1, 1).json()["feedback_professor"] == []
    assert _tela(ctx).json()["feedback_professor"] == []
    assert _sql(ctx, "select count(*) from feedback_professor") == [(0,)]


def test_semana_e_quinzena_nao_existem_ainda_e_nenhuma_entrada_de_periodo_aparece(ctx):
    """Escopo de 07/12 (Angelo, item 14): so o que a API real mostra hoje. Os resumos sao da Meta 18."""
    for quem, rota in (("professor1", "/professores/1/alunos/1/resumo"), ("professor1", "/professores/1/alunos/1/treinos"),
                       ("professor1", "/professores/1/alunos/1/treinos/1"), ("professor1", "/professores/1/alunos"),
                       ("atleta1", "/atletas/1/atividades"), ("atleta1", "/atletas/1/atividades/1")):
        j = _req(ctx, "get", rota, quem).json()
        achados = [t for t in _varre(j) if re.search(r"quinzena|resumo_periodo|resumo_visto|resumo da semana", t, re.I)]
        assert achados == [], (rota, achados)
    for escopo in ("semana", "quinzena"):
        r = _req(ctx, "get", f"/professores/1/alunos/1/feedbacks?escopo={escopo}&periodo_inicio=2026-01-05", "professor1")
        # #820: o GET de periodo existe; 05/01/2026 esta fora das 12 semanas e o professor nao tem texto la: `periodo_invalido`
        assert r.status_code == 422 and r.json()["detail"][0]["type"] == "periodo_invalido"
        r = _req(ctx, "post", "/professores/1/alunos/1/feedbacks/rascunho", "professor1", json={"escopo": escopo, "periodo_inicio": "2026-01-05"})
        # #823: o rascunho de periodo existe; a data esta fora das 12 semanas (nao e mais `alvo_invalido`)
        assert r.status_code == 422 and r.json()["detail"][0]["type"] == "periodo_invalido"
        r = _req(ctx, "post", "/atletas/1/feedback-ia", "atleta1", json={"escopo": escopo, "periodo_inicio": "2026-01-05"})
        assert r.status_code == 422 and r.json()["detail"][0]["type"] == "periodo_invalido"  # #822: o botao de periodo existe; a data esta fora das 12 semanas
    rotas = ctx["client"].get("/openapi.json").json()["paths"]
    # #824 (Meta 19): so as rotas dos resumos do atleta (ler um periodo e marcar visto) tem periodo no caminho; nenhuma outra
    assert sorted(p for p in rotas if "quinzena" in p or "resumo-visto" in p or "periodo" in p) == [
        "/atletas/{atleta_id}/resumos/{escopo}/{periodo_inicio}", "/atletas/{atleta_id}/resumos/{escopo}/{periodo_inicio}/visto"]


# ---------------------------------------------------------------------------------------------------------------------------------
# Passo 7: o rascunho (provedor falso) e seus erros
# ---------------------------------------------------------------------------------------------------------------------------------

def test_rascunho_do_provedor_falso_nao_grava_nem_envia(ctx):
    from app.llm.camada import ProvedorFalso

    antes = ctx["provedor"].chamadas
    r = _rascunho(ctx)
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
    j = r.json()
    assert j["texto"] == ProvedorFalso.TEXTO_BOM and j["mensagem"] is None and j["motivo"] is None and j["sem_exemplos_texto"] == SEM_EXEMPLOS
    assert ctx["provedor"].chamadas == antes + 1  # o provedor falso, em processo: nenhuma rede
    assert _sql(ctx, "select count(*) from feedback_professor") == [(0,)]
    assert _atividade(ctx, 1, 1).json()["feedback_professor"] == []  # o atleta nao ve o rascunho
    assert _uso(ctx, "rascunho") == 1
    assert _sql(ctx, "select count(*) from feedback_treino") == [(0,)]  # o rascunho nao e o feedback automatico


def test_rascunho_de_treino_sem_rascunho_da_422_atividade_sem_rascunho(ctx):
    """Lacuna do guia (as fixtures do chat nao trazem `multiesporte_pai` nem `troca`): muda o subtipo no banco da rodada e volta."""
    (anterior,) = _sql(ctx, "select subtipo from atividade where id = 3")[0]
    try:
        for subtipo in ("multiesporte_pai", "troca"):
            _sql(ctx, "update atividade set subtipo = :s where id = 3", s=subtipo)
            assert _tela(ctx, atividade=3).json()["rascunho_disponivel"] is False
            r = _rascunho(ctx, atividade=3)
            assert r.status_code == 422 and r.json()["detail"][0]["type"] == "atividade_sem_rascunho", r.text
    finally:
        _sql(ctx, "update atividade set subtipo = :s where id = 3", s=anterior)
    assert _tela(ctx, atividade=3).json()["rascunho_disponivel"] is True
    assert _uso(ctx, "rascunho") == 1  # o 422 nao gasta cota


# ---------------------------------------------------------------------------------------------------------------------------------
# Passo 8: os 10 exemplos, sem aluno desconectado
# ---------------------------------------------------------------------------------------------------------------------------------

def test_dez_exemplos_do_mais_antigo_ao_mais_novo_e_o_texto_da_ia_nao_entra(ctx):
    assert _exemplos(ctx) == []
    for i, atividade in enumerate(list(range(1, 8)) + list(range(12, 17)), start=1):
        aluno = 1 if atividade <= 7 else 2
        assert _envia(ctx, f"Feedback sintetico {i} do aluno {aluno}.", atividade=atividade, aluno=aluno).status_code == 200
    assert _tela(ctx).json()["sem_exemplos_texto"] is None
    ex = _exemplos(ctx)
    assert len(ex) == 10 and ex[0] == "Feedback sintetico 3 do aluno 1." and ex[-1] == "Feedback sintetico 12 do aluno 2."
    assert [e for e in ex if "do aluno 2" in e] and ex == sorted(ex, key=lambda t: int(re.search(r"sintetico (\d+)", t).group(1)))


def test_desconectar_o_aluno_tira_os_exemplos_dele_mas_ele_continua_vendo_o_que_recebeu(ctx):
    r = _req(ctx, "delete", "/professores/1/alunos/2", "professor1")
    assert r.status_code == 204
    ex = _exemplos(ctx)
    assert len(ex) == 7 and all("do aluno 1" in e for e in ex)  # nenhum de aluno desconectado
    assert not [e for e in ex if "do aluno 2" in e]
    ver = _atividade(ctx, 2, 12).json()["feedback_professor"]
    assert len(ver) == 1 and ver[0]["texto"] == "Feedback sintetico 8 do aluno 2."  # o aluno segue vendo, ate excluir a conta
    assert _req(ctx, "get", "/professores/1/alunos/2/resumo", "professor1").status_code == 404
    assert _tela(ctx, atividade=12, aluno=2).status_code == 404
    assert _rascunho(ctx, atividade=12, aluno=2).status_code == 404


def test_reconectar_devolve_a_edicao_mas_nao_devolve_os_exemplos(ctx):
    assert _conecta(ctx, 2, "Chat B")["termo_versao"] == TERMO
    antigo = _tela(ctx, atividade=12, aluno=2)
    assert antigo.status_code == 200 and antigo.json()["feedback_professor"][0]["texto"] == "Feedback sintetico 8 do aluno 2."
    novo = _envia(ctx, "Editado depois da reconexao (sintetico).", atividade=12, aluno=2)
    assert novo.status_code == 200 and re.fullmatch(r"editado em " + DATA, novo.json()["editado_texto"])
    ex = _exemplos(ctx)
    assert len(ex) == 7 and all("do aluno 1" in e for e in ex)  # o antigo nao volta (enviado antes do consentimento vigente)
    # um feedback novo, enviado depois da reconexao, entra
    assert _apaga(ctx, atividade=13, aluno=2).status_code == 204  # apagar e enviar de novo e um envio novo (editar manteria o `enviado_em`)
    assert _envia(ctx, "Feedback sintetico 13 do aluno 2.", atividade=13, aluno=2).status_code == 200
    assert "Feedback sintetico 13 do aluno 2." in _exemplos(ctx)
    assert "Editado depois da reconexao (sintetico)." not in _exemplos(ctx)  # editar nao reenvia: segue fora


# ---------------------------------------------------------------------------------------------------------------------------------
# Passo 9: o atleta, o do professor em cima e o botao da IA
# ---------------------------------------------------------------------------------------------------------------------------------

def test_botao_com_professor_marca_ia_rodape_e_o_professor_ve_o_da_ia_so_depois(ctx):
    from app.llm.camada import ProvedorFalso

    assert _envia(ctx, "Feedback do professor para o botao (sintetico).", atividade=8).status_code == 200
    a = _atividade(ctx, 1, 8).json()
    assert a["feedback_professor"][0]["texto"].startswith("Feedback do professor") and a["feedback_ia"]["estado"] == "nao_pedido"
    assert _tela(ctx, atividade=8).json()["feedback_ia"] is None  # antes do toque o professor nao ve nada da IA
    assert _req(ctx, "get", "/professores/1/alunos/1/treinos/8", "professor1").json()["feedback_ia"] is None
    usos, chamadas = _uso(ctx, "feedback_ia"), ctx["provedor"].chamadas
    r = _botao(ctx, 1, 8)
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
    j = r.json()
    assert (j["estado"], j["origem_texto"], j["texto"]) == ("pronto", "ia", ProvedorFalso.TEXTO_BOM)
    assert j["rodape_texto"] == "Texto de teste, gerado sem o provedor de verdade. Não é um feedback de verdade."
    assert _uso(ctx, "feedback_ia") == usos + 1 and ctx["provedor"].chamadas == chamadas + 1
    assert _atividade(ctx, 1, 8).json()["feedback_ia"]["estado"] == "pronto"
    for rota in (lambda: _tela(ctx, atividade=8).json()["feedback_ia"], lambda: _req(ctx, "get", "/professores/1/alunos/1/treinos/8", "professor1").json()["feedback_ia"]):
        v = rota()
        assert v["estado"] == "pronto" and v["origem_texto"] == "ia" and v["rodape_texto"] == j["rodape_texto"]
    # o toque de novo devolve o guardado, sem nova chamada nem nova cota
    assert _botao(ctx, 1, 8).json()["texto"] == j["texto"]
    assert _uso(ctx, "feedback_ia") == usos + 1 and ctx["provedor"].chamadas == chamadas + 1
    assert _atividade(ctx, 1, 8).json()["feedback"] is None  # o antigo campo nunca traz texto


def test_botao_sem_professor_funciona(ctx):
    assert _req(ctx, "delete", "/professores/1/alunos/2", "professor1").status_code == 204  # sem professor conectado
    assert _sql(ctx, "select count(*) from vinculo_professor_atleta where atleta_id = 2") == [(0,)]
    r = _botao(ctx, 2, 14)
    assert r.status_code == 200 and (r.json()["estado"], r.json()["origem_texto"]) == ("pronto", "ia")
    assert _atividade(ctx, 2, 14).json()["feedback_ia"]["estado"] == "pronto"


def test_botao_e_rascunho_sem_checkin(ctx):
    assert _atividade(ctx, 1, 5).json()["checkin"] is not None
    assert _req(ctx, "delete", "/atletas/1/atividades/5/checkin", "atleta1").status_code == 204
    assert _atividade(ctx, 1, 5).json()["checkin"] is None
    r = _botao(ctx, 1, 5)
    assert r.status_code == 200 and (r.json()["estado"], r.json()["origem_texto"]) == ("pronto", "ia")
    assert _rascunho(ctx, atividade=5).status_code == 200  # o rascunho tambem


def test_o_botao_nao_serve_a_outro_atleta_nem_a_treino_alheio(ctx):
    assert _req(ctx, "post", "/atletas/1/feedback-ia", "atleta3", json={"escopo": "treino", "atividade_id": 1}).status_code in (403, 404)
    assert _botao(ctx, 1, 12).status_code == 404  # treino do atleta 2
    assert _botao(ctx, 1, 999999).status_code == 404


# ---------------------------------------------------------------------------------------------------------------------------------
# Passo 10: os automaticos antigos so no toque; o worker nao gera sozinho
# ---------------------------------------------------------------------------------------------------------------------------------

def test_worker_sem_operador_nao_gera_nada_nem_abre_o_provedor(ctx):
    antes = _sql(ctx, "select count(*) from feedback_treino")
    r = _roda(["-m", "worker.gerar_feedback", "--atleta", "Atleta Fixture Chat A"], ctx["env"])
    assert r.returncode == 0 and "nada gerado" in r.stdout and "A geracao automatica acabou" in r.stdout and "--operador" in r.stdout
    assert _sql(ctx, "select count(*) from feedback_treino") == antes
    # nenhuma rotina (CI, infra, agendador, outro comando) chama o gerador
    for pasta in (RAIZ / ".github", RAIZ / "infra", RAIZ / "services" / "worker" / "worker"):
        for arq in pasta.rglob("*"):
            if arq.is_file() and arq.name != "gerar_feedback.py" and arq.suffix in (".py", ".yml", ".yaml", ".ps1", ".sh", ".bat", ".xml"):
                assert "gerar_feedback" not in arq.read_text(encoding="utf-8", errors="ignore"), arq


def test_operador_gera_texto_antigo_que_o_atleta_nao_ve_e_o_toque_nao_chama_o_provedor(ctx):
    rows0 = {a: e for a, e in _sql(ctx, "select atividade_id, estado from feedback_treino")}
    r = _roda(["-m", "worker.gerar_feedback", "--atleta", "Atleta Fixture Chat A", "--operador", "--limite", "3"], ctx["env"])
    m = re.search(r"gerados=(\d+) sem_feedback=(\d+) ignorados=(\d+) adiados=(\d+) erros=(\d+)", r.stdout)
    assert m, r.stdout
    gerados, _sem, _ignorados, _adiados, erros = map(int, m.groups())
    assert gerados == 3 and erros == 0, r.stdout
    novos = [n for n in _sql(ctx, "select atividade_id, estado, exibido_em is not null from feedback_treino where exibido_em is null order by 1")
             if n[0] not in rows0]
    assert len(novos) == 3 and all(e == "pronto" for _, e, _x in novos)  # texto guardado, ainda nao mostrado
    a_id = novos[0][0]
    for atividade, _e, _x in novos:
        j = _atividade(ctx, 1, atividade).json()
        assert j["feedback"] is None and j["feedback_ia"]["estado"] == "nao_pedido" and j["feedback_ia"]["texto"] is None
    linha = _sql(ctx, "select tentativas, tentado_em, texto from feedback_treino where atividade_id = :a", a=a_id)
    usos, chamadas = _uso(ctx), ctx["provedor"].chamadas
    t = _botao(ctx, 1, a_id)
    assert t.status_code == 200 and t.json()["estado"] == "pronto" and t.json()["origem_texto"] == "ia"
    assert t.json()["texto"] == linha[0][2]  # o texto guardado, o que o operador gerou
    assert _uso(ctx) == usos and ctx["provedor"].chamadas == chamadas  # nenhuma nova chamada ao provedor e nenhuma cota gasta
    assert _sql(ctx, "select tentativas, tentado_em, texto from feedback_treino where atividade_id = :a", a=a_id) == linha
    assert _sql(ctx, "select exibido_em is not null from feedback_treino where atividade_id = :a", a=a_id) == [(True,)]
    # um treino sem texto guardado gera na hora e gasta a cota
    sem = _sql(ctx, "select a.id from atividade a where a.atleta_id = 1 and a.id not in (select atividade_id from feedback_treino) order by 1")
    assert sem, "o treino sem texto guardado"
    u2, c2 = _uso(ctx), ctx["provedor"].chamadas
    assert _botao(ctx, 1, sem[0][0]).json()["estado"] == "pronto"
    assert _uso(ctx) == u2 + 1 and ctx["provedor"].chamadas == c2 + 1


# ---------------------------------------------------------------------------------------------------------------------------------
# Passo 13: termo@2, queda do vinculo da @1 e reaceite
# ---------------------------------------------------------------------------------------------------------------------------------

def test_vinculo_na_termo_1_cai_para_sem_consentimento_ate_reaceitar(ctx):
    _sql(ctx, "update vinculo_professor_atleta set termo_versao = 'termo@1' where atleta_id = 3")
    v = _req(ctx, "get", "/atletas/3/professores", "atleta3").json()
    p = v["professores"][0]
    assert v["termo_vigente"] == TERMO and p["consentimento"] is False and p["termo_versao"] == "termo@1"
    assert p["termo_desatualizado"] is True and p["estado"] == "termo_desatualizado"
    assert 3 not in [a["atleta_id"] for a in _req(ctx, "get", "/professores/1/alunos", "professor1").json()]
    for r in (_req(ctx, "get", "/professores/1/alunos/3/resumo", "professor1"), _tela(ctx, aluno=3), _rascunho(ctx, aluno=3)):
        assert r.status_code == 404 and r.json()["detail"][0]["type"] == "atleta_nao_encontrado"
    assert _envia(ctx, "texto sintetico", aluno=3).status_code == 404
    velho = _req(ctx, "put", "/atletas/3/professores/1/consentimento", "atleta3", json={"termo_versao": "termo@1"})
    assert velho.status_code == 409
    ok = _req(ctx, "put", "/atletas/3/professores/1/consentimento", "atleta3", json={"termo_versao": TERMO})
    assert ok.status_code == 200
    j = ok.json()
    assert j["consentimento"] is True and j["termo_desatualizado"] is False and j["estado"] == "ativo" and j["termo_versao"] == TERMO
    assert _req(ctx, "get", "/professores/1/alunos/3/resumo", "professor1").status_code == 200
    assert 3 in [a["atleta_id"] for a in _req(ctx, "get", "/professores/1/alunos", "professor1").json()]  # o vinculo nao foi apagado


def test_o_feedback_escrito_na_termo_1_volta_a_vista_mas_nao_aos_exemplos_depois_do_reaceite(ctx):
    """Aluno 1 cai para a `@1` e reaceita: o professor volta a ver o que escreveu, o texto antigo nao vira exemplo (regra 3 da ADR 0019)."""
    antes = _exemplos(ctx)
    assert len(antes) >= 7 and sum("do aluno 1" in e for e in antes) >= 7
    _sql(ctx, "update vinculo_professor_atleta set termo_versao = 'termo@1' where atleta_id = 1")
    assert _tela(ctx, atividade=2).status_code == 404
    assert _req(ctx, "put", "/atletas/1/professores/1/consentimento", "atleta1", json={"termo_versao": TERMO}).status_code == 200
    visto = _tela(ctx, atividade=2)
    assert visto.status_code == 200 and visto.json()["feedback_professor"][0]["texto"].startswith("Feedback sintetico")
    depois = _exemplos(ctx)
    assert not [e for e in depois if e in antes]  # tudo o que ele escreveu ao aluno 1 foi enviado antes do consentimento vigente (nenhum outro aluno ligado)
    assert _envia(ctx, "Feedback sintetico 99 do aluno 1.", atividade=9).status_code == 200
    assert "Feedback sintetico 99 do aluno 1." in _exemplos(ctx)


# ---------------------------------------------------------------------------------------------------------------------------------
# Limites (por ultimo: depois do 429 o Carlos nao pede rascunho por uma hora)
# ---------------------------------------------------------------------------------------------------------------------------------

def test_o_botao_da_ia_tem_limite_de_10_por_hora_e_o_guardado_nao_conta(ctx):
    _sql(ctx, "delete from feedback_treino where atividade_id in (select id from atividade where atleta_id = 1)")
    _sql(ctx, "delete from uso_ia where tipo = 'feedback_ia' and conta_id = (select id from conta where atleta_id = 1)")
    status = []
    for atividade in range(1, 12):
        r = _botao(ctx, 1, atividade)
        status.append(r.status_code)
        if r.status_code == 429:
            j = r.json()
            assert j["detail"] == "Você fez 10 pedidos à IA na última hora." and re.fullmatch(r"Tente de novo em \d+ minutos?\.", j["espere_texto"])
            assert int(r.headers["retry-after"]) == j["espere_s"] > 0
            break
    assert status == [200] * 10 + [429], status
    assert _uso(ctx, "feedback_ia") >= 10
    assert _botao(ctx, 1, 1).status_code == 200  # o ja guardado em dia nao conta, mesmo com a cota cheia


def test_o_rascunho_tem_limite_de_10_por_hora_por_conta_do_professor(ctx):
    n = _uso(ctx, "rascunho")
    status = []
    for _ in range(11 - n + 1):
        r = _rascunho(ctx, atividade=6)
        status.append(r.status_code)
        if r.status_code == 429:
            j = r.json()
            assert j["detail"] == "Você pediu 10 rascunhos na última hora." and re.fullmatch(r"Tente de novo em \d+ minutos?\.", j["espere_texto"])
            assert int(r.headers["retry-after"]) == j["espere_s"] > 0
            break
    assert status[-1] == 429 and set(status[:-1]) == {200}
    assert _uso(ctx, "rascunho") == 10
    assert _tela(ctx).status_code == 200 and _envia(ctx, "Feedback sintetico depois do limite.", atividade=10).status_code == 200  # escrever segue livre


# ---------------------------------------------------------------------------------------------------------------------------------
# Exclusao da conta: o comando de verdade
# ---------------------------------------------------------------------------------------------------------------------------------

def test_excluir_a_conta_apaga_os_feedbacks_do_professor_e_o_resto(ctx):
    _conecta(ctx, 2, "Chat B de novo")
    assert _envia(ctx, "Feedback sintetico para a exclusao.", atividade=15, aluno=2).status_code == 200
    assert _botao(ctx, 2, 16).status_code == 200
    assert _sql(ctx, "select count(*) from feedback_professor where atleta_id = 2")[0][0] >= 5
    assert _sql(ctx, "select count(*) from uso_ia where conta_id = (select id from conta where atleta_id = 2)")[0][0] >= 1
    insp = inspect(ctx["eng"])
    tabelas = insp.get_table_names()  # `checkin_sugestao_garmin` (migracao 0024) entra aqui sozinha quando estiver no main
    por_atleta = [t for t in tabelas if t != "atleta" and "atleta_id" in {c["name"] for c in insp.get_columns(t)}]
    por_atividade = [t for t in tabelas if t != "atividade" and "atividade_id" in {c["name"] for c in insp.get_columns(t)}]
    ativ2 = [i for (i,) in _sql(ctx, "select id from atividade where atleta_id = 2")]
    assert ativ2 and "feedback_professor" in por_atleta and "feedback_professor" in por_atividade
    do_1 = _sql(ctx, "select count(*) from feedback_professor where atleta_id = 1")[0][0]
    assert do_1 >= 1
    registro = ctx["base"] / "exclusoes.jsonl"
    r = _roda(["-m", "worker.excluir_conta", "excluir", "--atleta", "2", "--confirmar", "2", "--registro", str(registro)], ctx["env"])
    assert "feedback_professor: apagadas=" in r.stdout and "uso_ia: apagadas=" in r.stdout and "feedback_treino: apagadas=" in r.stdout
    for tabela in ("feedback_professor", "feedback_ia_periodo", "resumo_visto"):
        assert _sql(ctx, f"select count(*) from {tabela} where atleta_id = 2") == [(0,)], tabela
    assert _sql(ctx, "select count(*) from uso_ia where conta_id not in (select id from conta)") == [(0,)]
    assert _sql(ctx, "select count(*) from feedback_treino where atividade_id in (select id from atividade where atleta_id = 2)") == [(0,)]
    assert _sql(ctx, "select count(*) from atleta where id = 2") == [(0,)] and _sql(ctx, "select count(*) from conta where atleta_id = 2") == [(0,)]
    assert _sql(ctx, "select count(*) from feedback_professor where atleta_id = 1")[0][0] == do_1  # so apagou o atleta 2
    for t in por_atleta:  # nenhuma tabela com `atleta_id` guarda linha do atleta excluido (cobre a sugestao do Garmin, se a tabela existir)
        assert _sql(ctx, f"select count(*) from {t} where atleta_id = 2") == [(0,)], t
    for t in por_atividade:
        assert _sql(ctx, f"select count(*) from {t} where atividade_id in ({','.join(map(str, ativ2))})") == [(0,)], t
    j = json.loads(registro.read_text(encoding="utf-8").splitlines()[0])
    assert j["atleta_id"] == 2 and set(j) == {"atleta_id", "data"}  # o registro so tem o id e a data
    assert ctx["client"].post("/sessao", json={"email": "atleta2@exemplo.com", "senha": SENHA}).status_code == 401
    ctx["client"].cookies.clear()


def test_nada_de_texto_de_feedback_nos_logs(ctx):
    vazou = [linha for linha in ctx["log"].linhas if re.search(r"Feedback sintetico|Bom treino leve|texto sint", linha)]
    assert vazou == []
