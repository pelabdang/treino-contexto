"""Migracao 0024: tabela `checkin_sugestao_garmin` (#791, adendo 2 da ADR 0012). Valores inventados.

Roda no SQLite e, com `TEST_DATABASE_URL`, no Postgres.
"""

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from app.db.base import Base
from sqlalchemy import inspect

from tests.test_migracao_0014 import _cfg_e_engine, db_url  # noqa: F401
from tests.test_migracao_0023 import _atividade, _com_fk, _recusa

TABELA = "checkin_sugestao_garmin"
AGORA = "'2026-12-01 10:00:00'"


def _sug(atividade_id=1, pse="7", sensacao="4", origem="'fit'"):
    return (f"INSERT INTO {TABELA} (atividade_id, pse, sensacao, origem, versao, lida_em) "
            f"VALUES ({atividade_id}, {pse}, {sensacao}, {origem}, 'esforco_garmin@1', {AGORA})")


def _subir(db_url):  # noqa: F811
    cfg, engine = _cfg_e_engine(db_url)
    command.upgrade(cfg, "head")
    with engine.begin() as conn:
        conn.exec_driver_sql("INSERT INTO atleta (id, nome) VALUES (1, 'Ana Ficticia')")
        _atividade(conn, 1)
        _atividade(conn, 2)
    return cfg, engine


def test_0024_sobe_desce_e_sobe_de_novo(db_url):  # noqa: F811
    cfg, engine = _cfg_e_engine(db_url)
    command.upgrade(cfg, "0023")
    with engine.connect() as conn:
        assert TABELA not in inspect(conn).get_table_names()
    command.upgrade(cfg, "head")
    with engine.connect() as conn:
        assert TABELA in inspect(conn).get_table_names()
        colunas = {c["name"]: c["nullable"] for c in inspect(conn).get_columns(TABELA)}
        assert colunas == {"id": False, "atividade_id": False, "pse": True, "sensacao": True, "origem": False,
                           "versao": False, "lida_em": False}
        assert compare_metadata(MigrationContext.configure(conn), Base.metadata) == []
    command.downgrade(cfg, "0023")
    with engine.connect() as conn:
        assert TABELA not in inspect(conn).get_table_names()
        assert "atividade" in inspect(conn).get_table_names()  # nada anterior mudou
    command.upgrade(cfg, "head")
    with engine.connect() as conn:
        assert TABELA in inspect(conn).get_table_names()


def test_aceita_so_pse_so_sensacao_e_os_extremos(db_url):  # noqa: F811
    _, engine = _subir(db_url)
    with engine.begin() as conn:
        conn.exec_driver_sql(_sug(1, pse="0", sensacao="NULL"))
        conn.exec_driver_sql(_sug(2, pse="NULL", sensacao="5", origem="'garmin_connect'"))
    with engine.connect() as conn:
        assert conn.exec_driver_sql(f"SELECT count(*) FROM {TABELA}").scalar() == 2


@pytest.mark.parametrize("pse,sensacao,origem", [
    ("-1", "3", "'fit'"), ("11", "3", "'fit'"),            # pse fora de 0 a 10
    ("5", "0", "'fit'"), ("5", "6", "'fit'"),              # sensacao fora de 1 a 5
    ("5", "3", "'outra'"), ("5", "3", "NULL"),             # origem invalida ou ausente
    ("NULL", "NULL", "'fit'"),                             # sem nenhum valor
])
def test_checks_recusam(db_url, pse, sensacao, origem):  # noqa: F811
    _, engine = _subir(db_url)
    _recusa(engine, _sug(1, pse, sensacao, origem))


def test_unique_por_atividade(db_url):  # noqa: F811
    _, engine = _subir(db_url)
    with engine.begin() as conn:
        conn.exec_driver_sql(_sug(1))
    _recusa(engine, _sug(1, pse="2"))


def test_cascata_apagar_a_atividade_apaga_a_sugestao(db_url):  # noqa: F811
    _, _ = _subir(db_url)
    engine = _com_fk(db_url)
    with engine.begin() as conn:
        conn.exec_driver_sql(_sug(1))
        conn.exec_driver_sql(_sug(2))
        conn.exec_driver_sql("DELETE FROM atividade WHERE id = 1")
    with engine.connect() as conn:
        assert conn.exec_driver_sql(f"SELECT atividade_id FROM {TABELA}").all() == [(2,)]
