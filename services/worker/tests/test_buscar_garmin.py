"""worker.buscar_garmin (issue #335): cliente Garmin FALSO, FIT sintetico, nenhuma conexao de rede.

Nenhum teste entra em conta nenhuma. A guarda de socket derruba qualquer tentativa de abrir rede. Dados inventados.
"""

import io
import json
import os
import stat
import socket
import subprocess
import sys
import types
import zipfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest
from app.db import models  # noqa: F401
from app.db.base import Base
from app.db.models import Atividade, Atleta
from app.ingestao.importacao import importar_fit
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from worker import garmin_cliente
from worker.buscar_garmin import main
from worker.garmin_cliente import (
    AtividadeGarmin,
    ClienteGarminConnect,
    ErroConfiguracao,
    ErroGarmin,
    ErroLimite,
    ErroLogin,
    ErroMfa,
    ErroRede,
    extrair_fit,
)

RAIZ = Path(__file__).resolve().parents[3]
FITS = RAIZ / "tests" / "fixtures" / "garmin" / "fit"
SENHA = "senha-sintetica-123"
EMAIL = "atleta@exemplo.invalid"
HOJE = date(2025, 4, 2)
RODAGEM = datetime(2025, 4, 2, 8, 0, tzinfo=timezone.utc)  # inicio de upload_rodagem_6km.fit
INTERVALADO = datetime(2025, 4, 1, 9, 0, tzinfo=timezone.utc)  # inicio de upload_intervalado_5x1km.fit


@pytest.fixture(autouse=True)
def sem_rede(monkeypatch):
    locais = ("localhost", "127.0.0.1", "::1")
    connect, create, getaddr = socket.socket.connect, socket.create_connection, socket.getaddrinfo

    def bloqueia():
        raise AssertionError("teste tentou abrir conexao de rede")

    def _host(e):
        return e[0] if isinstance(e, tuple) else e

    def connect_(self, e, *a, **k):
        if _host(e) not in locais and self.family != socket.AF_UNIX:
            bloqueia()
        return connect(self, e, *a, **k)

    def create_(e, *a, **k):
        if _host(e) not in locais:
            bloqueia()
        return create(e, *a, **k)

    def getaddr_(h, *a, **k):
        if h not in locais and h is not None:
            bloqueia()
        return getaddr(h, *a, **k)

    monkeypatch.setattr(socket.socket, "connect", connect_)
    monkeypatch.setattr(socket, "create_connection", create_)
    monkeypatch.setattr(socket, "getaddrinfo", getaddr_)


@pytest.fixture
def engine():
    eng = create_engine(os.environ.get("TEST_DATABASE_URL", "sqlite://"))
    Base.metadata.drop_all(eng)
    Base.metadata.create_all(eng)
    yield eng
    Base.metadata.drop_all(eng)
    eng.dispose()


@pytest.fixture
def factory(engine):
    return lambda: Session(engine)


@pytest.fixture
def atleta(engine):
    with Session(engine) as s:
        s.add(Atleta(nome="Atleta Ficticio"))
        s.commit()


@pytest.fixture
def pasta(tmp_path):
    return tmp_path / "fit"


def _zip(nome_fit: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("1_ACTIVITY.fit", (FITS / nome_fit).read_bytes())
    return buf.getvalue()


class Falso:
    """Cliente Garmin falso: lista fixa, FIT sintetico por id, e guarda as chamadas."""

    def __init__(self, atividades=None, erro_listar=None):
        self.atividades = atividades if atividades is not None else {
            1001: (RODAGEM, "upload_rodagem_6km.fit"),
            1002: (INTERVALADO, "upload_intervalado_5x1km.fit"),
        }
        self.erro_listar = erro_listar
        self.listagens, self.baixados = [], []

    def listar(self, desde, ate):
        self.listagens.append((desde, ate))
        if self.erro_listar:
            raise self.erro_listar
        return [AtividadeGarmin(i, v[0], v[2] if len(v) > 2 else None) for i, v in self.atividades.items()]

    def baixar_fit(self, atividade_id):
        self.baixados.append(atividade_id)
        return extrair_fit(_zip(self.atividades[atividade_id][1]))


def rodar(factory, cliente, pasta, *args):
    env = {"GARMINTOKENS": str(pasta.parent / "garmin" / "token")}  # nunca a pasta real do repositorio
    return main(["--atleta", "Atleta Ficticio", "--sem-clima", *args], cliente=cliente, session_factory=factory,
                hoje=HOJE, fit_dir=pasta, env=env)


def _ids(pasta):
    return pasta.parent / "garmin" / "ids-atleta-1.json"


def _n(engine):
    with Session(engine) as s:
        return s.scalar(select(func.count()).select_from(Atividade))


# ---------- importacao e idempotencia ----------

def test_importa_as_atividades_do_intervalo(engine, factory, atleta, pasta, capsys):
    cli = Falso()
    assert rodar(factory, cli, pasta, "--desde", "2025-04-01", "--ate", "2025-04-02") == 0
    assert cli.listagens == [(date(2025, 4, 1), date(2025, 4, 2))]
    assert _n(engine) == 2
    assert "listadas=2 ja_no_banco=0 inseridas=2" in capsys.readouterr().out
    with Session(engine) as s:  # mesmo caminho do upload: fonte, FIT guardado e classificacao
        for a in s.scalars(select(Atividade)):
            assert a.fonte == "fit_upload" and a.arquivo_bruto and (pasta / a.arquivo_bruto).is_file()
        assert s.scalars(select(Atividade).where(Atividade.fonte_id.is_not(None))).first().tipo_treino is not None


def test_padrao_e_hoje(engine, factory, atleta, pasta):
    cli = Falso({})
    assert rodar(factory, cli, pasta) == 0
    assert cli.listagens == [(HOJE, HOJE)]


def test_segunda_rodada_nao_duplica_e_nem_baixa(engine, factory, atleta, pasta, capsys):
    rodar(factory, Falso(), pasta)
    capsys.readouterr()
    segundo = Falso()
    assert rodar(factory, segundo, pasta) == 0
    assert _n(engine) == 2
    assert segundo.baixados == []  # ja no banco: nenhum download
    assert "ja_no_banco=2 inseridas=0" in capsys.readouterr().out


def test_atividade_ja_enviada_por_upload_nao_e_baixada(engine, factory, atleta, pasta):
    with Session(engine) as s:
        importar_fit(s, s.scalar(select(Atleta.id)), (FITS / "upload_rodagem_6km.fit").read_bytes(), pasta)
    cli = Falso()
    assert rodar(factory, cli, pasta) == 0
    assert cli.baixados == [1002]
    assert _n(engine) == 2


def test_baixada_que_ja_existe_nao_duplica(engine, factory, atleta, pasta):
    """Sem `startTimeGMT` o pre-filtro nao age; o `importar_fit` reconhece a atividade e nao duplica."""
    rodar(factory, Falso(), pasta)
    _ids(pasta).unlink()  # sem o arquivo de ids
    sem_hora = Falso({1001: (None, "upload_rodagem_6km.fit")})
    assert rodar(factory, sem_hora, pasta) == 0
    assert sem_hora.baixados == [1001] and _n(engine) == 2


def test_fit_que_nao_e_atividade_conta_falha_e_segue(engine, factory, atleta, pasta, capsys):
    cli = Falso({1: (RODAGEM, "upload_nao_atividade.fit"), 2: (INTERVALADO, "upload_intervalado_5x1km.fit")})
    assert rodar(factory, cli, pasta) == 6
    saida = capsys.readouterr()
    assert "inseridas=1" in saida.out and "falhas=1" in saida.out and _n(engine) == 1


def test_atleta_inexistente(engine, factory, pasta, capsys):
    assert rodar(factory, Falso(), pasta) == 1
    assert "atleta nao encontrado" in capsys.readouterr().err


def test_datas_invertidas(engine, factory, atleta, pasta):
    assert rodar(factory, Falso(), pasta, "--desde", "2025-04-03", "--ate", "2025-04-01") == 1


# ---------- inicio da lista distante do inicio do FIT (#342): ids do Garmin num arquivo local ----------

DISTANTE = timedelta(minutes=40)


def _distante():
    """Lista com o inicio 40 min distante do FIT: a regra dos 60 s nao reconhece."""
    return Falso({1001: (RODAGEM + DISTANTE, "upload_rodagem_6km.fit", 2105.0)})


def test_inicio_distante_baixa_na_1a_rodada_e_nao_na_2a(engine, factory, atleta, pasta, capsys):
    primeira = _distante()
    assert rodar(factory, primeira, pasta) == 0 and primeira.baixados == [1001] and _n(engine) == 1
    capsys.readouterr()
    segunda = _distante()
    assert rodar(factory, segunda, pasta) == 0
    assert segunda.baixados == [] and _n(engine) == 1
    assert "ja_no_banco=1 inseridas=0" in capsys.readouterr().out


def test_arquivo_de_ids_tem_so_o_par_e_permissao_0600(engine, factory, atleta, pasta):
    rodar(factory, _distante(), pasta)
    arq = _ids(pasta)
    assert json.loads(arq.read_text()) == {"versao": 1, "ids": {"1001": 1}}
    assert stat.S_IMODE(arq.stat().st_mode) == 0o600 and stat.S_IMODE(arq.parent.stat().st_mode) == 0o700
    assert not list(arq.parent.glob("*.tmp"))


def test_ja_existente_baixada_tambem_registra_o_par(engine, factory, atleta, pasta):
    """Atividade que ja estava no banco (por upload) e foi baixada (ignorada) entra no arquivo: a proxima nao baixa."""
    with Session(engine) as s:
        importar_fit(s, s.scalar(select(Atleta.id)), (FITS / "upload_rodagem_6km.fit").read_bytes(), pasta)
    assert rodar(factory, _distante(), pasta) == 0
    assert json.loads(_ids(pasta).read_text())["ids"] == {"1001": 1}
    outra = _distante()
    rodar(factory, outra, pasta)
    assert outra.baixados == [] and _n(engine) == 1


def test_arquivo_de_ids_apagado_baixa_e_nao_duplica(engine, factory, atleta, pasta, capsys):
    rodar(factory, _distante(), pasta)
    _ids(pasta).unlink()
    capsys.readouterr()
    de_novo = _distante()
    assert rodar(factory, de_novo, pasta) == 0
    assert de_novo.baixados == [1001] and _n(engine) == 1
    assert "aviso: arquivo de ids" not in capsys.readouterr().out  # ausente e caso normal
    assert _ids(pasta).is_file()  # refeito


def test_atividade_apagada_do_banco_baixa_de_novo(engine, factory, atleta, pasta):
    rodar(factory, _distante(), pasta)
    with Session(engine) as s:
        s.delete(s.scalars(select(Atividade)).one())
        s.commit()
    de_novo = _distante()
    assert rodar(factory, de_novo, pasta) == 0
    assert de_novo.baixados == [1001] and _n(engine) == 1


@pytest.mark.parametrize("conteudo", ["isto nao e json", '{"versao": 9, "ids": {}}', '{"versao": 1, "ids": [1]}',
                                      '{"versao": 1, "ids": {"x": "y"}}', "[]"])
def test_arquivo_corrompido_avisa_baixa_e_nao_duplica(engine, factory, atleta, pasta, capsys, conteudo):
    rodar(factory, _distante(), pasta)
    _ids(pasta).write_text(conteudo)
    capsys.readouterr()
    de_novo = _distante()
    assert rodar(factory, de_novo, pasta) == 0  # nunca erro
    saida = capsys.readouterr().out
    assert "aviso: arquivo de ids do Garmin corrompido" in saida and conteudo not in saida
    assert de_novo.baixados == [1001] and _n(engine) == 1
    assert json.loads(_ids(pasta).read_text())["ids"] == {"1001": 1}  # refeito


def test_id_de_atividade_de_outro_atleta_nao_vale(engine, factory, atleta, pasta):
    with Session(engine) as s:
        s.add(Atleta(nome="Outra Atleta"))
        s.commit()
    rodar(factory, _distante(), pasta)
    with Session(engine) as s:  # o par aponta para uma atividade que passou a ser de outro atleta
        s.scalars(select(Atividade)).one().atleta_id = 2
        s.commit()
    de_novo = _distante()
    rodar(factory, de_novo, pasta)
    assert de_novo.baixados == [1001]


def test_conteudo_do_arquivo_de_ids_nao_vai_para_a_saida(engine, factory, atleta, pasta, capsys, caplog):
    with caplog.at_level("DEBUG"):
        rodar(factory, _distante(), pasta)
        rodar(factory, _distante(), pasta)
    saida = capsys.readouterr()
    visto = saida.out + saida.err + caplog.text
    assert "1001" not in visto and "ids-atleta" not in visto


def test_sem_arquivo_e_sem_inicio_proximo_baixa_nao_duplica_e_diagnostico_so_em_numeros(
        engine, factory, atleta, pasta, capsys):
    rodar(factory, Falso({1001: (RODAGEM, "upload_rodagem_6km.fit")}), pasta)
    _ids(pasta).unlink()
    sem = Falso({1001: (RODAGEM + timedelta(seconds=300), "upload_rodagem_6km.fit")})
    assert rodar(factory, sem, pasta) == 0
    assert sem.baixados == [1001] and _n(engine) == 1
    assert "inicio da lista +300 s do FIT" in capsys.readouterr().out


def test_fit_guardado_ausente_conta_atualizada_mas_so_regrava_o_arquivo(engine, factory, atleta, pasta, capsys):
    """Por que `atualizadas=1` aparece: o FIT guardado nao esta em `FIT_DIR` (por exemplo, outro repositorio ou worktree).
    So o arquivo e regravado; a atividade no banco nao muda."""
    rodar(factory, Falso({1001: (RODAGEM, "upload_rodagem_6km.fit")}), pasta)
    with Session(engine) as s:
        antes = [(a.id, a.arquivo_bruto, a.inicio, a.duracao_s, a.tipo_treino, len(a.segmentos)) for a in s.scalars(select(Atividade))]
    for f in pasta.rglob("*.fit"):
        f.unlink()
    _ids(pasta).unlink()
    capsys.readouterr()
    assert rodar(factory, Falso({1001: (RODAGEM + DISTANTE, "upload_rodagem_6km.fit")}), pasta) == 0
    assert "atualizadas=1" in capsys.readouterr().out
    with Session(engine) as s:
        depois = [(a.id, a.arquivo_bruto, a.inicio, a.duracao_s, a.tipo_treino, len(a.segmentos)) for a in s.scalars(select(Atividade))]
    assert depois == antes and list(pasta.rglob("*.fit"))


# ---------- erros do Garmin viram mensagem e codigo ----------

@pytest.mark.parametrize("erro,codigo,trecho", [
    (ErroLogin("o Garmin recusou o login; confira"), 2, "recusou o login"),
    (ErroMfa("o Garmin pediu o codigo de verificacao (MFA)"), 3, "MFA"),
    (ErroLimite("o Garmin limitou as requisicoes (429)"), 4, "429"),
    (ErroRede("nao foi possivel falar com o Garmin"), 5, "nao foi possivel falar"),
    (ErroConfiguracao("sem token salvo"), 1, "sem token"),
])
def test_erro_ao_listar(engine, factory, atleta, pasta, capsys, erro, codigo, trecho):
    assert rodar(factory, Falso(erro_listar=erro), pasta) == codigo
    err = capsys.readouterr().err
    assert err.startswith("erro: ") and trecho in err and "Traceback" not in err


def test_queda_de_rede_no_download_mantem_o_que_ja_entrou(engine, factory, atleta, pasta):
    class Cai(Falso):
        def baixar_fit(self, i):
            if self.baixados:
                raise ErroRede("nao foi possivel falar com o Garmin")
            return super().baixar_fit(i)

    assert rodar(factory, Cai(), pasta) == 5
    assert _n(engine) == 1
    assert rodar(factory, Falso(), pasta) == 0 and _n(engine) == 2  # a proxima rodada completa


# ---------- cliente real, com a biblioteca trocada por um falso ----------

class _Erros:
    class GarminConnectConnectionError(Exception): ...
    class GarminConnectTooManyRequestsError(Exception): ...
    class GarminConnectAuthenticationError(Exception): ...


def _biblioteca(login, dumps=None):
    chamadas = {"login": 0, "init": []}

    class Garmin:
        class ActivityDownloadFormat:
            ORIGINAL = "original"

        def __init__(self, **kw):
            chamadas["init"].append(kw)
            self.client = types.SimpleNamespace(dump=lambda p: (dumps if dumps is not None else []).append(p))

        def login(self, tokenstore=None):
            chamadas["login"] += 1
            return login(tokenstore)

        def resume_login(self, estado, codigo):
            chamadas.setdefault("resume", []).append((estado, codigo))
            if codigo != "123456":
                raise _Erros.GarminConnectAuthenticationError(f"codigo {codigo} recusado, {SENHA}")
            return None, None

        def get_activities_by_date(self, a, b, sortorder=None):
            return [{"activityId": 7, "startTimeGMT": "2025-04-02 08:00:00", "duration": 1800.5}, {"sem": "id"}]

        def download_activity(self, i, dl_fmt=None):
            assert dl_fmt == "original"
            return _zip("upload_rodagem_6km.fit")

    return types.SimpleNamespace(Garmin=Garmin, **vars(_Erros)), chamadas


@pytest.fixture
def env(tmp_path):
    return {"GARMIN_EMAIL": EMAIL, "GARMIN_PASSWORD": SENHA, "GARMINTOKENS": str(tmp_path / "token")}


def _instala(monkeypatch, mod):
    monkeypatch.setitem(sys.modules, "garminconnect", mod)


def test_login_com_credenciais_uma_tentativa_e_grava_o_token(monkeypatch, env, tmp_path):
    dumps: list[str] = []
    mod, ch = _biblioteca(lambda t: (None, None), dumps)
    _instala(monkeypatch, mod)
    cli = ClienteGarminConnect.entrar(env)
    assert ch["login"] == 1 and dumps == [str(tmp_path / "token")]
    assert ch["init"][0]["return_on_mfa"] is True and ch["init"][0]["retry_attempts"] == 1
    assert cli.listar(HOJE, HOJE) == [AtividadeGarmin(7, RODAGEM, 1800.5)]  # item sem activityId e ignorado
    assert cli.baixar_fit(7) == (FITS / "upload_rodagem_6km.fit").read_bytes()


def test_sem_token_e_sem_credenciais(monkeypatch, tmp_path):
    mod, ch = _biblioteca(lambda t: (None, None))
    _instala(monkeypatch, mod)
    with pytest.raises(ErroConfiguracao):
        ClienteGarminConnect.entrar({"GARMINTOKENS": str(tmp_path / "token")})
    assert ch["login"] == 0  # nem tentou


def test_com_token_salvo_nao_precisa_de_credenciais(monkeypatch, tmp_path):
    (tmp_path / "token").mkdir()
    (tmp_path / "token" / "garmin_tokens.json").write_text("{}")
    mod, ch = _biblioteca(lambda t: (None, None))
    _instala(monkeypatch, mod)
    ClienteGarminConnect.entrar({"GARMINTOKENS": str(tmp_path / "token")})
    assert ch["login"] == 1 and ch["init"][0]["email"] is None


def test_mfa_com_terminal_e_codigo_certo_grava_o_token(monkeypatch, env, tmp_path):
    dumps: list[str] = []
    mod, ch = _biblioteca(lambda t: ("needs_mfa", {"estado": "x"}), dumps)
    _instala(monkeypatch, mod)
    perguntas = []
    ClienteGarminConnect.entrar(env, ler_codigo=lambda: perguntas.append(1) or "123456")
    assert perguntas == [1] and ch["login"] == 1
    assert ch["resume"] == [({"estado": "x"}, "123456")]
    assert dumps == [str(tmp_path / "token")]


def test_mfa_codigo_errado_sai_com_3_e_nao_vaza(monkeypatch, env, capsys, caplog):
    dumps: list[str] = []
    mod, ch = _biblioteca(lambda t: ("needs_mfa", {}), dumps)
    _instala(monkeypatch, mod)
    with caplog.at_level("DEBUG"), pytest.raises(ErroMfa) as e:
        ClienteGarminConnect.entrar(env, ler_codigo=lambda: "999999")
    assert "999999" not in str(e.value) and SENHA not in str(e.value) and "999999" not in caplog.text
    assert dumps == [] and len(ch["resume"]) == 1  # uma pergunta, uma tentativa, nada gravado


def test_mfa_sem_terminal_nao_pergunta(monkeypatch, env):
    mod, ch = _biblioteca(lambda t: ("needs_mfa", {}))
    _instala(monkeypatch, mod)
    monkeypatch.setattr(sys.stdin, "isatty", lambda: False, raising=False)
    monkeypatch.setattr(garmin_cliente.getpass, "getpass", lambda *a: pytest.fail("perguntou sem terminal"))
    with pytest.raises(ErroMfa, match="terminal"):
        ClienteGarminConnect.entrar(env)
    assert "resume" not in ch


def test_mfa_codigo_vazio(monkeypatch, env):
    mod, ch = _biblioteca(lambda t: ("needs_mfa", {}))
    _instala(monkeypatch, mod)
    with pytest.raises(ErroMfa):
        ClienteGarminConnect.entrar(env, ler_codigo=lambda: None)
    assert "resume" not in ch


def test_mfa_pelo_main_sai_com_3(monkeypatch, env, capsys):
    mod, _ = _biblioteca(lambda t: ("needs_mfa", {}))
    _instala(monkeypatch, mod)
    monkeypatch.setattr(sys.stdin, "isatty", lambda: False, raising=False)
    assert main(["--atleta", "Atleta Ficticio"], session_factory=_sessao_com_atleta, env=env) == 3
    assert "MFA" in capsys.readouterr().err


def _sessao_com_atleta():
    eng = create_engine("sqlite://")
    Base.metadata.create_all(eng)
    s = Session(eng)
    s.add(Atleta(nome="Atleta Ficticio"))
    s.commit()
    return s


@pytest.mark.parametrize("excecao,esperado", [
    (_Erros.GarminConnectAuthenticationError, ErroLogin),
    (_Erros.GarminConnectTooManyRequestsError, ErroLimite),
    (_Erros.GarminConnectConnectionError, ErroRede),
    (ConnectionResetError, ErroRede),
    (RuntimeError, ErroGarmin),
])
def test_erros_do_login_e_nada_vaza(monkeypatch, env, capsys, caplog, excecao, esperado):
    def quebra(t):
        raise excecao(f"falha com {EMAIL} e {SENHA} e token-secreto-abc")

    mod, ch = _biblioteca(quebra)
    _instala(monkeypatch, mod)
    with caplog.at_level("DEBUG"):
        rc = main(["--atleta", "Atleta Ficticio"], session_factory=_sessao_com_atleta, env=env)
    saida = capsys.readouterr()
    visto = saida.err + saida.out + caplog.text
    assert rc == esperado.codigo and ch["login"] == 1
    for segredo in (EMAIL, SENHA, "token-secreto-abc"):
        assert segredo not in visto
    assert saida.err.startswith("erro: ")


def test_token_recusado_pede_para_apagar_a_pasta(monkeypatch, tmp_path):
    (tmp_path / "token").mkdir()
    (tmp_path / "token" / "garmin_tokens.json").write_text("{}")

    def recusa(t):
        raise _Erros.GarminConnectAuthenticationError("401")

    mod, ch = _biblioteca(recusa)
    _instala(monkeypatch, mod)
    with pytest.raises(ErroLogin, match="apague a pasta do token"):
        ClienteGarminConnect.entrar({"GARMINTOKENS": str(tmp_path / "token")})
    assert ch["login"] == 1  # sem segunda tentativa


def test_erro_no_download_vira_mensagem(monkeypatch, env):
    mod, _ = _biblioteca(lambda t: (None, None))
    _instala(monkeypatch, mod)
    cli = ClienteGarminConnect.entrar(env)

    def cai(*a, **k):
        raise _Erros.GarminConnectTooManyRequestsError(f"429 {SENHA}")

    cli._api.download_activity = cai
    with pytest.raises(ErroLimite) as e:
        cli.baixar_fit(7)
    assert SENHA not in str(e.value)


# ---------- zip, ambiente e arquivos do repositorio ----------

def test_extrair_fit():
    fit = (FITS / "upload_rodagem_6km.fit").read_bytes()
    assert extrair_fit(_zip("upload_rodagem_6km.fit")) == fit
    assert extrair_fit(fit) == fit  # FIT cru passa como esta
    vazio = io.BytesIO()
    with zipfile.ZipFile(vazio, "w") as z:
        z.writestr("leia-me.txt", "x")
    with pytest.raises(ErroGarmin):
        extrair_fit(vazio.getvalue())
    with pytest.raises(ErroGarmin):
        extrair_fit(b"PK\x03\x04quebrado")


def test_zip_grande_demais(monkeypatch):
    monkeypatch.setattr(garmin_cliente, "TAMANHO_MAX_FIT", 100)
    with pytest.raises(ErroGarmin, match="10 MB"):
        extrair_fit(_zip("upload_rodagem_6km.fit"))


def test_pasta_do_token_padrao_fica_no_repositorio_e_fora_do_controle_de_versao():
    assert garmin_cliente.pasta_token(None) == RAIZ / "dados-garmin" / "token"
    r = subprocess.run(["git", "check-ignore", "-q", "dados-garmin/token/garmin_tokens.json"], cwd=RAIZ)
    assert r.returncode == 0


def test_env_example_so_tem_os_nomes():
    linhas = dict(
        l.split("=", 1) for l in (RAIZ / ".env.example").read_text().splitlines() if "=" in l and not l.startswith("#")
    )
    for nome in ("GARMIN_EMAIL", "GARMIN_PASSWORD", "GARMINTOKENS"):
        assert linhas[nome] == ""


def test_variavel_do_ambiente_vence_o_env_local(monkeypatch):
    monkeypatch.setenv("GARMIN_EMAIL", "do-ambiente")
    assert garmin_cliente.ler_ambiente()["GARMIN_EMAIL"] == "do-ambiente"


# ---------- sugestao do esforco e da sensacao do FIT (adendo 2 da ADR 0012): FIT sintetico, so contagens na saida ----------

def _fit_esforco(inicio, rpe=None, feel=None, sport=None, duracao_s=1800.0, serie=1):
    from fit_tool.fit_file_builder import FitFileBuilder
    from fit_tool.profile.messages.file_id_message import FileIdMessage
    from fit_tool.profile.messages.session_message import SessionMessage
    from fit_tool.profile.profile_type import FileType, Manufacturer, Sport

    ms = int(inicio.timestamp() * 1000)
    b = FitFileBuilder(auto_define=True, min_string_size=50)
    fid = FileIdMessage()
    fid.type, fid.manufacturer, fid.product = FileType.ACTIVITY, Manufacturer.GARMIN.value, 1
    fid.serial_number, fid.time_created = 4000 + serie, ms
    b.add(fid)
    s = SessionMessage()
    s.message_index, s.start_time, s.timestamp = 0, ms, ms + int(duracao_s * 1000)
    s.total_elapsed_time = s.total_timer_time = duracao_s
    s.total_distance, s.avg_heart_rate = 5000.0, 140
    s.sport = sport or Sport.RUNNING
    if rpe is not None:
        s.workout_rpe = rpe
    if feel is not None:
        s.workout_feel = feel
    b.add(s)
    return b.build().to_bytes()


class FalsoMem(Falso):
    """Como `Falso`, mas o FIT de cada id vem de bytes em memoria."""

    def __init__(self, fits):
        super().__init__({i: (v[0], None) for i, v in fits.items()})
        self.fits = {i: v[1] for i, v in fits.items()}

    def baixar_fit(self, atividade_id):
        self.baixados.append(atividade_id)
        return self.fits[atividade_id]


def _estado_sugestoes(engine):
    from app.db.models import CheckinSugestaoGarmin, CheckinTreino

    with Session(engine) as s:
        return ([(x.atividade_id, x.pse, x.sensacao, x.origem, x.versao, x.lida_em) for x in s.scalars(select(CheckinSugestaoGarmin))],
                s.scalar(select(func.count()).select_from(CheckinTreino)))


def _tres():
    h = RODAGEM
    return {
        2001: (h, _fit_esforco(h, rpe=70, feel=75, serie=1)),
        2002: (h + timedelta(hours=3), _fit_esforco(h + timedelta(hours=3), serie=2)),
        2003: (h + timedelta(hours=6), _fit_esforco(h + timedelta(hours=6), rpe=55, feel=30, serie=3)),
    }


def test_saida_traz_so_as_contagens_das_sugestoes(engine, factory, atleta, pasta, capsys):
    assert rodar(factory, FalsoMem(_tres()), pasta) == 0
    saida = capsys.readouterr().out
    assert "sugestoes: gravadas=1 sem_valor=1 fora_da_escala=1" in saida.splitlines()
    sug, checkins = _estado_sugestoes(engine)
    assert [(p, s, o, v) for _, p, s, o, v, _ in sug] == [(7, 4, "fit", "esforco_garmin@1")] and checkins == 0
    assert "pse" not in saida.lower() and "sensacao" not in saida.replace("sugestoes", "").lower()


def test_busca_duas_vezes_da_o_mesmo_banco(engine, factory, atleta, pasta, capsys):
    rodar(factory, FalsoMem(_tres()), pasta)
    antes = _estado_sugestoes(engine)
    capsys.readouterr()
    segundo = FalsoMem(_tres())
    assert rodar(factory, segundo, pasta) == 0
    assert segundo.baixados == [] and _n(engine) == 3
    assert _estado_sugestoes(engine) == antes
    assert "sugestoes: gravadas=0 sem_valor=0 fora_da_escala=0" in capsys.readouterr().out


def test_busca_de_novo_com_checkin_respondido_nao_toca_nada(engine, factory, atleta, pasta, capsys):
    from app.db.models import CHECKIN_VERSAO, CheckinTreino

    rodar(factory, FalsoMem(_tres()), pasta)
    with Session(engine) as s:
        ativ = s.scalars(select(Atividade).where(Atividade.inicio == RODAGEM.replace(tzinfo=None))).first() or s.scalars(
            select(Atividade).order_by(Atividade.inicio)).first()
        s.add(CheckinTreino(atividade_id=ativ.id, pse=2, sensacao=1, nada_a_relatar=True, dor=False, cansaco=False,
                            sono_ruim=False, calor=False, trabalho_estresse=False, texto=None, versao=CHECKIN_VERSAO,
                            registrado_em=RODAGEM, atualizado_em=RODAGEM))
        s.commit()
    with Session(engine) as s:
        c = s.scalars(select(CheckinTreino)).one()
        foto_checkin = (c.id, c.pse, c.sensacao, c.registrado_em, c.atualizado_em, c.versao)
    antes = _estado_sugestoes(engine)
    # mesma atividade com outro valor do relogio, sem o pre-filtro (lista sem horario, arquivo de ids apagado)
    _ids(pasta).unlink()
    novo = FalsoMem({2001: (None, _fit_esforco(RODAGEM, rpe=20, feel=0, serie=9))})
    capsys.readouterr()
    assert rodar(factory, novo, pasta) == 0
    assert novo.baixados == [2001]
    assert "sugestoes: gravadas=0 sem_valor=0 fora_da_escala=0" in capsys.readouterr().out
    assert _estado_sugestoes(engine) == antes
    with Session(engine) as s:
        c = s.scalars(select(CheckinTreino)).one()
        assert (c.id, c.pse, c.sensacao, c.registrado_em, c.atualizado_em, c.versao) == foto_checkin


def test_multiesporte_na_busca_nao_grava_sugestao(engine, factory, atleta, pasta, capsys):
    from fit_tool.profile.profile_type import Sport

    h = RODAGEM
    cli = FalsoMem({
        3001: (h, _fit_esforco(h, rpe=70, feel=75, sport=Sport.MULTISPORT, duracao_s=3600.0, serie=1)),
        3002: (h + timedelta(minutes=5), _fit_esforco(h + timedelta(minutes=5), rpe=70, feel=75, sport=Sport.SWIMMING,
                                                       duracao_s=600.0, serie=2)),
        3003: (h + timedelta(minutes=30), _fit_esforco(h + timedelta(minutes=30), rpe=70, feel=75, sport=Sport.TRANSITION,
                                                        duracao_s=60.0, serie=3)),
    })
    assert rodar(factory, cli, pasta) == 0
    assert _n(engine) == 3
    assert "sugestoes: gravadas=0 sem_valor=0 fora_da_escala=0" in capsys.readouterr().out
    assert _estado_sugestoes(engine)[0] == []
