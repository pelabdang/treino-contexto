"""Comando `worker.carregar_chat` (issue #648). Dados sinteticos; o chat roda com o provedor falso do `.env` (`criar_redator`)."""

import json
import os
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from pathlib import Path

import pytest
from app.chat import laco
from app.chat.registro import Consulta, Quem, executar
from app.config import Settings
from app.db import models  # noqa: F401
from app.db.base import Base
from app.db.models import Atividade, Atleta, CargaAtividade, CheckinTreino
from app.llm.camada import criar_redator
from app.servicos.fuso import data_local
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

from worker import carregar_chat

PASTA = Path(__file__).resolve().parents[2] / "api" / "tests" / "fixtures" / "chat"


@pytest.fixture
def engine():
    eng = create_engine(os.environ.get("TEST_DATABASE_URL", "sqlite://"))
    Base.metadata.drop_all(eng)
    Base.metadata.create_all(eng)
    yield eng
    Base.metadata.drop_all(eng)
    eng.dispose()


@pytest.fixture
def fabrica(engine, monkeypatch):
    from app.db import session as sessao

    f = sessionmaker(bind=engine, expire_on_commit=False)
    monkeypatch.setattr(sessao, "SessionLocal", f)
    return f


def _contagens(s):
    return [s.scalar(select(func.count()).select_from(t)) for t in (Atleta, Atividade, CheckinTreino)]


def test_carrega_e_e_idempotente(fabrica, capsys):
    assert carregar_chat.main(["--fixtures", str(PASTA)]) == 0
    assert "atletas=2 treinos=16" in capsys.readouterr().out
    with fabrica() as s:
        antes = _contagens(s)
        assert antes == [2, 16, 16]
        assert s.scalar(select(func.count()).select_from(CargaAtividade)) >= 0
    assert carregar_chat.main(["--fixtures", str(PASTA)]) == 0
    with fabrica() as s:
        assert _contagens(s) == antes


def test_checkins_respeitam_o_check_do_banco(fabrica):
    assert carregar_chat.main(["--fixtures", str(PASTA)]) == 0
    with fabrica() as s:
        calor = s.scalars(select(CheckinTreino).where(CheckinTreino.calor.is_(True))).all()
        assert len(calor) == 1 and calor[0].texto and calor[0].nada_a_relatar is False


def test_recusa_atleta_que_nao_e_da_fixture(fabrica, capsys):
    with fabrica() as s:
        s.add(Atleta(nome="Atleta Fixture Chat A"))  # sem assessoria da fixture
        s.commit()
    assert carregar_chat.main(["--fixtures", str(PASTA)]) == 1
    assert "nao veio desta carga" in capsys.readouterr().err
    with fabrica() as s:
        assert _contagens(s) == [1, 0, 0]


def test_fixture_invalida(tmp_path, capsys):
    (tmp_path / "atletas.json").write_text(json.dumps({"assessoria": "x", "atletas": {"a": {"nome": "n", "treinos": [{"fonte_id": "1"}]}}}))
    assert carregar_chat.main(["--fixtures", str(tmp_path)]) == 1
    assert "fora do formato" in capsys.readouterr().err
    assert carregar_chat.main(["--fixtures", str(tmp_path / "nada")]) == 1


def test_o_chat_responde_com_o_provedor_falso_do_env(fabrica, engine):
    """O que o guia faz: carrega, `LLM_PROVIDER=falso`, pergunta. Resposta `respondida`, so com numeros do resultado da ferramenta."""
    assert carregar_chat.main(["--fixtures", str(PASTA)]) == 0
    with fabrica() as s:
        atleta = s.scalars(select(Atleta).where(Atleta.nome == "Atleta Fixture Chat A")).one()
        redator = criar_redator(Settings(_env_file=None, llm_provider="falso"), sem_pausa=True)
        consulta = Consulta(quem=Quem("atleta", 1), atleta_id=atleta.id, hoje=date.today())
        r = laco.responder(redator, lambda nome, args: executar(s, consulta, nome, args), consulta, "Como foi meu último treino?")
    assert r.estado == "respondida", r.motivos
    assert [c["nome"] for c in r.chamadas_ferramenta] == ["listar_atividades"]
    assert r.resposta.startswith("Seu treino mais recente foi em ") and r.resposta.endswith(" treinos.") and (r.provedor, r.modelo) == ("falso", "falso")


@pytest.mark.parametrize("agora", [
    datetime(2030, 3, 14, 15, 0, tzinfo=timezone.utc),   # 12h de Sao Paulo
    datetime(2030, 3, 15, 0, 30, tzinfo=timezone.utc),   # 21h30 de Sao Paulo de 14/03: a data UTC ja e 15/03
    datetime(2030, 3, 15, 2, 59, tzinfo=timezone.utc),   # 23h59 de Sao Paulo
    datetime(2030, 3, 15, 3, 0, tzinfo=timezone.utc),    # 00h de Sao Paulo de 15/03
])
def test_os_treinos_relativos_seguem_o_dia_de_sao_paulo_em_qualquer_hora(fabrica, agora):
    """#715: `dias_atras` conta em dias do calendario local; entre 21h e 24h em Sao Paulo o UTC ja e o dia seguinte."""
    dados = carregar_chat._ler(PASTA)
    with fabrica() as s:
        carregar_chat.carregar(s, dados, agora=agora)
        s.commit()
        hoje = agora.astimezone(ZoneInfo("America/Sao_Paulo")).date()
        esperado = {t["fonte_id"]: hoje - timedelta(days=t["dias_atras"]) for a in dados["atletas"].values() for t in a["treinos"]}
        achado = {a.fonte_id: data_local(a.inicio, a.fuso_min) for a in s.scalars(select(Atividade))}
        assert achado == esperado
        assert all(a.inicio.replace(tzinfo=timezone.utc) < agora for a in s.scalars(select(Atividade)))  # nenhum treino no futuro
