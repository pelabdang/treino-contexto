"""Migracao 0022: indice (dono_conta_id, atleta_id) em conversa (#705, ADR 0017, adendo 1). Dados sinteticos."""

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from app.db.base import Base
from sqlalchemy import inspect

from tests.test_migracao_0014 import _cfg_e_engine, db_url  # noqa: F401

INDICE = "ix_conversa_dono_conta_id_atleta_id"


def _indices(conn):
    return {i["name"]: i["column_names"] for i in inspect(conn).get_indexes("conversa")}


def _dados(conn):
    conn.exec_driver_sql("INSERT INTO atleta (id, nome) VALUES (1, 'Atleta Teste')")
    conn.exec_driver_sql("INSERT INTO conta (id, email, senha_hash, atleta_id) VALUES (1, 'a@exemplo.test', 'h', 1)")
    conn.exec_driver_sql("INSERT INTO assessoria (id, nome) VALUES (1, 'Assessoria Teste')")
    conn.exec_driver_sql("INSERT INTO professor (id, assessoria_id, nome) VALUES (1, 1, 'Professor Teste')")
    conn.exec_driver_sql("INSERT INTO conta (id, email, senha_hash, professor_id) VALUES (2, 'p@exemplo.test', 'h', 1)")
    conn.exec_driver_sql("INSERT INTO conversa (id, atleta_id, dono_conta_id, titulo) VALUES (1, 1, 1, 'Como foi a semana?')")
    conn.exec_driver_sql(
        "INSERT INTO conversa (id, atleta_id, dono_papel, dono_conta_id, titulo) VALUES (2, 1, 'professor', 2, 'Carga do aluno')"
    )


def test_0022_sobe_desce_e_sobe_de_novo_sem_tocar_nas_linhas(db_url):  # noqa: F811
    cfg, engine = _cfg_e_engine(db_url)
    command.upgrade(cfg, "0021")
    with engine.begin() as conn:
        assert INDICE not in _indices(conn)
        _dados(conn)
    command.upgrade(cfg, "head")
    with engine.connect() as conn:
        assert _indices(conn)[INDICE] == ["dono_conta_id", "atleta_id"]
        assert conn.exec_driver_sql("SELECT count(*) FROM conversa").scalar() == 2
        assert compare_metadata(MigrationContext.configure(conn), Base.metadata) == []
    command.downgrade(cfg, "0021")
    with engine.connect() as conn:
        assert INDICE not in _indices(conn)
        assert "ix_conversa_atleta_id" in _indices(conn)
        assert conn.exec_driver_sql("SELECT count(*) FROM conversa").scalar() == 2
    command.upgrade(cfg, "head")
