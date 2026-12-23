"""QA de ponta a ponta da Meta 20, sono, VFC e FC de repouso nos resumos de semana e quinzena (issue #900; #892 a #899).

Segue `docs/produto/meta-20-como-rodar.md`: migracoes (alembic, ate o head) -> `worker.carregar_professor` -> `worker.carregar_chat` -> contas pelo comando de
verdade (`worker.conta criar`) -> `POST /sessao` -> noites sinteticas gravadas na `recuperacao_dia` (as mesmas fixtures do adendo 3 da ADR 0019) -> o
RASCUNHO do professor e o BOTAO do atleta com um provedor falso que GRAVA cada pedido -> o que vai ao provedor (lista fechada, sem data, dia da semana,
noite individual, observacao, valor cru, mediana numerica, desvio, z, estagios) -> os seis estados -> a noite que chega depois (`desatualizado`) -> as linhas
da tela do professor -> o termo -> os tetos -> o contador, o `429` e os erros -> exclusao da conta.

Por padrao num SQLite temporario; com `E2E_META20_DATABASE_URL` (um Postgres VAZIO e proprio, `127.0.0.1`: nunca o do dia a dia, nunca a 5433) roda no
Postgres de verdade. Sem data fixa no fluxo principal (as semanas saem do dia em que se roda, no fuso do atleta); as datas fixas (quinzena que cruza o ano,
a meia-noite local) usam um relogio fixado so no `app` do teste. So dado sintetico; sem rede (guarda de socket no processo e nos subprocessos); o Groq NAO
e chamado. Os testes seguem a ordem do arquivo e dividem o mesmo banco: a ordem importa.

O que o arquivo NAO cobre (a lista completa esta em `docs/produto/meta-20-qa.md`): a tela do app, o celular, o `fontScale`, o leitor de tela, o Groq com
os prompts `@4`, a busca no Garmin de verdade, o texto de um modelo de verdade citando a recuperacao.
"""

import importlib.util
import json
import logging
import os
import re
import socket
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import Session

RAIZ = Path(__file__).resolve().parents[1]
API = RAIZ / "services" / "api"
SENHA = "senha-sintetica-20"
TERMO = "termo@2"
OBS = "OBSERVACAO-SINTETICA-20"
MARCA_PROF = "MARCA-PROFESSOR-20"
MSG_SEM_PROVEDOR = "O feedback da IA não está ligado neste app."
MSG_INDISPONIVEL = "Ainda não foi possível gerar o feedback deste período. Tente de novo mais tarde."

if str(API) not in sys.path:
    sys.path.insert(0, str(API))

_spec = importlib.util.spec_from_file_location("noites_de_teste", API / "tests" / "noites_de_teste.py")
nt = importlib.util.module_from_spec(_spec)  # as fixtures das noites do adendo 3 (nao `import tests...`: a raiz tambem tem uma pasta `tests`)
_spec.loader.exec_module(nt)

IDENTIDADE = """{
  "assessoria": "Assessoria Fixture Meta 20",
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
    """O `conftest.py` da raiz tira o login dos e2e das Metas 1 a 12. O escopo so vale COM a sessao de verdade."""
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
    from app.rotas import feedback_ia, feedback_professor

    class Gravador(ProvedorFalso):
        """O provedor falso que GRAVA cada pedido (sistema e usuario) tal como iria ao provedor de verdade. `fila` sao as proximas respostas, na ordem."""

        def __init__(self):
            super().__init__()
            self.pedidos: list[tuple[str, str]] = []
            self.fila: list[str] = []
            self.gancho = None  # roda UMA vez no meio da chamada (a noite que chega enquanto o provedor responde)

        def completar(self, sistema, usuario, timeout_s):
            self.pedidos.append((sistema, usuario))
            if self.gancho is not None:
                gancho, self.gancho = self.gancho, None
                gancho()
            if self.fila:
                return self.fila.pop(0)
            return super().completar(sistema, usuario, timeout_s)

    base = tmp_path_factory.mktemp("e2e_meta20")
    guarda = base / "guarda"
    guarda.mkdir()
    (guarda / "sitecustomize.py").write_text(GUARDA, encoding="utf-8")
    fx = base / "fx"
    fx.mkdir()
    (fx / "identidade.json").write_text(IDENTIDADE, encoding="utf-8")
    url = os.environ.get("E2E_META20_DATABASE_URL") or f"sqlite:///{base / 'treino.db'}"
    assert url.startswith(("sqlite:///", "postgresql+psycopg://"))
    assert ":5433/" not in url and ":8001" not in url and ":8081" not in url and ":8082" not in url  # nunca o banco nem as portas do dia a dia
    if url.startswith("postgresql"):
        assert "@127.0.0.1:" in url, "use 127.0.0.1, nao localhost (no Windows, localhost leva 10 s a cada conexao)"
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
        assert inspect(eng0).get_table_names() == [], "E2E_META20_DATABASE_URL tem de ser um banco vazio e proprio"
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
    app.dependency_overrides[feedback_professor.get_redator] = redator
    log = _Log()
    raiz = logging.getLogger()
    nivel = raiz.level
    raiz.setLevel(logging.DEBUG)
    raiz.addHandler(log)
    hoje = datetime.now(ZoneInfo("America/Sao_Paulo")).date()  # o "hoje" do atleta (ADR 0003): o mesmo fuso das fixtures
    seg = hoje - timedelta(days=hoje.weekday() + 7)  # segunda da ultima semana fechada
    try:
        yield {"client": TestClient(app, raise_server_exceptions=False), "eng": eng, "provedor": provedor, "env": env, "tokens": {},
               "log": log, "base": base, "url": url, "estado": estado, "hoje": hoje, "seg": seg, "ant": seg - timedelta(7), "app": app,
               "velha": seg - timedelta(84)}
    finally:
        raiz.removeHandler(log)
        raiz.setLevel(nivel)
        app.dependency_overrides.clear()
        eng.dispose()


# ---------------------------------------------------------------------------------------------------------------------------------
# Ajudantes
# ---------------------------------------------------------------------------------------------------------------------------------

CONTA = {"professor1": 1, "professor2": 2, "atleta1": 3, "atleta2": 4}  # o id da conta (a ordem do `worker.conta criar`; conferido no 1o teste)
DATAS = re.compile(r"\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}(?!\d)|\d{1,2}/\d{2}/\d{2,4}")
DIA_DA_SEMANA = re.compile(r"\b(segunda|ter[cç]a|quarta|quinta|sexta|s[aá]bado|domingo|seg|ter|qua|qui|sex|s[aá]b|dom)\b[-,. ]", re.I)
MESES = re.compile(r"janeiro|fevereiro|mar[cç]o|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro", re.I)
CAMPOS_DA_MEDIDA = {"medida", "estado", "n", "total", "valor_texto", "normal_texto", "diferenca_texto"}
NUMERO_E_UNIDADE = re.compile(r"\d+( h( \d+ min)?| min| ms| bpm)")
DIFERENCA = re.compile(r"\d+( h( \d+ min)?| min| ms| bpm) (abaixo|acima)")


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


def _ia(ctx, escopo, inicio, n=1, quem=None, **extra):
    corpo = {"escopo": escopo, **({} if inicio is None else {"periodo_inicio": str(inicio)}), **extra}
    return _req(ctx, "post", f"/atletas/{n}/feedback-ia", quem or f"atleta{n}", json=corpo)


def _um(ctx, escopo, inicio, n=1, quem=None):
    return _req(ctx, "get", f"/atletas/{n}/resumos/{escopo}/{inicio}", quem or f"atleta{n}")


def _tela(ctx, escopo="semana", inicio=None, aluno=1, quem="professor1", prof=1):
    q = f"escopo={escopo}" + (f"&periodo_inicio={inicio}" if inicio else "")
    return _req(ctx, "get", f"/professores/{prof}/alunos/{aluno}/feedbacks?{q}", quem)


def _rasc(ctx, escopo, inicio, aluno=1, quem="professor1", prof=1, **k):
    corpo = {"escopo": escopo, **({} if inicio is None else {"periodo_inicio": str(inicio)})}
    return _req(ctx, "post", f"/professores/{prof}/alunos/{aluno}/feedbacks/rascunho", quem, json=corpo, **k)


def _envia(ctx, texto, escopo, inicio, aluno=1, quem="professor1", prof=1):
    return _req(ctx, "put", f"/professores/{prof}/alunos/{aluno}/feedbacks", quem, json={"escopo": escopo, "texto": texto, "periodo_inicio": str(inicio)})


def _frases(ctx, escopo, inicio, aluno=1, quem="professor1", prof=1):
    r = _tela(ctx, escopo, inicio, aluno, quem, prof)
    assert r.status_code == 200, r.text
    return r.json()["resumo_periodo"]["frases"]


def _conecta(ctx, prof, atleta, etiqueta, termo=TERMO):
    r = _req(ctx, "post", f"/professores/{prof}/convites", f"professor{prof}", json={"etiqueta": etiqueta})
    assert r.status_code == 201, r.text
    cod = r.json()["codigo"]
    c = _req(ctx, "post", f"/atletas/{atleta}/convites/consulta", f"atleta{atleta}", json={"codigo": cod})
    assert c.status_code == 200 and c.json()["termo"]["versao"] == TERMO, c.text
    return _req(ctx, "post", f"/atletas/{atleta}/conexoes", f"atleta{atleta}", json={"codigo": cod, "termo_versao": termo}), cod


def _uso(ctx, quem="atleta1", tipo=None):
    tipo = tipo or ("rascunho" if quem.startswith("professor") else "feedback_ia")
    return _sql(ctx, "select count(*) from uso_ia where tipo = :t and conta_id = :c", t=tipo, c=CONTA[quem])[0][0]


def _linha_ia(ctx, escopo, inicio, n=1):
    achadas = _sql(ctx, "select escopo, periodo_inicio, estado, tentativas, motivo, texto from feedback_ia_periodo where atleta_id = :a and escopo = :e", a=n, e=escopo)
    achadas = [x for x in achadas if str(x[1])[:10] == str(inicio)]
    return achadas[0] if achadas else None


def _pacote(ctx, escopo, inicio, atleta=1):
    from app.servicos.fatos_periodo_banco import fatos_do_periodo

    with Session(ctx["eng"]) as s:
        return fatos_do_periodo(s, atleta, escopo, inicio)


def _recup(ctx, escopo, inicio, atleta=1):
    from app.servicos.recuperacao_periodo_banco import recuperacao_do_periodo

    with Session(ctx["eng"]) as s:
        return recuperacao_do_periodo(s, atleta, escopo, inicio)


def _ids_da_semana(ctx, inicio, atleta=1):
    from app.db.models import Atividade
    from sqlalchemy import select

    with Session(ctx["eng"]) as s:
        ids = []
        for a in s.scalars(select(Atividade).where(Atividade.atleta_id == atleta)):
            local = (a.inicio + timedelta(minutes=a.fuso_min if a.fuso_min is not None else -180)).date()
            if inicio <= local <= inicio + timedelta(6):
                ids.append(a.id)
        return ids


def _dor(ctx, inicio, valor, atleta=1):
    """Liga (ou desliga) a dor no primeiro treino da semana (a tabela exige `nada_a_relatar` falso para haver dor)."""
    ids = _ids_da_semana(ctx, inicio, atleta)
    assert ids
    alvo = ids[0]
    if valor:
        (nada,), = _sql(ctx, "select nada_a_relatar from checkin_treino where atividade_id = :i", i=alvo)
        ctx.setdefault("dor_antes", {})[alvo] = nada
        _sql(ctx, "update checkin_treino set dor = :v, nada_a_relatar = :f where atividade_id = :i", v=True, f=False, i=alvo)
    else:
        for i, nada in list(ctx.get("dor_antes", {}).items()):
            _sql(ctx, "update checkin_treino set dor = :v, nada_a_relatar = :n where atividade_id = :i", v=False, n=bool(nada), i=i)
        ctx["dor_antes"] = {}
    return ids[:1]


def _com_treino(ctx, escopo, inicio, n=1):
    return _um(ctx, escopo, inicio, n).status_code == 200


def _medidas(fatos):
    """`{medida: (estado, n, total)}` do bloco `recuperacao` do pedido."""
    return {m["medida"]: (m["estado"], m["n"], m["total"]) for m in fatos["recuperacao"]["medidas"]}


def _ultimo(ctx):
    return ctx["provedor"].pedidos[-1]


def _confere_pedido(ctx, pedido, escopo, esperado, estado_do_bloco="ok", atleta=1, rascunho=False):
    """O corpo do pedido ao provedor: so a lista fechada de campos da recuperacao e nada do que a ADR 0019 (adendo 3) proibe. `esperado` e
    `{medida: (estado, n, total)}`; uma medida `sem_dado` NAO aparece."""
    from app.llm import limites_feedback as lim

    sistema, usuario = pedido
    corpo = json.loads(usuario)
    assert set(corpo) <= ({"fatos", "exemplos", "reprovado_antes_por"} if rascunho else {"fatos", "reprovado_antes_por"}), set(corpo)
    fatos = corpo["fatos"]
    assert fatos["versao"] == "fatos_periodo@2" and fatos["periodo"]["escopo"] == escopo
    chaves = list(fatos)
    assert chaves[chaves.index("checkins") + 1] == "recuperacao"
    bloco = fatos["recuperacao"]
    assert set(bloco) == {"estado", "medidas"} and bloco["estado"] == estado_do_bloco, bloco
    assert _medidas(fatos) == esperado, _medidas(fatos)
    assert [m["medida"] for m in bloco["medidas"]] == [x for x in ("sono", "vfc", "fc_repouso") if x in esperado]  # a ordem do adendo
    for m in bloco["medidas"]:
        assert set(m) <= CAMPOS_DA_MEDIDA, m
        assert m["total"] == (14 if escopo == "quinzena" else 7) and 0 < m["n"] <= m["total"]
        estado = m["estado"]
        if estado == "poucas_noites":  # so `n` e `total`: sem valor e sem comparacao
            assert set(m) == {"medida", "estado", "n", "total"} and m["n"] < (8 if escopo == "quinzena" else 4)
        elif estado == "aprendendo":  # o valor, nada de normal
            assert set(m) == {"medida", "estado", "n", "total", "valor_texto"}
        elif estado == "dentro":
            assert set(m) == {"medida", "estado", "n", "total", "valor_texto", "normal_texto"}
        else:
            assert estado in ("abaixo", "acima") and set(m) == CAMPOS_DA_MEDIDA
            assert DIFERENCA.fullmatch(m["diferenca_texto"]) and m["diferenca_texto"].endswith(estado)
        for k in ("valor_texto", "normal_texto"):
            if k in m:
                assert NUMERO_E_UNIDADE.fullmatch(m[k]), m  # "7 h 3 min", "43 ms", "60 bpm": nunca o cru, a mediana numerica, o desvio ou o z
            if k in m and m["medida"] == "sono":
                assert m[k].endswith(("min", " h")), m
            if k in m and m["medida"] == "vfc":
                assert m[k].endswith(" ms"), m
            if k in m and m["medida"] == "fc_repouso":
                assert m[k].endswith(" bpm"), m
    # o que a ADR proibe, procurado no corpo inteiro (nao so no bloco)
    sem_estado = usuario.replace("poucas_noites", "")  # "poucas_noites" e o nome do estado, nao uma noite
    assert not DATAS.search(usuario), DATAS.findall(usuario)
    assert not DIA_DA_SEMANA.search(usuario) and not MESES.search(usuario)
    assert not re.search(r"noite|mediana|desvio|\bmad\b|\"z\"|\bz\b|sono_s|vfc_ms|fc_repouso_bpm|est[aá]gio|profundo|sono_leve|\brem\b|rem_s|deep|light_sleep|awake|valor_cru|variabilidade|sono_profundo", sem_estado, re.I), re.findall(r"noite|mediana|desvio", sem_estado, re.I)
    assert OBS not in usuario and "MARCA-" not in usuario and MARCA_PROF not in usuario
    assert not re.search(r"Fixture|Carlos|Marina|exemplo\.com|atleta_id|atividade_id|conta_id|professor_id|periodo_inicio", usuario)
    # o valor cru das noites do atleta (sono em segundos, VFC com casa decimal) nunca vai
    for (sono_s, vfc) in _sql(ctx, "select sono_s, vfc_ms from recuperacao_dia where atleta_id = :a", a=atleta):
        if sono_s is not None:
            assert not re.search(rf"(?<!\d){sono_s}(?!\d)", usuario), sono_s
        if vfc is not None and float(vfc) != int(vfc):
            assert str(vfc) not in usuario, vfc
    assert len(sistema) <= lim.PROMPT_MAX_CARACTERES and len(sistema) + len(usuario) <= lim.PEDIDO_MAX_CARACTERES
    assert len(json.dumps(fatos, ensure_ascii=False, separators=(",", ":"))) <= lim.PACOTE_MAX_CARACTERES
    return corpo


def _plano_antigo(ctx):
    """`(quinzena, semana, outra_semana)`: tres periodos com treino do atleta 1, FORA da janela de 28 noites do normal da semana mais recente (5 ou mais
    semanas atras; as fixtures do chat deixam treino em 10, 8 e 6 semanas atras de segunda a sexta e em 9, 7 e 5 no fim de semana). A `semana` comeca 28
    dias depois da `quinzena` (o normal dela sao exatamente as 14 noites da quinzena) e a `outra_semana` 14 dias depois da quinzena."""
    seg = ctx["seg"]
    com_treino = [k for k in range(5, 12) if _com_treino(ctx, "semana", seg - timedelta(7 * k))]
    kq = max(com_treino)
    plano = (seg - timedelta(7 * kq), seg - timedelta(7 * (kq - 4)), seg - timedelta(7 * (kq - 2)))
    assert kq - 4 >= 5 and all(_com_treino(ctx, "semana", x) for x in plano[1:]) and _com_treino(ctx, "quinzena", plano[0]), (kq, com_treino)
    return plano


def _grava_noites(ctx, atleta, fn):
    with Session(ctx["eng"]) as s:
        fn(s)


def _zera_uso(ctx):
    _sql(ctx, "delete from uso_ia")


# ---------------------------------------------------------------------------------------------------------------------------------
# Passos 1 a 5: banco, contas, noites sinteticas, atleta sem professor, conexoes
# ---------------------------------------------------------------------------------------------------------------------------------

def test_banco_na_0024_sem_migracao_nova_e_a_carga_do_guia(ctx):
    # NAO COBRE: migrar um banco que ja tem dado; os limites de faixa das tres medidas (o CHECK da tabela e do #372).
    (versao,), = _sql(ctx, "select version_num from alembic_version")
    assert versao >= "0024"  # sem migracao nova na Meta 20: a `recuperacao_dia` e da `0014`
    colunas = {c["name"] for c in inspect(ctx["eng"]).get_columns("recuperacao_dia")}
    assert {"atleta_id", "origem", "noite", "sono_s", "vfc_ms", "fc_repouso_bpm", "versao_leitura", "importado_em"} <= colunas
    assert {"feedback_ia_periodo", "uso_ia", "feedback_professor"} <= set(inspect(ctx["eng"]).get_table_names())
    assert [e for (e,) in _sql(ctx, "select email from conta order by id")] == [f"{q}@exemplo.com" for q in ("professor1", "professor2", "atleta1", "atleta2")]
    assert {e: i for i, e in _sql(ctx, "select id, email from conta")}["atleta1@exemplo.com"] == CONTA["atleta1"]
    assert ctx["provedor"].pedidos == [] and "GROQ_API_KEY" not in ctx["env"] and ctx["env"]["LLM_PROVIDER"] == "falso"


def test_noites_sinteticas_no_banco_com_as_contagens_do_guia(ctx):
    # NAO COBRE: a busca no Garmin (as noites entram direto no banco); noite real; estagios do sono (a tabela nao tem a coluna).
    seg = ctx["seg"]

    def semear(s):
        # Atleta 1: normal de 14 noites; na semana: sono em 6 noites (dentro), VFC em 5 (abaixo), FC de repouso em 6 (acima). Sem decimais "reconheciveis"
        # no pacote: o valor cru da VFC tem casas (41,37...) para o teste procurar o cru no corpo do pedido.
        nt.normal(s, 1, seg)
        nt.periodo(s, 1, seg, sono=nt.SONO_DENTRO, vfc=[41.37, 43.0, 43.0, 44.0, 45.0], fc=nt.FC_ACIMA)
        # Atleta 2: sono em 3 noites (poucas_noites), VFC em nenhuma (sem_dado), FC com normal de 13 noites (aprendendo) e 5 noites na semana
        nt.normal(s, 2, seg, sono=nt.SONO_MIN, vfc=[], fc=nt.FC[:13])
        nt.periodo(s, 2, seg, sono=[420, 430, 440], vfc=[], fc=[58, 59, 60, 60, 61])

    _grava_noites(ctx, 1, semear)
    r = _sql(ctx, "select atleta_id, min(noite), max(noite), count(*), count(sono_s), count(vfc_ms), count(fc_repouso_bpm) from recuperacao_dia group by 1 order by 1")
    assert [(a, str(i)[:10], str(f)[:10], *c) for a, i, f, *c in r] == [
        (1, str(seg - timedelta(14)), str(seg + timedelta(5)), 20, 20, 19, 20),
        (2, str(seg - timedelta(14)), str(seg + timedelta(4)), 19, 17, 0, 18)]
    assert _sql(ctx, "select count(*) from recuperacao_dia where noite > :d", d=(seg + timedelta(6)).isoformat()) == [(0,)]
    # a recuperacao e dado de saude: nenhuma rota do atleta nem do professor devolve a tabela (nada de `recuperacao_dia` no contrato)
    caminhos = ctx["client"].get("/openapi.json").json()
    assert "recuperacao_dia" not in json.dumps(caminhos["paths"]) and not [p for p in caminhos["paths"] if "noite" in p]


def test_toda_rota_exige_sessao_e_os_erros_vem_sem_cache(ctx):
    # NAO COBRE: token expirado ou de outro papel em cada rota; so os quatro caminhos da Meta 20.
    c = ctx["client"]
    seg = ctx["seg"]
    for metodo, rota, corpo in (
        ("post", "/atletas/1/feedback-ia", {"escopo": "semana", "periodo_inicio": str(seg)}),
        ("get", f"/atletas/1/resumos/semana/{seg}", None),
        ("post", "/professores/1/alunos/1/feedbacks/rascunho", {"escopo": "semana", "periodo_inicio": str(seg)}),
        ("get", f"/professores/1/alunos/1/feedbacks?escopo=semana&periodo_inicio={seg}", None),
    ):
        r = getattr(c, metodo)(rota, **({"json": corpo} if corpo is not None else {}))
        assert r.status_code == 401 and r.headers["cache-control"] == "no-store", (metodo, rota, r.status_code)
    c.cookies.clear()
    assert ctx["provedor"].pedidos == []


def test_atleta_sem_professor_pede_a_ia_e_o_pedido_leva_so_o_estado_n_e_total_das_medidas_sem_comparacao(ctx):
    # NAO COBRE: a consulta de LGPD do atleta sem professor (ele nao aceita termo nenhum e o sono vai ao provedor no toque: ADR 0019, adendo 3, 5 e 6); a tela do app.
    """Atleta 2 ainda sem nenhum professor: semana `poucas_noites` (sono, 3 de 7), `aprendendo` (FC de repouso) e `sem_dado` (VFC, nao aparece)."""
    seg = ctx["seg"]
    assert _sql(ctx, "select count(*) from vinculo_professor_atleta") == [(0,)]
    n = len(ctx["provedor"].pedidos)
    r = _ia(ctx, "semana", seg, 2)
    assert r.status_code == 200 and r.json()["estado"] == "pronto" and r.json()["origem_texto"] == "ia", r.text
    assert len(ctx["provedor"].pedidos) == n + 1 and _uso(ctx, "atleta2") == 1
    corpo = _confere_pedido(ctx, _ultimo(ctx), "semana", {"sono": ("poucas_noites", 3, 7), "fc_repouso": ("aprendendo", 5, 7)}, atleta=2)
    assert set(corpo) == {"fatos"}  # o botao nao leva exemplos
    m = {x["medida"]: x for x in corpo["fatos"]["recuperacao"]["medidas"]}
    assert m["fc_repouso"]["valor_texto"] == "60 bpm" and "vfc" not in m  # a VFC sem nenhuma noite nao e citada
    # nenhum professor: a tela do Carlos e a do rascunho dao 404 e nada vai ao provedor
    for r in (_tela(ctx, "semana", seg, aluno=2), _rasc(ctx, "semana", seg, aluno=2)):
        assert r.status_code == 404, r.text
    assert len(ctx["provedor"].pedidos) == n + 1 and _uso(ctx, "professor1") == 0


def test_os_atletas_se_conectam_no_termo_2_o_1_ao_carlos_e_o_2_a_marina(ctx):
    # NAO COBRE: a tela do convite; um `termo@3` (nao existe); o reaceite pela tela.
    r, _ = _conecta(ctx, 1, 1, "Atleta 1")
    assert r.status_code == 201 and r.json()["termo_versao"] == TERMO
    r, _ = _conecta(ctx, 2, 2, "Atleta 2")
    assert r.status_code == 201 and r.json()["termo_versao"] == TERMO
    assert _sql(ctx, "select professor_id, atleta_id, termo_versao from vinculo_professor_atleta order by 1") == [(1, 1, TERMO), (2, 2, TERMO)]
    # 409 ja_conectado (o codigo novo nao e gasto) e 409 termo_desatualizado (nao existe `termo@3`: a versao segue a mesma)
    r, _ = _conecta(ctx, 1, 1, "de novo")
    assert r.status_code == 409 and r.json()["detail"][0]["type"] == "ja_conectado", r.text
    r, _ = _conecta(ctx, 2, 1, "termo velho", termo="termo@1")
    assert r.status_code == 409 and r.json()["detail"][0]["type"] == "termo_desatualizado", r.text
    r, _ = _conecta(ctx, 2, 1, "termo novo", termo="termo@3")  # nao existe `termo@3`: a frase da recuperacao entrou no `termo@2`, sem reaceite
    assert r.status_code == 409 and r.json()["detail"][0]["type"] == "termo_desatualizado", r.text
    assert [a["atleta_id"] for a in _req(ctx, "get", "/professores/1/alunos", "professor1").json()] == [1]
    assert [a["atleta_id"] for a in _req(ctx, "get", "/professores/2/alunos", "professor2").json()] == [2]


# ---------------------------------------------------------------------------------------------------------------------------------
# Passo 6: as linhas da recuperacao na tela do professor (`resumo_periodo.frases`)
# ---------------------------------------------------------------------------------------------------------------------------------

def test_as_linhas_da_recuperacao_na_tela_do_professor_ate_90_caracteres_na_ordem_do_adendo(ctx):
    # NAO COBRE: a TELA do professor (so a API): largura, quebra de linha, `fontScale`, 360 e 390, claro e escuro; frases de uma quinzena `abaixo` e `acima` (so no teste dos seis estados).
    seg, ant = ctx["seg"], ctx["ant"]
    f = _frases(ctx, "semana", seg)
    rec = f[-3:]
    assert rec == ["Sono: 7 h 3 min por noite, dentro do normal.", "VFC: 43 ms, 5 ms abaixo do normal de 48 ms.",
                   "FC de repouso: 60 bpm, 8 bpm acima do normal de 52 bpm."], f
    assert [len(x) for x in rec] == [44, 43, 55] and all(len(x) <= 90 for x in f)
    assert not any(re.search(r"\bvoc[eê]\b", x, re.I) for x in rec) and not any(DATAS.search(x) or "noite" in x.replace("por noite", "") for x in rec)
    # a quinzena: as tres `aprendendo` (so 7 das 14 noites do normal ficam antes da primeira semana), com o valor e sem o normal
    q = _frases(ctx, "quinzena", ant)[-3:]
    assert q == ["Sono: 7 h 20 min por noite, ainda sem o normal para comparar.", "VFC: 48 ms, ainda sem o normal para comparar.",
                 "FC de repouso: 56 bpm, ainda sem o normal para comparar."], q
    # atleta 2 (professora Marina): `poucas_noites` com a frase fixa, `aprendendo`, e a VFC (`sem_dado`) sem linha nenhuma
    p = _frases(ctx, "semana", seg, aluno=2, quem="professor2", prof=2)[-2:]
    assert p == ["Sono: 3 de 7 noites com dado nesta semana; sem comparação com o normal.", "FC de repouso: 60 bpm, ainda sem o normal para comparar."], p
    assert not [x for x in _frases(ctx, "semana", seg, aluno=2, quem="professor2", prof=2) if x.startswith("VFC")]
    # a ordem: as linhas vem DEPOIS da dor e antes do "Ha mais N tipos" (quando existir)
    _dor(ctx, seg, True)
    try:
        f = _frases(ctx, "semana", seg)
        dor = [i for i, x in enumerate(f) if "dor" in x.lower()]
        assert dor and dor[-1] < f.index(rec[0]) and f[-3:] == rec, f
    finally:
        _dor(ctx, seg, False)


def test_periodo_sem_noite_gravada_nao_tem_linha_da_recuperacao_e_o_resto_do_resumo_segue(ctx):
    # NAO COBRE: um atleta que nunca teve nenhuma noite (so o periodo antes da primeira noite); o texto do app para o periodo sem treino.
    seg = ctx["seg"]
    primeira = seg - timedelta(14)
    sem_noite = [seg - timedelta(7 * k) for k in range(3, 11) if seg - timedelta(7 * k) + timedelta(6) < primeira and _com_treino(ctx, "semana", seg - timedelta(7 * k))]
    assert sem_noite, "as fixtures do chat deixam semanas com treino antes da primeira noite"
    inicio = sem_noite[0]
    assert _recup(ctx, "semana", inicio).estado == "sem_dado"
    f = _frases(ctx, "semana", inicio)
    assert f and not [x for x in f if x.startswith(("Sono:", "VFC:", "FC de repouso:"))] and all(len(x) <= 90 for x in f)
    r = _tela(ctx, "semana", inicio).json()
    assert r["resumo_periodo"]["sem_treinos_texto"] is None and r["rascunho_disponivel"] is True
    # o pacote tem o bloco `sem_dado` e nenhuma medida; o prompt nao fala de nada (nada a citar)
    pacote = _pacote(ctx, "semana", inicio)
    assert pacote["recuperacao"] == {"estado": "sem_dado", "medidas": []} and list(pacote)[-1] == "recuperacao"
    ctx["sem_noite"] = inicio


# ---------------------------------------------------------------------------------------------------------------------------------
# Passos 7 e 8: o rascunho do professor e o botao do atleta
# ---------------------------------------------------------------------------------------------------------------------------------

def test_rascunho_do_professor_leva_a_recuperacao_e_a_observacao_do_checkin_nao_vai(ctx):
    # NAO COBRE: o texto de um modelo de verdade; o rascunho de treino; a edicao e o envio do texto; a tela.
    from app.llm import prompt_rascunho

    seg, ant = ctx["seg"], ctx["ant"]
    assert _sql(ctx, "update checkin_treino set texto = :t where nada_a_relatar = :f and atividade_id in (select id from atividade where atleta_id = 1)", t=OBS, f=False) == []
    assert _sql(ctx, "select count(*) from checkin_treino where texto = :t", t=OBS)[0][0] >= 1
    _zera_uso(ctx)
    esperado = {"semana": {"sono": ("dentro", 6, 7), "vfc": ("abaixo", 5, 7), "fc_repouso": ("acima", 6, 7)},
                "quinzena": {"sono": ("aprendendo", 13, 14), "vfc": ("aprendendo", 12, 14), "fc_repouso": ("aprendendo", 13, 14)}}
    for escopo, inicio in (("semana", seg), ("quinzena", ant)):
        n = len(ctx["provedor"].pedidos)
        r = _rasc(ctx, escopo, inicio)
        assert r.status_code == 200 and r.json()["motivo"] is None and r.json()["texto"] == ctx["provedor"].TEXTO_BOM, r.text
        assert len(ctx["provedor"].pedidos) == n + 1
        sistema = _ultimo(ctx)[0]
        assert sistema == prompt_rascunho.TEXTO and prompt_rascunho.VERSAO == "rascunho_prompt@3"
        corpo = _confere_pedido(ctx, _ultimo(ctx), escopo, esperado[escopo], rascunho=True)
        assert corpo["exemplos"] == [] and corpo["fatos"] == _pacote(ctx, escopo, inicio)  # o pacote da camada, igual
        assert r.json()["sem_exemplos_texto"] and "ainda não tem feedbacks enviados" in r.json()["sem_exemplos_texto"]
    assert _uso(ctx, "professor1") == 2 and _uso(ctx, "atleta1") == 0  # cada rascunho gasta 1 do PROFESSOR; o do atleta nao e tocado
    assert _sql(ctx, "select count(*) from feedback_ia_periodo") == [(1,)]  # o rascunho nao grava texto (so o botao do atleta 2 gravou o dele)
    assert _sql(ctx, "select count(*) from feedback_professor") == [(0,)]
    # o professor da Marina pede o do atleta 2 e o Carlos nao consegue (outro professor): 404, sem provedor, sem gastar
    n, uso = len(ctx["provedor"].pedidos), _uso(ctx, "professor1")
    r = _rasc(ctx, "semana", seg, aluno=2)
    assert r.status_code == 404 and len(ctx["provedor"].pedidos) == n and _uso(ctx, "professor1") == uso
    r = _rasc(ctx, "semana", seg, aluno=2, quem="professor2", prof=2)
    assert r.status_code == 200 and r.json()["texto"]
    _confere_pedido(ctx, _ultimo(ctx), "semana", {"sono": ("poucas_noites", 3, 7), "fc_repouso": ("aprendendo", 5, 7)}, atleta=2, rascunho=True)
    assert _uso(ctx, "professor2") == 1


def test_botao_do_atleta_leva_o_mesmo_pacote_da_recuperacao_e_so_ele(ctx):
    # NAO COBRE: o Groq e os prompts `@4`; o texto de um modelo citando a recuperacao; a tela do atleta.
    from app.llm import prompt_periodo

    seg, ant = ctx["seg"], ctx["ant"]
    esperado = {"semana": {"sono": ("dentro", 6, 7), "vfc": ("abaixo", 5, 7), "fc_repouso": ("acima", 6, 7)},
                "quinzena": {"sono": ("aprendendo", 13, 14), "vfc": ("aprendendo", 12, 14), "fc_repouso": ("aprendendo", 13, 14)}}
    for escopo, inicio in (("semana", seg), ("quinzena", ant)):
        n, uso = len(ctx["provedor"].pedidos), _uso(ctx, "atleta1")
        r = _ia(ctx, escopo, inicio)
        assert r.status_code == 200 and r.json()["estado"] == "pronto" and r.json()["origem_texto"] == "ia", r.text
        assert len(ctx["provedor"].pedidos) == n + 1 and _uso(ctx, "atleta1") == uso + 1
        sistema = _ultimo(ctx)[0]
        assert sistema == prompt_periodo.TEXTO and prompt_periodo.VERSAO == "feedback_periodo_prompt@3"
        corpo = _confere_pedido(ctx, _ultimo(ctx), escopo, esperado[escopo])
        assert set(corpo) == {"fatos"} and corpo["fatos"] == _pacote(ctx, escopo, inicio)  # nem exemplos, nem texto do professor
        ctx[f"pedido_{escopo}"] = _ultimo(ctx)
    # o mesmo pacote do rascunho: o que o professor e o atleta mandam e igual (a recuperacao nao muda com quem pede)
    assert json.loads(ctx["pedido_semana"][1])["fatos"] == _pacote(ctx, "semana", seg)
    assert _linha_ia(ctx, "semana", seg)[2:5] == ("pronto", 1, None) and _uso(ctx, "atleta1") == 2
    # guardado em dia: de novo sem provedor e sem gastar
    n = len(ctx["provedor"].pedidos)
    assert _ia(ctx, "semana", seg).json()["estado"] == "pronto" and len(ctx["provedor"].pedidos) == n and _uso(ctx, "atleta1") == 2


def test_periodo_sem_noite_pede_a_ia_com_o_bloco_sem_dado_e_sem_citar_nada(ctx):
    # NAO COBRE: o que um modelo escreveria sem a recuperacao (so que o pedido nao a cita).
    inicio = ctx["sem_noite"]
    n, uso = len(ctx["provedor"].pedidos), _uso(ctx, "atleta1")
    r = _ia(ctx, "semana", inicio)
    assert r.status_code == 200 and r.json()["estado"] == "pronto", r.text
    assert len(ctx["provedor"].pedidos) == n + 1 and _uso(ctx, "atleta1") == uso + 1
    corpo = _confere_pedido(ctx, _ultimo(ctx), "semana", {}, estado_do_bloco="sem_dado")
    assert corpo["fatos"]["recuperacao"] == {"estado": "sem_dado", "medidas": []}
    # o professor pede o rascunho do mesmo periodo: o mesmo bloco
    r = _rasc(ctx, "semana", inicio)
    assert r.status_code == 200
    _confere_pedido(ctx, _ultimo(ctx), "semana", {}, estado_do_bloco="sem_dado", rascunho=True)


def test_os_seis_estados_no_pedido_semana_e_quinzena_fora_da_semana_mais_recente(ctx):
    # NAO COBRE: os seis estados com o dado ao vivo do Garmin; |z| exatamente no limite da VFC (ver o xfail do #917); mediana de numero par de noites na quinzena.
    """`dentro`, `abaixo`, `acima`, `aprendendo`, `poucas_noites` e `sem_dado` ja apareceram acima (semana mais recente). Aqui os limites: 4 de 7 e 8 de 14
    chegam ao minimo (`ok`), 3 de 7 e 7 de 14 nao; uma medida sem nenhuma noite (`sem_dado`) some do pedido; a quinzena tem `dentro`, `abaixo`, `acima`.
    As noites ficam FORA da janela de 28 noites do normal da semana mais recente (o normal dela e `seg-28` a `seg-1`): senao o teste sujaria os outros."""
    quinzena, semana, _ = _plano_antigo(ctx)  # o normal da semana sao as noites da quinzena (so 8 de sono: `aprendendo`)
    sono = [420, 425, 430, 435, 440, 445, 430, 435]  # 8 de 14: o minimo; mediana (430+435)/2 = 432,5 -> 7 h 13 min

    def semear(s):
        nt.normal(s, 1, quinzena)  # as 14 noites antes da quinzena (mediana 7 h 15 min, 48 ms, 52 bpm)
        nt.periodo(s, 1, quinzena, sono=sono, vfc=[40] * 14, fc=[60, 61, 62, 60, 61, 62, 60])  # VFC 14 de 14 (abaixo), FC 7 de 14 (poucas)
        nt.periodo(s, 1, semana, sono=[420, 430, 440, 435], vfc=[40, 41, 42], fc=[])  # sono 4 de 7 (chega ao minimo), VFC 3 de 7 (nao), FC nenhuma

    _grava_noites(ctx, 1, semear)
    _zera_uso(ctx)
    assert _ia(ctx, "quinzena", quinzena).json()["estado"] == "pronto"
    _confere_pedido(ctx, _ultimo(ctx), "quinzena", {"sono": ("dentro", 8, 14), "vfc": ("abaixo", 14, 14), "fc_repouso": ("poucas_noites", 7, 14)})
    assert _frases(ctx, "quinzena", quinzena)[-3:] == [
        "Sono: 7 h 13 min por noite, dentro do normal.", "VFC: 40 ms, 8 ms abaixo do normal de 48 ms.",
        "FC de repouso: 7 de 14 noites com dado nesta quinzena; sem comparação com o normal."]
    assert _ia(ctx, "semana", semana).json()["estado"] == "pronto"
    _confere_pedido(ctx, _ultimo(ctx), "semana", {"sono": ("aprendendo", 4, 7), "vfc": ("poucas_noites", 3, 7)})
    assert _frases(ctx, "semana", semana)[-2:] == ["Sono: 7 h 13 min por noite, ainda sem o normal para comparar.", "VFC: 3 de 7 noites com dado nesta semana; sem comparação com o normal."]
    # `acima` na quinzena: a FC de repouso com 14 noites altas (mediana 61 contra o normal de 52)
    _grava_noites(ctx, 1, lambda s: nt.periodo(s, 1, quinzena, sono=sono, vfc=[40] * 14, fc=[60, 61, 62, 60, 61, 62, 60, 61, 62, 60, 61, 62, 60, 61]))
    assert _frases(ctx, "quinzena", quinzena)[-1] == "FC de repouso: 61 bpm, 9 bpm acima do normal de 52 bpm."
    ctx["quinzena_antiga"], ctx["semana_antiga"] = quinzena, semana


def test_texto_da_ia_que_cita_a_recuperacao_passa_e_o_que_viola_as_regras_e_reprovado_por_codigo(ctx):
    # NAO COBRE: as 7 regras de texto contra texto livre de modelo (so dois textos escritos a mao; o resto esta em `test_checagens_periodo_recuperacao.py`).
    seg = ctx["seg"]
    prov = ctx["provedor"]
    frases = _frases(ctx, "semana", seg)[-3:]
    ok = "Este é um texto de teste do provedor falso.\n" + "\n".join(frases) + "\nNenhum dado real é usado aqui."
    # o atleta 2 tem so `poucas_noites` e `aprendendo`: citar a VFC (sem_dado) ou o sono como se tivesse comparacao reprova
    _sql(ctx, "delete from feedback_ia_periodo where atleta_id = 1 and escopo = 'semana' and periodo_inicio = :p", p=seg.isoformat())
    prov.fila = [ok]
    n = len(prov.pedidos)
    r = _ia(ctx, "semana", seg)
    assert r.status_code == 200 and r.json()["estado"] == "pronto" and r.json()["texto"] == ok, r.text
    assert len(prov.pedidos) == n + 1
    # o texto reprovado nunca vai ao banco nem ao app, e a nova tentativa leva so os codigos
    _sql(ctx, "delete from feedback_ia_periodo where atleta_id = 2")
    ruim = ("Este é um texto de teste do provedor falso.\nVFC: 50 ms, 2 ms acima do normal de 48 ms.\n"
            "Sono: 3 de 7 noites com dado nesta semana; sem comparação com o normal, por causa do calor.\nNenhum dado real é usado aqui.")
    prov.fila = [ruim, ruim]
    n = len(prov.pedidos)
    r = _ia(ctx, "semana", seg, 2)
    assert r.json() == {"estado": "indisponivel", "texto": None, "origem_texto": None, "rodape_texto": None, "mensagem": MSG_INDISPONIVEL, "motivo": "texto_reprovado"}
    assert len(prov.pedidos) == n + 2 and "por causa do calor" not in json.dumps(_sql(ctx, "select * from feedback_ia_periodo"), default=str)
    segundo = json.loads(prov.pedidos[-1][1])
    assert set(segundo) == {"fatos", "reprovado_antes_por"} and "recuperacao_sem_pacote" in segundo["reprovado_antes_por"], segundo["reprovado_antes_por"]
    assert all(re.fullmatch(r"[a-z_]+", c) for c in segundo["reprovado_antes_por"]) and "VFC: 50" not in prov.pedidos[-1][1]
    # o rascunho: a mesma regra (texto que fala da VFC de quem nao tem VFC e reprovado; sem texto, com o motivo)
    prov.fila = [ruim, ruim]
    r = _rasc(ctx, "semana", seg, aluno=2, quem="professor2", prof=2)
    assert r.status_code == 200 and r.json()["texto"] is None and r.json()["motivo"] == "texto_reprovado" and r.json()["mensagem"], r.text
    prov.fila.clear()


def test_a_noite_que_chega_depois_deixa_o_da_ia_desatualizado_e_a_de_outra_semana_ou_outro_atleta_nao(ctx):
    # NAO COBRE: a noite que chega pelo worker (grava-se direto no banco); a `versao_leitura` diferente; a leitura ao mesmo tempo que a gravacao.
    seg, ant = ctx["seg"], ctx["ant"]
    _sql(ctx, "delete from feedback_ia_periodo where atleta_id = 1 and escopo in ('semana', 'quinzena') and periodo_inicio in (:a, :b)", a=seg.isoformat(), b=ant.isoformat())
    _zera_uso(ctx)
    assert _ia(ctx, "semana", seg).json()["estado"] == "pronto" and _ia(ctx, "quinzena", ant).json()["estado"] == "pronto"

    def est(escopo=("semana", seg), n=1):
        return _um(ctx, escopo[0], escopo[1], n).json()["feedback_ia"]["estado"]

    assert est() == "pronto" and est(("quinzena", ant)) == "pronto"
    gasto = _uso(ctx, "atleta1")
    # controle 1: a noite da semana SEGUINTE (outro periodo) e a do atleta 2 na semana SEG nao mudam nada
    _grava_noites(ctx, 1, lambda s: nt.gravar(s, 1, seg + timedelta(7), sono_min=300))
    _grava_noites(ctx, 2, lambda s: nt.gravar(s, 2, seg + timedelta(5), sono_min=400))
    assert est() == "pronto" and est(("quinzena", ant)) == "pronto"
    # controle 2: a noite 29 dias antes da semana (fora da janela do normal de 28) tambem nao muda
    _grava_noites(ctx, 1, lambda s: nt.gravar(s, 1, seg - timedelta(29), sono_min=200, vfc=99.9, fc=99))
    assert est() == "pronto"
    # controle 3: o valor de uma noite que nao e a mediana muda (445 -> 446 min) mas o pacote e o mesmo (so `n` e `*_texto` vao): continua em dia
    _grava_noites(ctx, 1, lambda s: nt.gravar(s, 1, seg + timedelta(5), sono_min=446, fc=61))
    assert est() == "pronto"
    # a noite do DOMINGO do periodo (a 7a de sono): o pacote muda (`n` 6 -> 7)
    _grava_noites(ctx, 1, lambda s: nt.gravar(s, 1, seg + timedelta(6), sono_min=440))
    d = _um(ctx, "semana", seg).json()["feedback_ia"]
    assert d["estado"] == "desatualizado" and d["texto"] is None and d["rodape_texto"] is None, d
    assert est(("quinzena", ant)) == "desatualizado"  # a quinzena contem a semana
    assert est(n=2, escopo=("semana", seg)) in ("nao_pedido", "pronto")  # o atleta 2 nao foi tocado pela noite do atleta 1
    assert _tela(ctx, "semana", seg).json()["feedback_ia"] is None  # o professor so ve texto em dia
    assert _recup(ctx, "semana", seg).medidas[0].n == 7
    assert "Sono: 7 h 5 min por noite, dentro do normal." in _frases(ctx, "semana", seg)
    # a noite da SEGUNDA seguinte pertence ao periodo seguinte: nao e a 8a noite deste
    _grava_noites(ctx, 1, lambda s: nt.gravar(s, 1, seg + timedelta(7), sono_min=310, vfc=30.5, fc=70))
    assert _recup(ctx, "semana", seg).medidas[0].n == 7
    # pedir de novo: gasta 1, o pedido leva n = 7 e nenhuma data; o `desatualizado` some
    n = len(ctx["provedor"].pedidos)
    assert _ia(ctx, "semana", seg).json()["estado"] == "pronto" and _uso(ctx, "atleta1") == gasto + 1 and len(ctx["provedor"].pedidos) == n + 1
    _confere_pedido(ctx, _ultimo(ctx), "semana", {"sono": ("dentro", 7, 7), "vfc": ("abaixo", 5, 7), "fc_repouso": ("acima", 6, 7)})
    assert est() == "pronto" and _tela(ctx, "semana", seg).json()["feedback_ia"]["estado"] == "pronto"
    # a noite que MUDA a medida entre os estados (FC de repouso baixa de 'acima' para outra) tambem desatualiza
    _grava_noites(ctx, 1, lambda s: [nt.gravar(s, 1, seg + timedelta(i), fc=50) for i in range(7)])
    assert est() == "desatualizado"


def test_o_pedido_de_um_periodo_antigo_leva_as_noites_daquele_periodo_e_nao_as_de_hoje(ctx):
    # NAO COBRE: periodo antigo com a quinzena inteira; fuso diferente do de Sao Paulo.
    """A noite do domingo ANTES da semana e a ultima do normal, nao do periodo; a do domingo do fim e a 7a do periodo."""
    semana = ctx["semana_antiga"]
    r = _recup(ctx, "semana", semana)
    assert r.estado == "ok" and [m.estado for m in r.medidas] == ["aprendendo", "poucas_noites", "sem_dado"] and r.medidas[0].n == 4 and r.medidas[0].n_normal == 8
    _grava_noites(ctx, 1, lambda s: nt.gravar(s, 1, semana - timedelta(1), sono_min=500))
    r = _recup(ctx, "semana", semana)
    assert r.medidas[0].n == 4 and r.medidas[0].n_normal == 9  # a vespera entra no normal e nao no periodo
    _grava_noites(ctx, 1, lambda s: nt.gravar(s, 1, semana + timedelta(6), sono_min=450))
    assert _recup(ctx, "semana", semana).medidas[0].n == 5  # o domingo do fim e do periodo
    _grava_noites(ctx, 1, lambda s: nt.gravar(s, 1, semana + timedelta(7), sono_min=450))
    assert _recup(ctx, "semana", semana).medidas[0].n == 5  # a segunda seguinte nao
    _sql(ctx, "delete from recuperacao_dia where atleta_id = 1 and noite = :d", d=(semana + timedelta(7)).isoformat())  # (no fim de semana ela cai na janela da semana mais recente)


def test_noite_que_chega_enquanto_o_provedor_responde_nasce_desatualizada_e_o_toque_seguinte_refaz(ctx):
    # NAO COBRE: o SQLite so prova o fluxo (a corrida de verdade pede o Postgres com duas conexoes); o professor lendo ao mesmo tempo.
    semana = ctx["semana_antiga"]
    prov = ctx["provedor"]
    _sql(ctx, "delete from feedback_ia_periodo where atleta_id = 1 and escopo = 'semana' and periodo_inicio = :p", p=semana.isoformat())
    _zera_uso(ctx)
    prov.gancho = lambda: _grava_noites(ctx, 1, lambda s: nt.gravar(s, 1, semana + timedelta(4), sono_min=445))
    r = _ia(ctx, "semana", semana)
    assert r.status_code == 200 and r.json()["estado"] == "desatualizado" and r.json()["texto"] is None, r.text  # o texto e do pacote de antes da noite: nao sai
    assert _uso(ctx, "atleta1") == 1 and _linha_ia(ctx, "semana", semana)[2:5] == ("pronto", 1, None)
    assert _um(ctx, "semana", semana).json()["feedback_ia"]["estado"] == "desatualizado"
    r = _ia(ctx, "semana", semana)
    assert r.json()["estado"] == "pronto" and _uso(ctx, "atleta1") == 2
    _confere_pedido(ctx, _ultimo(ctx), "semana", {"sono": ("aprendendo", 6, 7), "vfc": ("poucas_noites", 3, 7)})


def test_conexao_que_acaba_durante_a_chamada_do_rascunho_descarta_o_texto(ctx):
    # NAO COBRE: a retirada pela tela; o rascunho do periodo com o provedor lento de verdade.
    seg = ctx["seg"]
    prov = ctx["provedor"]
    _zera_uso(ctx)
    n = len(prov.pedidos)
    prov.gancho = lambda: _sql(ctx, "update vinculo_professor_atleta set termo_versao = 'termo@1' where professor_id = 1 and atleta_id = 1")
    try:
        r = _rasc(ctx, "semana", seg)
        assert r.status_code == 404 and prov.TEXTO_BOM not in r.text and "Sono" not in r.text, r.text  # a conexao acabou: o texto derivado dos dados dele nao sai
        assert len(prov.pedidos) == n + 1 and _uso(ctx, "professor1") == 1  # a chamada foi feita e conta
    finally:
        _sql(ctx, "update vinculo_professor_atleta set termo_versao = :v where professor_id = 1 and atleta_id = 1", v=TERMO)
        prov.gancho = None
    assert _rasc(ctx, "semana", seg).status_code == 200


def test_bloco_poucas_noites_quando_nenhuma_medida_chega_ao_minimo(ctx):
    # NAO COBRE: o bloco `poucas_noites` na quinzena; o texto de um modelo diante dele.
    """O bloco fica `poucas_noites` (e nao `sem_dado`) quando ha noites com dado mas nenhuma medida chega a 4 de 7: o pedido leva so `n` e `total`."""
    _, _, semana = _plano_antigo(ctx)
    _sql(ctx, "delete from recuperacao_dia where atleta_id = 1 and noite between :a and :b", a=semana.isoformat(), b=(semana + timedelta(6)).isoformat())  # (a de controle de 29 noites antes pode cair aqui)
    _grava_noites(ctx, 1, lambda s: nt.periodo(s, 1, semana, sono=[420, 430], vfc=[45], fc=[]))
    r = _recup(ctx, "semana", semana)
    assert r.estado == "poucas_noites" and [m.estado for m in r.medidas] == ["poucas_noites", "poucas_noites", "sem_dado"]
    _zera_uso(ctx)
    assert _ia(ctx, "semana", semana).json()["estado"] == "pronto"
    corpo = _confere_pedido(ctx, _ultimo(ctx), "semana", {"sono": ("poucas_noites", 2, 7), "vfc": ("poucas_noites", 1, 7)}, estado_do_bloco="poucas_noites")
    assert all(set(m) == {"medida", "estado", "n", "total"} for m in corpo["fatos"]["recuperacao"]["medidas"])
    assert _frases(ctx, "semana", semana)[-2:] == ["Sono: 2 de 7 noites com dado nesta semana; sem comparação com o normal.",
                                                   "VFC: 1 de 7 noites com dado nesta semana; sem comparação com o normal."]
    assert _rasc(ctx, "semana", semana).status_code == 200
    _confere_pedido(ctx, _ultimo(ctx), "semana", {"sono": ("poucas_noites", 2, 7), "vfc": ("poucas_noites", 1, 7)}, estado_do_bloco="poucas_noites", rascunho=True)


# ---------------------------------------------------------------------------------------------------------------------------------
# Relogio fixo: quinzena que cruza o ano, meia-noite local, horario de verao
# ---------------------------------------------------------------------------------------------------------------------------------

def _relogio(ctx, instante):
    from app.rotas import feedback_ia
    from app.servicos.professor import agora_utc

    ctx["app"].dependency_overrides[feedback_ia.relogio] = lambda: instante
    ctx["app"].dependency_overrides[agora_utc] = lambda: instante


def _solta_relogio(ctx):
    from app.rotas import feedback_ia
    from app.servicos.professor import agora_utc

    ctx["app"].dependency_overrides.pop(feedback_ia.relogio, None)
    ctx["app"].dependency_overrides.pop(agora_utc, None)


def test_quinzena_que_cruza_o_ano_e_o_normal_que_cruza_o_ano(ctx):
    # NAO COBRE: o `fontScale` e a largura da tela do `periodo_texto` com o ano (31 caracteres); o ano bissexto; o professor lendo a quinzena (so o botao do atleta e o servico).
    """Datas fixas (so aqui): quinzena de 28/12/2026 a 10/01/2027 e semana de 04/01/2027 (cujo normal de 28 noites vai de 07/12 a 03/01). Atleta 3, so dele."""
    from app.db.models import Atividade, Atleta

    with Session(ctx["eng"]) as s:
        s.add(Atleta(id=3, nome="Atleta Fixture Ano"))
        s.flush()
        for fid, quando in (("ano-1", datetime(2026, 12, 30, 12, 0, tzinfo=UTC)), ("ano-2", datetime(2027, 1, 6, 12, 0, tzinfo=UTC))):
            s.add(Atividade(atleta_id=3, fonte="fit_upload", fonte_id=fid, modalidade="corrida", inicio=quando, fuso_min=-180, duracao_s=3000, distancia_m=8000))
        s.commit()
    _roda(["-m", "worker.conta", "criar", "--email", "atleta3@exemplo.com", "--atleta", "3", "--senha-stdin"], ctx["env"], entrada=SENHA)
    CONTA["atleta3"] = _sql(ctx, "select id from conta where atleta_id = 3")[0][0]
    d = date(2026, 12, 28)  # segunda

    def semear(s):
        # normal: as 28 noites de 30/11 a 27/12, constantes (sono 7 h, VFC 50 ms, FC 55 bpm)
        for i in range(28):
            nt.gravar(s, 3, date(2026, 11, 30) + timedelta(i), sono_min=420, vfc=50.0, fc=55)
        # periodo: 28/12 a 10/01 (14 noites), sono 8 h, VFC 40 ms, FC 55 bpm (igual ao normal)
        for i in range(14):
            nt.gravar(s, 3, d + timedelta(i), sono_min=480, vfc=40.0, fc=55)
        nt.gravar(s, 3, date(2027, 1, 11), sono_min=100, vfc=10.0, fc=90)  # a noite da segunda 11/01 e do periodo seguinte: nao entra

    _grava_noites(ctx, 3, semear)
    r = _recup(ctx, "quinzena", d, 3)
    assert [(m.chave, m.estado, m.n, m.total) for m in r.medidas] == [("sono", "acima", 14, 14), ("vfc", "abaixo", 14, 14), ("fc_repouso", "dentro", 14, 14)]
    assert [m.valor_texto for m in r.medidas] == ["8 h", "40 ms", "55 bpm"] and [m.normal_texto for m in r.medidas] == ["7 h", "50 ms", "55 bpm"]
    assert [m.diferenca_texto for m in r.medidas] == ["1 h acima", "10 ms abaixo", None]
    # a janela do normal e de 28 noites: a de 29/11 (a 29a antes) e de fora e a de 30/11 (a 28a) e de dentro
    assert all(m.n_normal == 28 for m in r.medidas)
    _grava_noites(ctx, 3, lambda s: nt.gravar(s, 3, date(2026, 11, 29), sono_min=60, vfc=99.0, fc=99))
    assert [(m.estado, m.n_normal, m.mediana) for m in _recup(ctx, "quinzena", d, 3).medidas] == [(m.estado, 28, m.mediana) for m in r.medidas]
    # a semana de 04/01 (o normal vai de 07/12 a 03/01: 21 noites de antes de 28/12 e 7 do periodo anterior): mediana 7 h (21 de 28), a mesma
    semana = date(2027, 1, 4)
    r = _recup(ctx, "semana", semana, 3)
    assert [(m.estado, m.n, m.valor_texto, m.normal_texto) for m in r.medidas][0] == ("acima", 7, "8 h", "7 h"), r.medidas[0]
    # pela API, com o relogio fixo em 01/02/2027 (segunda): a quinzena esta fechada e dentro das 12 semanas
    _relogio(ctx, datetime(2027, 2, 1, 15, 0, tzinfo=UTC))
    try:
        uso = _sql(ctx, "select count(*) from uso_ia")[0][0]
        n = len(ctx["provedor"].pedidos)
        r = _ia(ctx, "quinzena", d, 3)
        assert r.status_code == 200 and r.json()["estado"] == "pronto", r.text
        assert len(ctx["provedor"].pedidos) == n + 1 and _sql(ctx, "select count(*) from uso_ia")[0][0] == uso + 1
        corpo = _confere_pedido(ctx, _ultimo(ctx), "quinzena", {"sono": ("acima", 14, 14), "vfc": ("abaixo", 14, 14), "fc_repouso": ("dentro", 14, 14)}, atleta=3)
        assert "2026" not in _ultimo(ctx)[1] and "2027" not in _ultimo(ctx)[1] and "dezembro" not in _ultimo(ctx)[1].lower()
        assert corpo["fatos"]["periodo"]["escopo"] == "quinzena"
        lista = _req(ctx, "get", "/atletas/3/resumos", "atleta3").json()["itens"]
        assert [(i["escopo"], i["periodo_inicio"]) for i in lista] == [("quinzena", "2026-12-28")]
        assert lista[0]["periodo_texto"] == "Quinzena de 28/12/26 a 10/01/27", lista[0]  # com o ano nas duas datas: nao ambiguo
        # a semana de 04/01 (normal que cruza o ano) pelo botao
        assert _ia(ctx, "semana", semana, 3).status_code == 200
        _confere_pedido(ctx, _ultimo(ctx), "semana", {"sono": ("acima", 7, 7), "vfc": ("abaixo", 7, 7), "fc_repouso": ("dentro", 7, 7)}, atleta=3)
    finally:
        _solta_relogio(ctx)


def test_a_semana_so_fecha_a_meia_noite_local_e_sem_horario_de_verao(ctx):
    # NAO COBRE: outro fuso (so o de Sao Paulo, -03:00); um treino do atleta em outro fuso; a data de verao de antes de 2019 (nao existe mais).
    """O periodo fecha a 00:00 do FUSO DO ATLETA (UTC-3, sem horario de verao desde 2019), nao a 00:00 UTC. 03:00 UTC de segunda e meia-noite em Sao Paulo."""
    seg = ctx["seg"]
    domingo_2359_local = datetime.combine(seg + timedelta(7), datetime.min.time(), tzinfo=UTC) + timedelta(hours=2, minutes=59)  # 23:59 de domingo em SP
    segunda_0000_local = domingo_2359_local + timedelta(minutes=1)
    assert _sql(ctx, "select distinct fuso_min from atividade where atleta_id = 1") in ([(-180,)], [(-180,), (None,)], [(None,), (-180,)])
    _sql(ctx, "delete from feedback_ia_periodo where atleta_id = 1 and escopo = 'semana' and periodo_inicio = :p", p=seg.isoformat())
    uso = _uso(ctx, "atleta1")
    try:
        _relogio(ctx, domingo_2359_local)
        r = _ia(ctx, "semana", seg)
        assert r.status_code == 422 and r.json()["detail"][0]["type"] == "periodo_invalido" and "ainda não terminou" in r.json()["detail"][0]["msg"], r.text
        assert _uso(ctx, "atleta1") == uso
        _relogio(ctx, segunda_0000_local)
        r = _ia(ctx, "semana", seg)
        assert r.status_code == 200 and r.json()["estado"] == "pronto", r.text
    finally:
        _solta_relogio(ctx)


@pytest.mark.xfail(strict=True, reason="#917: VFC exatamente em |z| = 2,0 sai `dentro` por ponto flutuante (o limite deveria pertencer ao estado)")
def test_limite_de_z_igual_a_2_pertence_ao_estado_tambem_na_vfc(ctx):
    # NAO COBRE: a FC de repouso e o sono no limite (passam hoje); a `recuperacao@1` do dia e a linha de base do treino (podem ter o mesmo problema: nao conferi).
    """Achado desta QA (#917). Normal de VFC: 44 a 52 (mediana 48, desvio 2,4); semana de VFC 52,8 e 43,2: a conta exata e |z| = 2,0 (`acima` e `abaixo`)."""
    inicio = date(2027, 3, 1)  # segunda; atleta 3, noites so dele e so desta janela (fev/2027)
    normal = [44, 45, 46, 46, 47, 47, 48, 48, 48, 49, 49, 50, 51, 52] * 2

    def semear(s):
        for i, v in enumerate(normal):
            nt.gravar(s, 3, date(2027, 2, 1) + timedelta(i), vfc=float(v))
        for i in range(5):
            nt.gravar(s, 3, inicio + timedelta(i), vfc=52.8)

    _grava_noites(ctx, 3, semear)
    assert _recup(ctx, "semana", inicio, 3).medidas[1].estado == "acima"


# ---------------------------------------------------------------------------------------------------------------------------------
# O termo
# ---------------------------------------------------------------------------------------------------------------------------------

def test_o_termo_2_tem_a_frase_nova_cada_medida_com_a_sua_frase_e_sem_termo_3(ctx):
    # NAO COBRE: a leitura do termo pelo atleta na tela; a conferencia juridica (LGPD); o texto dos outros blocos do termo.
    from app.servicos import consentimento as cons

    r = _req(ctx, "get", "/termo-de-consentimento", "atleta1")
    assert r.status_code == 200 and r.json()["versao"] == TERMO and cons.TERMO_VIGENTE == TERMO
    termo = r.json()["texto"]
    assert "termo@3" not in termo and "poderá incluir" not in termo and "Mais adiante" not in termo  # a frase no presente (#898)
    frase = "O resumo também leva o sono, a variabilidade da frequência cardíaca e a frequência cardíaca de repouso do período"
    assert frase in termo
    por_medida = {"sono": "o sono", "vfc": "a variabilidade da frequência cardíaca", "fc_repouso": "a frequência cardíaca de repouso"}
    for pedido in (ctx["pedido_semana"], ctx["pedido_quinzena"]):  # o pedido do BOTAO, gravado pelo provedor
        medidas = {m["medida"] for m in json.loads(pedido[1])["fatos"]["recuperacao"]["medidas"]}
        assert medidas <= set(por_medida)
        for medida in medidas:
            assert por_medida[medida] in frase  # cada medida que vai ao pedido tem a sua palavra na frase
    # o que a frase promete e o que o pedido leva: o valor tipico (mediana, em texto), a comparacao com o normal, o `poucas_noites` so com a contagem
    for trecho in ("o valor típico das suas noites (a mediana, o valor do meio)", "a comparação com o seu normal, que vem das noites de antes do período",
                   "com poucas noites, o resumo diz só quantas noites têm dado", "a comparação só aparece quando o seu normal já tem noites suficientes",
                   "O resumo não leva a data de nenhuma noite nem a noite de cada dia", "sem datas e sem a observação que você escreveu"):
        assert trecho in termo, trecho
    # o professor ve o que o aluno pediu: o termo diz que o professor pode ver o texto do botao e que o rascunho e dele
    assert "O professor pode ver esse texto." in termo and "esse pedido é dele, não seu" in termo
    # o que o professor ve no escopo do termo cita a recuperacao
    assert "a sua recuperação (sono, variabilidade da frequência cardíaca e frequência cardíaca de repouso)" in termo


def test_termo_2_sem_reaceite_e_quem_nao_aceitou_o_termo_vigente_nao_aparece_para_o_professor(ctx):
    # NAO COBRE: um atleta de verdade que ja tinha aceito o `termo@2` antes da frase (so a versao no banco); o aviso na tela.
    seg = ctx["seg"]
    v = _req(ctx, "get", "/atletas/1/professores", "atleta1").json()
    vinculo = [x for x in (v["professores"] if isinstance(v, dict) else v) if x["professor_id"] == 1][0] if (isinstance(v, list) or "professores" in v) else None
    assert vinculo is not None and vinculo["termo_versao"] == TERMO and vinculo["termo_desatualizado"] is False  # nao precisa aceitar de novo
    assert _tela(ctx, "semana", seg).status_code == 200 and _rasc(ctx, "semana", seg).status_code == 200
    # uma versao diferente da vigente vale como sem consentimento: o professor nao ve a tela, nao pede rascunho, e nada vai ao provedor
    _sql(ctx, "update vinculo_professor_atleta set termo_versao = 'termo@1' where professor_id = 1 and atleta_id = 1")
    try:
        n, uso = len(ctx["provedor"].pedidos), _uso(ctx, "professor1")
        assert _tela(ctx, "semana", seg).status_code == 404 and _rasc(ctx, "semana", seg).status_code == 404
        assert len(ctx["provedor"].pedidos) == n and _uso(ctx, "professor1") == uso
        assert _ia(ctx, "semana", seg).status_code in (200, 429)  # o atleta continua dono do botao (o pedido e dele)
    finally:
        _sql(ctx, "update vinculo_professor_atleta set termo_versao = :v where professor_id = 1 and atleta_id = 1", v=TERMO)
    # consentimento retirado pelo atleta: o professor deixa de ver na hora (404) e o "da IA" que o atleta pediu continua so dele
    assert _req(ctx, "delete", "/atletas/1/professores/1/consentimento", "atleta1").status_code == 204
    n = len(ctx["provedor"].pedidos)
    for r in (_tela(ctx, "semana", seg), _rasc(ctx, "semana", seg)):
        assert r.status_code == 404 and "Sono" not in r.text
    assert len(ctx["provedor"].pedidos) == n
    assert _um(ctx, "semana", seg).status_code == 200
    r, _ = _conecta(ctx, 1, 1, "de volta")  # retirar apaga o vinculo; um convite novo (no termo@2, sem pedir termo novo) reconecta
    assert r.status_code == 201 and r.json()["termo_versao"] == TERMO
    assert _tela(ctx, "semana", seg).status_code == 200 and _rasc(ctx, "semana", seg).status_code == 200


# ---------------------------------------------------------------------------------------------------------------------------------
# Tetos 500 / 3.500 / 14.000
# ---------------------------------------------------------------------------------------------------------------------------------

def test_teto_de_500_nos_exemplos_e_de_14000_no_pedido_tira_os_exemplos_mais_antigos(ctx, monkeypatch):
    # NAO COBRE: o pedido real que passe de 14.000 sem simular o teto (o pacote real tem ~1,2 mil).
    from app.llm import limites_feedback as lim

    seg = ctx["seg"]
    periodos = [("semana", seg - timedelta(7 * k)) for k in range(0, 12) if _com_treino(ctx, "semana", seg - timedelta(7 * k))][:6]
    periodos += [("quinzena", seg - timedelta(7 * k)) for k in (1, 2, 3, 4) if _com_treino(ctx, "quinzena", seg - timedelta(7 * k))]
    assert len(periodos) >= 10, len(periodos)
    longo = " ".join(f"Frase numero {i} do texto de exemplo (sintetico), com algumas palavras para passar de quinhentos caracteres." for i in range(1, 9))
    assert 500 < len(longo) <= 1000
    for i, (escopo, inicio) in enumerate(periodos[:10]):
        r = _envia(ctx, f"{MARCA_PROF}-{i:02d} " + longo, escopo, inicio)
        assert r.status_code == 200, r.text
    n = len(ctx["provedor"].pedidos)
    assert _rasc(ctx, "semana", seg).status_code == 200
    corpo = json.loads(_ultimo(ctx)[1])
    ex = corpo["exemplos"]
    assert len(corpo["exemplos"]) == 10 and all(len(e["texto"]) <= lim.EXEMPLO_MAX_CARACTERES for e in ex), [len(e["texto"]) for e in ex]
    assert all(e["texto"].endswith(".") for e in ex)  # corta na ultima frase inteira, sem reticencias
    assert len(ex[0]["texto"]) < len(longo)  # o texto guardado nao muda (so o do pedido)
    assert max(len(t) for (t,) in _sql(ctx, "select texto from feedback_professor")) == len(MARCA_PROF) + 4 + len(longo)
    # o professor nunca manda o proprio nome nem o MARCA no pedido? os exemplos SAO texto dele: o que nao pode e a observacao, a data e a recuperacao crua
    assert OBS not in _ultimo(ctx)[1] and not DATAS.search(json.dumps(corpo["fatos"]))
    tamanho = len(_ultimo(ctx)[0]) + len(_ultimo(ctx)[1])
    assert tamanho <= lim.PEDIDO_MAX_CARACTERES
    # teto de 14.000: com o teto abaixo do tamanho, saem os exemplos mais antigos, um a um, e o pacote nunca e cortado
    monkeypatch.setattr(lim, "PEDIDO_MAX_CARACTERES", tamanho - 1)
    assert _rasc(ctx, "semana", seg).status_code == 200
    menos = json.loads(_ultimo(ctx)[1])
    assert len(menos["exemplos"]) == 9 and menos["exemplos"] == ex[1:] and menos["fatos"] == corpo["fatos"]
    # teto tao baixo que nem sem exemplos cabe: nao vai ao provedor, nao gasta, e o motivo e o do teto
    monkeypatch.setattr(lim, "PEDIDO_MAX_CARACTERES", 100)
    n, uso = len(ctx["provedor"].pedidos), _uso(ctx, "professor1")
    r = _rasc(ctx, "semana", seg)
    assert r.status_code == 200 and r.json()["texto"] is None and r.json()["motivo"] == "pedido_grande_demais" and r.json()["mensagem"], r.text
    assert len(ctx["provedor"].pedidos) == n and _uso(ctx, "professor1") == uso


def test_teto_de_3500_no_pacote_nunca_corta_e_o_pior_caso_real_cabe(ctx, monkeypatch):
    # NAO COBRE: um pacote real acima de 3.500 (o maior que rodei tem ~1,2 mil: o teto e simulado); a soma de varios tipos de treino omitidos.
    from app.explicacao import fatos_periodo as fp
    from app.llm import limites_feedback as lim

    seg, ant = ctx["seg"], ctx["ant"]
    assert lim.PACOTE_MAX_CARACTERES == 3500 and lim.PEDIDO_MAX_CARACTERES == 14000 and lim.EXEMPLO_MAX_CARACTERES == 500
    tamanhos = {(e, i): len(json.dumps(_pacote(ctx, e, i), ensure_ascii=False, separators=(",", ":"))) for e, i in
                (("semana", seg), ("quinzena", ant), ("quinzena", ctx["quinzena_antiga"]), ("semana", ctx["semana_antiga"]))}
    assert max(tamanhos.values()) < lim.PACOTE_MAX_CARACTERES and fp.cabe(_pacote(ctx, "quinzena", ant))
    # o maior bloco da recuperacao possivel (as tres medidas `abaixo`/`acima` com todos os textos longos) soma pouco: nao e ela que estoura o teto
    from app.metricas import recuperacao_periodo as rp

    longo = rp.MedidaPeriodo("sono", "acima", 14, 14, 8, 36000.0, 14, 25000.0, 1.0, 3.0, "10 h", "6 h 59 min", "3 h 1 min acima")
    bloco = {"medida": "sono", "estado": "acima", "n": 14, "total": 14, "valor_texto": longo.valor_texto, "normal_texto": longo.normal_texto, "diferenca_texto": longo.diferenca_texto}
    assert len(json.dumps({"estado": "ok", "medidas": [bloco] * 3}, ensure_ascii=False, separators=(",", ":"))) < 500
    # pacote acima do teto: o rascunho e o botao respondem sem ir ao provedor e sem gastar o contador; o botao grava `sem_feedback` com o motivo
    n = len(ctx["provedor"].pedidos)
    uso_p, uso_a = _uso(ctx, "professor1"), _uso(ctx, "atleta1")
    monkeypatch.setattr(fp, "PACOTE_MAX_CARACTERES", tamanhos[("semana", seg)] - 1)
    monkeypatch.setattr(lim, "PACOTE_MAX_CARACTERES", tamanhos[("semana", seg)] - 1)
    r = _rasc(ctx, "semana", seg)
    assert r.status_code == 200 and r.json()["texto"] is None and r.json()["motivo"] == "pedido_grande_demais", r.text
    alvo = ctx["semana_antiga"]
    _sql(ctx, "delete from feedback_ia_periodo where atleta_id = 1 and escopo = 'semana' and periodo_inicio = :p", p=alvo.isoformat())
    monkeypatch.setattr(fp, "PACOTE_MAX_CARACTERES", tamanhos[("semana", alvo)] - 1)
    r = _ia(ctx, "semana", alvo)
    assert r.json()["estado"] == "indisponivel" and r.json()["motivo"] == "pedido_grande_demais" and r.json()["mensagem"] == MSG_INDISPONIVEL, r.text
    assert len(ctx["provedor"].pedidos) == n and _uso(ctx, "professor1") == uso_p and _uso(ctx, "atleta1") == uso_a
    assert _linha_ia(ctx, "semana", alvo)[2:5] == ("sem_feedback", 0, "pedido_grande_demais")


# ---------------------------------------------------------------------------------------------------------------------------------
# Contador, 429, sem provedor e erros (400/404/409/422)
# ---------------------------------------------------------------------------------------------------------------------------------

def test_sem_provedor_o_rascunho_e_o_botao_nao_gastam_e_nao_chamam(ctx):
    # NAO COBRE: o `provedor_erro` e o tempo esgotado do botao de periodo (estao no e2e da Meta 19); o Groq fora do ar.
    seg = ctx["seg"]
    n, uso_p, uso_a = len(ctx["provedor"].pedidos), _uso(ctx, "professor1"), _uso(ctx, "atleta1")
    ctx["estado"]["configurado"] = False
    try:
        r = _rasc(ctx, "semana", seg)
        assert r.status_code == 200 and r.json()["texto"] is None and r.json()["motivo"] == "provedor_nao_configurado", r.text
        alvo = ctx["quinzena_antiga"]
        _sql(ctx, "delete from feedback_ia_periodo where atleta_id = 1 and escopo = 'quinzena' and periodo_inicio = :p", p=alvo.isoformat())
        r = _ia(ctx, "quinzena", alvo)
        assert r.json() == {"estado": "indisponivel", "texto": None, "origem_texto": None, "rodape_texto": None, "mensagem": MSG_SEM_PROVEDOR, "motivo": "provedor_nao_configurado"}
    finally:
        ctx["estado"]["configurado"] = True
    assert len(ctx["provedor"].pedidos) == n and _uso(ctx, "professor1") == uso_p and _uso(ctx, "atleta1") == uso_a


def test_o_limite_de_10_por_hora_vale_para_o_rascunho_e_para_o_botao_e_o_429_nao_chama_o_provedor(ctx):
    # NAO COBRE: o limite por hora ao virar a hora (o contador e zerado a mao); a hora do relogio do servidor.
    seg = ctx["seg"]
    prov = ctx["provedor"]
    _zera_uso(ctx)
    for _ in range(10):
        assert _rasc(ctx, "semana", seg).status_code == 200
    assert _uso(ctx, "professor1") == 10
    n = len(prov.pedidos)
    r = _rasc(ctx, "quinzena", ctx["ant"])
    assert r.status_code == 429 and r.headers["cache-control"] == "no-store", r.text
    j = r.json()
    assert set(j) == {"detail", "espere_s", "espere_texto"} and re.fullmatch(r"Tente de novo em \d+ minutos?\.", j["espere_texto"]) and int(r.headers["retry-after"]) == j["espere_s"] > 0
    assert len(prov.pedidos) == n and _uso(ctx, "professor1") == 10
    assert _rasc(ctx, "semana", seg, aluno=2, quem="professor2", prof=2).status_code == 200  # cada professor tem a sua conta
    # o botao: 10 por atleta; periodos novos de verdade (cada um um pedido que vai ao provedor)
    periodos = [("semana", seg - timedelta(7 * k)) for k in range(0, 12) if _com_treino(ctx, "semana", seg - timedelta(7 * k))]
    periodos += [("quinzena", seg - timedelta(7 * k)) for k in range(1, 11) if _com_treino(ctx, "quinzena", seg - timedelta(7 * k))]
    for e, i in periodos:
        _sql(ctx, "delete from feedback_ia_periodo where atleta_id = 1 and escopo = :e and periodo_inicio = :p", e=e, p=i.isoformat())
    assert len(periodos) >= 11
    for e, i in periodos[:10]:
        assert _ia(ctx, e, i).status_code == 200
    assert _uso(ctx, "atleta1") == 10
    n = len(prov.pedidos)
    e, i = periodos[10]
    r = _ia(ctx, e, i)
    assert r.status_code == 429 and r.json()["detail"] == "Você fez 10 pedidos à IA na última hora." and len(prov.pedidos) == n and _uso(ctx, "atleta1") == 10
    assert _linha_ia(ctx, e, i)[2:6] == ("sem_feedback", 0, "limite_de_chamadas", None)
    # o contador de um nao e o do outro: o do professor segue em 10 e o do atleta 2 em 1
    assert _uso(ctx, "professor1") == 10 and _uso(ctx, "professor2") == 1 and _uso(ctx, "atleta2") == 0
    # o guardado em dia continua saindo no limite (200) e nao gasta
    assert _ia(ctx, periodos[0][0], periodos[0][1]).status_code == 200 and _uso(ctx, "atleta1") == 10


@pytest.mark.skipif(not os.environ.get("E2E_META20_DATABASE_URL", "").startswith("postgresql"), reason="a reserva de `uso_ia` so trava de verdade (FOR UPDATE) no Postgres")
def test_postgres_rascunhos_ao_mesmo_tempo_reservam_exatamente_10(ctx):
    # NAO COBRE: o botao do atleta ao mesmo tempo (o da Meta 19 cobre); mais de 14 pedidos; so roda com `E2E_META20_DATABASE_URL` (no SQLite fica pulado).
    _zera_uso(ctx)
    seg = ctx["seg"]
    token = ctx["tokens"]["professor1"]

    def pedir(_):
        c = TestClient(ctx["app"], raise_server_exceptions=False)
        return c.post("/professores/1/alunos/1/feedbacks/rascunho", headers={"Authorization": f"Bearer {token}"}, json={"escopo": "semana", "periodo_inicio": str(seg)}).status_code

    with ThreadPoolExecutor(max_workers=14) as ex:
        codigos = list(ex.map(pedir, range(14)))
    assert sorted(codigos) == [200] * 10 + [429] * 4, codigos
    assert _uso(ctx, "professor1") == 10


def test_erros_400_404_409_422_nunca_500_nunca_repetem_o_enviado_e_nao_gastam(ctx):
    # NAO COBRE: o `409` de convite com 20 abertos; o `404` por professor excluido; o tempo esgotado do cliente.
    seg, hoje, velha = ctx["seg"], ctx["hoje"], ctx["velha"]
    em_curso = hoje - timedelta(days=hoje.weekday())
    _zera_uso(ctx)
    n, linhas = len(ctx["provedor"].pedidos), _sql(ctx, "select count(*) from feedback_ia_periodo")
    vazia = [p for p in (seg - timedelta(7 * k) for k in range(12)) if _um(ctx, "semana", p).status_code == 404]
    assert vazia
    casos = (  # (resposta, status, tipo)
        (_rasc(ctx, "semana", seg + timedelta(1)), 422, "periodo_invalido"),
        (_rasc(ctx, "semana", em_curso), 422, "periodo_invalido"),
        (_rasc(ctx, "quinzena", em_curso - timedelta(7)), 422, "periodo_invalido"),
        (_rasc(ctx, "semana", velha), 422, "periodo_invalido"),
        (_rasc(ctx, "semana", vazia[0]), 422, "periodo_sem_treino"),
        (_rasc(ctx, "semana", None), 422, "alvo_invalido"),
        (_rasc(ctx, "treino", seg), 422, "alvo_invalido"),
        (_rasc(ctx, "mes", seg), 422, "literal_error"),
        (_ia(ctx, "semana", seg + timedelta(1)), 422, "periodo_invalido"),
        (_ia(ctx, "semana", em_curso), 422, "periodo_invalido"),
        (_ia(ctx, "semana", velha), 422, "periodo_invalido"),
        (_ia(ctx, "semana", vazia[0]), 422, "periodo_sem_treino"),
        (_ia(ctx, "semana", None), 422, "alvo_invalido"),
        (_ia(ctx, "mes", seg), 422, "literal_error"),
        (_rasc(ctx, "semana", seg, aluno=2), 404, None),  # o atleta de outro professor
        (_rasc(ctx, "semana", seg, aluno=99), 404, None),  # atleta que nao existe
        (_rasc(ctx, "semana", seg, quem="professor2", prof=1), 404, None),  # a Marina na rota do Carlos
        (_ia(ctx, "semana", seg, n=2, quem="atleta1"), 404, None),
        (_ia(ctx, "semana", seg, n=1, quem="atleta2"), 404, None),
        (_um(ctx, "semana", seg + timedelta(1)), 404, "resumo_nao_encontrado"),
    )
    for r, status, tipo in casos:
        assert r.status_code == status, (status, r.status_code, r.text)
        if tipo:
            assert r.json()["detail"][0]["type"] == tipo, r.text
        assert not re.search(r"\d{4}-\d{2}-\d{2}", r.text) or r.status_code == 404, r.text  # nunca repete o enviado
    assert (len(ctx["provedor"].pedidos), _uso(ctx, "professor1"), _uso(ctx, "atleta1"), _sql(ctx, "select count(*) from feedback_ia_periodo")) == (n, 0, 0, linhas)
    # corpo ilegivel (bytes cp1252, JSON malformado, vazio): 400 ou 422, nunca 500, sem eco, nada gasto
    for conteudo in ("Vi o semana MARCA-ILEGIVEL-20 é".encode("cp1252"), b'{"escopo": "semana", "periodo_inicio": "MARCA-ILEGIVEL-20"', b""):
        antes = len(ctx["log"].linhas)
        for quem, rota in (("professor1", "/professores/1/alunos/1/feedbacks/rascunho"), ("atleta1", "/atletas/1/feedback-ia")):
            h = {**_h(ctx, quem), "Content-Type": "application/json"}
            r = ctx["client"].post(rota, content=conteudo, headers=h)
            assert r.status_code in (400, 422), (rota, r.status_code, r.text)
            assert "MARCA-ILEGIVEL-20" not in r.text and "erro inesperado" not in r.text.lower() and r.headers["cache-control"] == "no-store"
        novas = " ".join(ctx["log"].linhas[antes:])
        assert "MARCA-ILEGIVEL-20" not in novas and "erro inesperado" not in novas
    assert (len(ctx["provedor"].pedidos), _uso(ctx, "professor1"), _uso(ctx, "atleta1")) == (n, 0, 0)


# ---------------------------------------------------------------------------------------------------------------------------------
# Exclusao da conta e logs
# ---------------------------------------------------------------------------------------------------------------------------------

def test_excluir_a_conta_do_atleta_apaga_noites_textos_e_contador_dele_e_so_dele(ctx):
    # NAO COBRE: a exclusao do professor; o apagamento no provedor (nada fica la: nao guardamos); o backup.
    ctx["client"].cookies.clear()
    assert _sql(ctx, "select count(*) from recuperacao_dia where atleta_id = 2")[0][0] == 20  # 19 do guia e a noite de teste de `a_noite_que_chega_depois`
    assert _sql(ctx, "select count(*) from feedback_ia_periodo where atleta_id = 2")[0][0] >= 1 and _uso(ctx, "atleta2") >= 0
    antes1 = _sql(ctx, "select count(*) from recuperacao_dia where atleta_id = 1")[0][0]
    antes3 = _sql(ctx, "select count(*) from recuperacao_dia where atleta_id = 3")[0][0]
    ia1 = _sql(ctx, "select count(*) from feedback_ia_periodo where atleta_id = 1")[0][0]
    assert antes1 > 20 and antes3 == (28 + 14 + 1 + 1) + (28 + 5)  # 28 do normal, 14 do periodo, a de 11/01 e a de 29/11; e as 33 do teste do #917
    insp = inspect(ctx["eng"])
    registro = ctx["base"] / "exclusoes.jsonl"
    r = _roda(["-m", "worker.excluir_conta", "excluir", "--atleta", "2", "--confirmar", "2", "--registro", str(registro)], ctx["env"])
    assert "recuperacao_dia: apagadas=" in r.stdout and "feedback_ia_periodo: apagadas=" in r.stdout, r.stdout
    for t in [t for t in insp.get_table_names() if t != "atleta" and "atleta_id" in {c["name"] for c in insp.get_columns(t)}]:
        assert _sql(ctx, f"select count(*) from {t} where atleta_id = 2") == [(0,)], t  # nenhuma tabela guarda linha do atleta excluido
    assert _sql(ctx, "select count(*) from uso_ia where conta_id = :c", c=CONTA["atleta2"]) == [(0,)]
    assert _sql(ctx, "select count(*) from recuperacao_dia where atleta_id = 1") == [(antes1,)]  # o atleta 1 e o 3 ficaram como estavam
    assert _sql(ctx, "select count(*) from recuperacao_dia where atleta_id = 3") == [(antes3,)]
    assert _sql(ctx, "select count(*) from feedback_ia_periodo where atleta_id = 1") == [(ia1,)]
    # a Marina nao ve mais o aluno e o pedido dela nao leva nada dele
    n = len(ctx["provedor"].pedidos)
    assert _rasc(ctx, "semana", ctx["seg"], aluno=2, quem="professor2", prof=2).status_code == 404 and len(ctx["provedor"].pedidos) == n
    assert ctx["client"].post("/sessao", json={"email": "atleta2@exemplo.com", "senha": SENHA}).status_code in (401, 403, 404)
    assert _ia(ctx, "semana", ctx["seg"], 2, quem="atleta2").status_code in (401, 403, 404)


def test_nada_de_dado_de_saude_nem_texto_nos_logs_e_nenhum_pedido_levou_o_que_nao_podia(ctx):
    # NAO COBRE: o log do servidor de verdade (uvicorn) e o do proxy; so o log do processo do teste.
    texto_ia = ctx["provedor"].TEXTO_BOM.splitlines()[0]
    sensivel = re.compile(r"OBSERVACAO-SINTETICA|MARCA-|MARCA-ILEGIVEL|" + re.escape(texto_ia) + r"|\d+ h \d+ min|\d+ bpm|\d+ ms|41[.,]37|por causa do calor")
    vazou = [linha for linha in ctx["log"].linhas if sensivel.search(linha)]
    assert vazou == []
    # todo pedido que foi ao provedor falso e de um dos dois prompts de periodo (ou do rascunho): nenhum tem a observacao, o MARCA, uma data
    for sistema, usuario in ctx["provedor"].pedidos:
        assert OBS not in usuario and "ILEGIVEL" not in usuario and not DATAS.search(usuario), usuario[:200]
