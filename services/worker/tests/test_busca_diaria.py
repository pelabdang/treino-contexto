"""worker.busca_diaria (issue #778): cliente Garmin FALSO, FIT sintetico, banco em memoria, nenhuma conexao de rede.

Nenhum teste entra em conta nenhuma. Dados inventados.
"""

import io
import os
import socket
import threading
import zipfile
from datetime import date, datetime, timezone
from pathlib import Path

import pytest
from app.db import models  # noqa: F401
from app.db.base import Base
from app.db.models import Atividade, Atleta, RecuperacaoDia
from sqlalchemy import create_engine, func, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from worker import busca_diaria
from worker.busca_diaria import EmAndamento, main, trava
from worker.garmin_cliente import (
    AtividadeGarmin,
    ErroConfiguracao,
    ErroLimite,
    ErroLogin,
    ErroMfa,
    ErroRede,
    NoiteRecuperacao,
    extrair_fit,
)

RAIZ = Path(__file__).resolve().parents[3]
FITS = RAIZ / "tests" / "fixtures" / "garmin" / "fit"
HOJE = date(2025, 4, 2)
AGORA = datetime(2025, 4, 2, 6, 30, tzinfo=timezone.utc)
RODAGEM = datetime(2025, 4, 2, 8, 0, tzinfo=timezone.utc)
INTERVALADO = datetime(2025, 4, 1, 9, 0, tzinfo=timezone.utc)
SEGREDO = "senha-sintetica-123"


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
    return tmp_path / "garmin"


def _zip(nome_fit: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("1_ACTIVITY.fit", (FITS / nome_fit).read_bytes())
    return buf.getvalue()


class Falso:
    """Cliente Garmin falso para treinos e recuperacao; guarda as chamadas."""

    def __init__(self, erro_listar=None, erro_recuperacao=None):
        self.atividades = {1001: (RODAGEM, "upload_rodagem_6km.fit"), 1002: (INTERVALADO, "upload_intervalado_5x1km.fit")}
        self.erro_listar, self.erro_recuperacao = erro_listar, erro_recuperacao
        self.listagens, self.baixados, self.noites = [], [], []

    def listar(self, desde, ate):
        self.listagens.append((desde, ate))
        if self.erro_listar:
            raise self.erro_listar
        return [AtividadeGarmin(i, v[0]) for i, v in self.atividades.items()]

    def baixar_fit(self, atividade_id):
        self.baixados.append(atividade_id)
        return extrair_fit(_zip(self.atividades[atividade_id][1]))

    def recuperacao(self, noite):
        self.noites.append(noite)
        if self.erro_recuperacao:
            raise self.erro_recuperacao
        return NoiteRecuperacao(noite, 27000, 55.0, 48)


def rodar(factory, cliente, pasta, *args, **k):
    env = {"GARMINTOKENS": str(pasta / "token")}  # nunca a pasta real do repositorio
    return main(["--atleta", "Atleta Ficticio", "--sem-clima", *args], cliente=cliente, session_factory=factory, hoje=HOJE,
                fit_dir=pasta.parent / "fit", env=env, pasta=pasta, pausa=lambda s: None, agora=AGORA, **k)


def _n(engine, tabela):
    with Session(engine) as s:
        return s.scalar(select(func.count()).select_from(tabela))


def _log(pasta):
    return (pasta / "busca-diaria.log").read_text(encoding="utf-8")


# ---------- caminho feliz e idempotencia ----------

def test_roda_treinos_e_depois_recuperacao_com_janela_de_7_dias(engine, factory, atleta, pasta, capsys):
    cli = Falso()
    assert rodar(factory, cli, pasta) == 0
    assert cli.listagens == [(date(2025, 3, 27), HOJE)]  # 7 dias contando hoje
    assert _n(engine, Atividade) == 2
    assert cli.noites and _n(engine, RecuperacaoDia) > 0
    out = capsys.readouterr().out
    assert out.index("garmin:") < out.index("recuperacao:")
    assert not (pasta / "busca-diaria.lock").exists()


def test_dias_muda_a_janela(engine, factory, atleta, pasta):
    cli = Falso()
    assert rodar(factory, cli, pasta, "--dias", "3") == 0
    assert cli.listagens == [(date(2025, 3, 31), HOJE)]


def test_rodar_duas_vezes_nao_duplica(engine, factory, atleta, pasta):
    rodar(factory, Falso(), pasta)
    ativ, noites = _n(engine, Atividade), _n(engine, RecuperacaoDia)
    segundo = Falso()
    assert rodar(factory, segundo, pasta) == 0
    assert segundo.baixados == []  # ja no banco
    assert _n(engine, Atividade) == ativ == 2
    assert _n(engine, RecuperacaoDia) == noites
    assert len(_log(pasta).splitlines()) == 2


def test_um_login_so_para_os_dois_comandos(engine, factory, atleta, pasta):
    logins = []

    def entrar(env, ler_codigo):
        logins.append(ler_codigo())  # sem terminal: nunca pergunta o codigo
        return Falso()

    assert rodar(factory, None, pasta, entrar=entrar) == 0
    assert logins == [None]


# ---------- paradas ----------

@pytest.mark.parametrize("erro,codigo", [(ErroLogin("x"), 2), (ErroMfa("x"), 3), (ErroLimite("x"), 4), (ErroRede("x"), 5)])
def test_erro_nos_treinos_para_sem_repetir_e_sem_recuperacao(engine, factory, atleta, pasta, erro, codigo):
    cli = Falso(erro_listar=erro)
    assert rodar(factory, cli, pasta) == codigo
    assert len(cli.listagens) == 1 and cli.noites == []
    assert _log(pasta).split()[1] == f"saida={codigo}"


@pytest.mark.parametrize("erro,codigo", [(ErroLogin("x"), 2), (ErroMfa("x"), 3), (ErroConfiguracao("x"), 1)])
def test_login_que_falha_nao_roda_nada(engine, factory, atleta, pasta, erro, codigo, capsys):
    def entrar(env, ler_codigo):
        raise erro

    assert rodar(factory, None, pasta, entrar=entrar) == codigo
    assert "erro:" in capsys.readouterr().err
    assert _n(engine, Atividade) == 0


def test_429_na_recuperacao_para_e_devolve_4(engine, factory, atleta, pasta):
    cli = Falso(erro_recuperacao=ErroLimite("x"))
    assert rodar(factory, cli, pasta) == 4
    assert len(cli.noites) == 1  # parou na primeira chamada, sem repetir
    assert _n(engine, Atividade) == 2  # o que ja estava gravado fica


def test_atleta_inexistente_sai_com_1(engine, factory, pasta, capsys):
    assert rodar(factory, Falso(), pasta) == 1
    assert "atleta nao encontrado" in capsys.readouterr().err


def test_banco_desligado_da_8_sem_tocar_no_garmin(pasta, capsys):
    class Fora:
        def __enter__(self):
            raise OperationalError("select 1", {}, Exception("conexao recusada"))

        def __exit__(self, *a):
            return False

    cli = Falso()
    assert rodar(lambda: Fora(), cli, pasta) == 8
    assert "banco indisponivel" in capsys.readouterr().err
    assert cli.listagens == []
    assert " saida=8" in _log(pasta)


def test_dias_invalido(factory, pasta):
    assert rodar(factory, Falso(), pasta, "--dias", "0") == 1


# ---------- trava ----------

def test_duas_execucoes_ao_mesmo_tempo_a_segunda_sai_com_7(engine, factory, atleta, pasta, capsys):
    with trava(pasta / "busca-diaria.lock"):
        cli = Falso()
        assert rodar(factory, cli, pasta) == 7
        assert cli.listagens == [] and _n(engine, Atividade) == 0
    assert "em andamento" in capsys.readouterr().err
    assert rodar(factory, Falso(), pasta) == 0  # solta a trava, a proxima roda


def test_trava_solta_mesmo_com_erro(pasta):
    with pytest.raises(RuntimeError):
        with trava(pasta / "busca-diaria.lock"):
            raise RuntimeError
    assert not (pasta / "busca-diaria.lock").exists()


def test_trava_so_uma_entre_threads(pasta):
    resultados = []
    barreira = threading.Barrier(4)

    def tenta():
        barreira.wait()
        try:
            with trava(pasta / "busca-diaria.lock"):
                resultados.append("ok")
                threading.Event().wait(0.3)
        except EmAndamento:
            resultados.append("barrada")

    ts = [threading.Thread(target=tenta) for _ in range(4)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    assert resultados.count("ok") == 1 and resultados.count("barrada") == 3


def test_trava_velha_e_refeita(pasta):
    lock = pasta / "busca-diaria.lock"
    pasta.mkdir(parents=True)
    lock.write_text("")
    futuro = lock.stat().st_mtime + busca_diaria.TRAVA_VELHA_S + 60
    with trava(lock, agora=lambda: futuro):
        assert lock.exists()
    assert not lock.exists()


# ---------- registro ----------

def test_registro_so_tem_hora_codigos_e_contagens(engine, factory, atleta, pasta):
    rodar(factory, Falso(), pasta)
    texto = _log(pasta)
    linha = texto.splitlines()[0]
    assert linha.startswith("2025-04-02T06:30:00Z saida=0 treinos=0 recuperacao=0 ")
    assert "listadas=2" in linha and "noites_novas=" in linha
    assert "sugestoes gravadas=0 sem_valor=2 fora_da_escala=0" in linha  # so contagens (FIT sem esforco nem sensacao)
    resto = texto.replace("2025-04-02T06:30:00Z", "")
    for proibido in (SEGREDO, "atleta@", "Atleta", "token", "2025-03", "27000", "55.0", "1001"):
        assert proibido not in resto


def test_registro_de_erro_nao_traz_mensagem(engine, factory, atleta, pasta):
    rodar(factory, Falso(erro_listar=ErroLogin(f"senha {SEGREDO} recusada")), pasta)
    assert SEGREDO not in _log(pasta)
    assert _log(pasta).split()[1:4] == ["saida=2", "treinos=2", "recuperacao=-"]
