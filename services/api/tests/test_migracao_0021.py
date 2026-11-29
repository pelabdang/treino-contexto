"""Migracao 0021: convite, tentativa_convite e colunas novas (ADR 0018, item 7). Dados sinteticos."""

import pytest
import sqlalchemy as sa
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from app.db.base import Base
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

from tests.test_migracao_0014 import _cfg_e_engine, db_url  # noqa: F401

NOVAS = {"convite", "tentativa_convite"}


def _tabelas(conn):
    return set(inspect(conn).get_table_names())


def _colunas(conn, tabela):
    return {c["name"] for c in inspect(conn).get_columns(tabela)}


def _base(conn):
    conn.exec_driver_sql("INSERT INTO assessoria (id, nome) VALUES (1, 'Assessoria Teste')")
    conn.exec_driver_sql("INSERT INTO professor (id, assessoria_id, nome) VALUES (1, 1, 'Professor Teste')")
    conn.exec_driver_sql("INSERT INTO atleta (id, nome) VALUES (1, 'Atleta Teste')")
    conn.exec_driver_sql("INSERT INTO conta (id, email, senha_hash, atleta_id) VALUES (1, 'a@exemplo.test', 'h', 1)")


def _convite(conn, hash_, usado_em=None, atleta_id=None):
    conn.execute(
        sa.text(
            "INSERT INTO convite (professor_id, codigo_hash, criado_em, expira_em, usado_em, atleta_id)"
            " VALUES (1, :h, '2026-11-29 10:00:00', '2026-12-01 10:00:00', :u, :a)"
        ),
        {"h": hash_, "u": usado_em, "a": atleta_id},
    )


def _evento(conn, acao):
    conn.execute(
        sa.text(
            "INSERT INTO consentimento_evento (atleta_id, professor_id, acao, termo_versao, ocorrida_em)"
            " VALUES (1, 1, :acao, 'termo@1', '2026-11-29 12:00:00')"
        ),
        {"acao": acao},
    )


def test_0021_sobe_desce_e_sobe_de_novo_sem_tocar_nas_linhas(db_url):  # noqa: F811
    cfg, engine = _cfg_e_engine(db_url)
    command.upgrade(cfg, "0020")
    with engine.begin() as conn:
        _base(conn)
        conn.exec_driver_sql("INSERT INTO vinculo_professor_atleta (professor_id, atleta_id) VALUES (1, 1)")
        _evento(conn, "aceito")
        assert not NOVAS & _tabelas(conn)
    command.upgrade(cfg, "head")
    with engine.connect() as conn:
        assert NOVAS <= _tabelas(conn)
        assert "convite_id" in _colunas(conn, "vinculo_professor_atleta")
        assert "convite_id" in _colunas(conn, "consentimento_evento")
        assert conn.exec_driver_sql("SELECT convite_id FROM vinculo_professor_atleta").scalar() is None
        assert tuple(conn.exec_driver_sql("SELECT acao, convite_id FROM consentimento_evento").one()) == ("aceito", None)
        assert compare_metadata(MigrationContext.configure(conn), Base.metadata) == []
    command.downgrade(cfg, "0020")
    with engine.connect() as conn:
        assert not NOVAS & _tabelas(conn)
        assert "convite_id" not in _colunas(conn, "vinculo_professor_atleta")
        assert "convite_id" not in _colunas(conn, "consentimento_evento")
        assert conn.exec_driver_sql("SELECT count(*) FROM vinculo_professor_atleta").scalar() == 1
        assert conn.exec_driver_sql("SELECT count(*) FROM consentimento_evento").scalar() == 1
    command.upgrade(cfg, "head")


def test_0021_checks_do_convite_e_do_evento(db_url):  # noqa: F811
    cfg, engine = _cfg_e_engine(db_url)
    command.upgrade(cfg, "head")
    with engine.begin() as conn:
        _base(conn)
        _convite(conn, "a" * 64)
        _convite(conn, "b" * 64, "2026-11-29 11:00:00", 1)
        _evento(conn, "desfeito_pelo_professor")
    for args in [("c" * 64, "2026-11-29 11:00:00", None), ("d" * 64, None, 1), ("a" * 64, None, None)]:
        with pytest.raises(IntegrityError):
            with engine.begin() as conn:
                _convite(conn, *args)
    with pytest.raises(IntegrityError):
        with engine.begin() as conn:
            _evento(conn, "inventado")


def test_0021_downgrade_descarta_evento_novo_e_mantem_os_antigos(db_url):  # noqa: F811
    cfg, engine = _cfg_e_engine(db_url)
    command.upgrade(cfg, "head")
    with engine.begin() as conn:
        _base(conn)
        _evento(conn, "aceito")
        _evento(conn, "desfeito_pelo_professor")
    command.downgrade(cfg, "0020")
    with engine.connect() as conn:
        assert [r[0] for r in conn.exec_driver_sql("SELECT acao FROM consentimento_evento")] == ["aceito"]
