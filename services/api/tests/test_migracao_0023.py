"""Migracao 0023: feedback do professor, feedback da IA por periodo, resumo_visto, uso_ia e feedback sem check-in (#753, ADR 0019).

Dados sinteticos. Roda no SQLite e, com `TEST_DATABASE_URL`, no Postgres.
"""

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from app.db.base import Base
from sqlalchemy import create_engine, event, inspect
from sqlalchemy.exc import IntegrityError

from tests.test_migracao_0014 import _DATA, _cfg_e_engine, _com_feedback, db_url  # noqa: F401

NOVAS = {"feedback_professor", "feedback_ia_periodo", "resumo_visto", "uso_ia"}


def _colunas(conn, tabela="feedback_treino"):
    return {c["name"]: c["nullable"] for c in inspect(conn).get_columns(tabela)}


def _fk_do_checkin(conn):
    (fk,) = [f for f in inspect(conn).get_foreign_keys("feedback_treino") if f["constrained_columns"] == ["checkin_id"]]
    return fk["options"].get("ondelete")


def _unicos(conn):
    return {tuple(u["column_names"]) for u in inspect(conn).get_unique_constraints("feedback_treino")}


def _com_fk(db_url):
    """Engine com chave estrangeira ligada (no SQLite precisa do PRAGMA; no Postgres vale sempre)."""
    eng = create_engine(db_url)
    if eng.dialect.name == "sqlite":
        event.listen(eng, "connect", lambda c, _r: c.execute("PRAGMA foreign_keys=ON"))
    return eng


def _recusa(engine, sql):
    with pytest.raises(IntegrityError), engine.begin() as conn:
        conn.exec_driver_sql(sql)


def _atividade(conn, i):
    conn.exec_driver_sql("INSERT INTO atividade (id, atleta_id, fonte, fonte_id, modalidade, inicio, duracao_s) "
                         f"VALUES ({i}, 1, 't', '{i}', 'corrida', '2026-11-10 10:00:00', 1800)")


def _fb_treino(atividade_id, checkin_id="NULL", checkin_em="NULL", texto="'duas linhas'"):
    return ("INSERT INTO feedback_treino (atividade_id, checkin_id, checkin_atualizado_em, estado, texto, versao_fatos, versao_prompt, "
            "versao_checagens, provedor, modelo, tentado_em) VALUES "
            f"({atividade_id}, {checkin_id}, {checkin_em}, 'pronto', {texto}, 'fatos_treino@3', 'p', 'c', 'falso', 'falso', {_DATA})")


def test_0023_preenche_a_atividade_sobe_desce_e_sobe_de_novo(db_url):  # noqa: F811
    cfg, engine = _cfg_e_engine(db_url)
    command.upgrade(cfg, "0022")
    _com_feedback(engine)  # um feedback antigo, de um check-in
    with engine.connect() as conn:
        assert "atividade_id" not in _colunas(conn) and not NOVAS & set(inspect(conn).get_table_names())

    command.upgrade(cfg, "head")
    with engine.connect() as conn:
        assert conn.exec_driver_sql("SELECT atividade_id, checkin_id, texto, exibido_em FROM feedback_treino").one() == (
            1, 1, "tres linhas", None)  # preenchida pelo check-in; ainda nao exibido
        colunas = _colunas(conn)
        assert not colunas["atividade_id"] and colunas["checkin_id"] and colunas["checkin_atualizado_em"] and colunas["exibido_em"]
        assert _unicos(conn) == {("atividade_id",)} and _fk_do_checkin(conn) is None
        assert NOVAS <= set(inspect(conn).get_table_names())
        assert compare_metadata(MigrationContext.configure(conn), Base.metadata) == []
    # os CHECKs antigos sobreviveram a recriacao da tabela (o `compare_metadata` nao os confere)
    _recusa(engine, "UPDATE feedback_treino SET estado = 'outro'")
    _recusa(engine, "UPDATE feedback_treino SET motivo = 'provedor_erro'")
    _recusa(engine, "UPDATE feedback_treino SET texto = ''")
    _recusa(engine, f"UPDATE feedback_treino SET texto = '{'a' * 701}'")
    with engine.begin() as conn:  # um feedback sem check-in, que a 0022 nao sabe guardar
        _atividade(conn, 2)
        conn.exec_driver_sql(_fb_treino(2))

    command.downgrade(cfg, "0022")
    with engine.connect() as conn:
        assert conn.exec_driver_sql("SELECT checkin_id, texto FROM feedback_treino").all() == [(1, "tres linhas")]
        colunas = _colunas(conn)
        assert "atividade_id" not in colunas and "exibido_em" not in colunas
        assert not colunas["checkin_id"] and not colunas["checkin_atualizado_em"]
        assert _unicos(conn) == {("checkin_id",)} and _fk_do_checkin(conn) == "CASCADE"
        assert not NOVAS & set(inspect(conn).get_table_names())
    _recusa(engine, "UPDATE feedback_treino SET estado = 'outro'")

    command.upgrade(cfg, "head")
    with engine.connect() as conn:
        assert conn.exec_driver_sql("SELECT atividade_id FROM feedback_treino").scalar() == 1
        assert compare_metadata(MigrationContext.configure(conn), Base.metadata) == []
    command.downgrade(cfg, "base")
    engine.dispose()


def test_0023_feedback_sem_checkin_um_por_atividade_e_o_par_do_checkin(db_url):  # noqa: F811
    cfg, engine = _cfg_e_engine(db_url)
    command.upgrade(cfg, "head")
    _com_feedback(engine)
    with engine.begin() as conn:
        _atividade(conn, 2)
        _atividade(conn, 3)
        conn.exec_driver_sql(_fb_treino(2))
    _recusa(engine, _fb_treino(1))  # a atividade 1 ja tem o feedback do check-in
    _recusa(engine, _fb_treino(2))
    _recusa(engine, _fb_treino(3, checkin_id=1))  # check-in sem a data dele
    _recusa(engine, _fb_treino(3, checkin_em=_DATA))  # data sem o check-in
    _recusa(engine, _fb_treino("NULL"))  # todo feedback e de uma atividade
    command.downgrade(cfg, "base")
    engine.dispose()


def _prof(escopo="'treino'", atividade="1", periodo="NULL", texto="'Bom treino.'", professor=7):
    return ("INSERT INTO feedback_professor (professor_id, atleta_id, escopo, atividade_id, periodo_inicio, texto, enviado_em, "
            f"atualizado_em) VALUES ({professor}, 1, {escopo}, {atividade}, {periodo}, {texto}, {_DATA}, {_DATA})")


def _periodo(escopo="'semana'", inicio="'2026-11-02'", estado="'pronto'", motivo="NULL", texto="'Resumo.'", provedor="'falso'"):
    return ("INSERT INTO feedback_ia_periodo (atleta_id, escopo, periodo_inicio, estado, motivo, texto, versao_fatos, versao_prompt, "
            f"versao_checagens, provedor, modelo, pacote_visto, tentado_em) VALUES (1, {escopo}, {inicio}, {estado}, {motivo}, {texto}, "
            f"'fatos_periodo@1', 'p', 'c', {provedor}, 'falso', 'h', {_DATA})")


def _visto(escopo="'semana'", inicio="'2026-11-02'"):
    return f"INSERT INTO resumo_visto (atleta_id, escopo, periodo_inicio, visto_em) VALUES (1, {escopo}, {inicio}, {_DATA})"


def _uso(tipo="'rascunho'", conta=1):
    return f"INSERT INTO uso_ia (conta_id, tipo, ocorrida_em) VALUES ({conta}, {tipo}, {_DATA})"


def _mundo(engine):
    _com_feedback(engine)  # atleta 1, atividade 1, check-in 1 e o feedback da IA dele
    with engine.begin() as conn:
        conn.exec_driver_sql("INSERT INTO assessoria (id, nome) VALUES (1, 'Assessoria Teste')")
        conn.exec_driver_sql("INSERT INTO professor (id, assessoria_id, nome) VALUES (7, 1, 'Professor Teste')")
        conn.exec_driver_sql("INSERT INTO professor (id, assessoria_id, nome) VALUES (8, 1, 'Professora Teste')")
        conn.exec_driver_sql("INSERT INTO conta (id, email, senha_hash, professor_id) VALUES (1, 'p@exemplo.test', 'h', 7)")


def test_0023_checks_e_unicidade_das_tabelas_novas(db_url):  # noqa: F811
    cfg, engine = _cfg_e_engine(db_url)
    command.upgrade(cfg, "head")
    _mundo(engine)
    semana = dict(escopo="'semana'", atividade="NULL", periodo="'2026-11-02'")
    with engine.begin() as conn:
        conn.exec_driver_sql(_prof(texto=f"'{'a' * 700}'"))
        conn.exec_driver_sql(_prof(**semana, texto=f"'{'a' * 1000}'"))
        conn.exec_driver_sql(_prof(**{**semana, "escopo": "'quinzena'"}))  # mesma segunda-feira, outro escopo
        conn.exec_driver_sql(_prof(professor=8))  # outro professor, o mesmo treino
        conn.exec_driver_sql(_periodo())
        conn.exec_driver_sql(_periodo(escopo="'quinzena'", estado="'sem_feedback'", motivo="'pedido_grande_demais'",
                                      texto="NULL", provedor="NULL"))
        conn.exec_driver_sql(_visto())
        conn.exec_driver_sql(_uso())
        conn.exec_driver_sql(_uso())  # o uso conta chamadas: repete
        conn.exec_driver_sql(_uso("'feedback_ia'"))
    outra = "'2026-11-09'"
    ruins = [
        _prof(), _prof(**semana),  # um por alvo e professor
        _prof(escopo="'mes'", atividade="NULL", periodo=outra),
        _prof(atividade="NULL"), _prof(periodo=outra),  # treino sem atividade; treino com periodo
        _prof(**{**semana, "periodo": "NULL"}), _prof(**{**semana, "periodo": outra, "atividade": "1"}),
        _prof(**{**semana, "periodo": outra}, texto="''"),
        _prof(**{**semana, "periodo": outra}, texto=f"'{'a' * 1001}'"),
        _periodo(), _periodo(inicio=outra, escopo="'treino'"), _periodo(inicio=outra, estado="'outro'"),
        _periodo(inicio=outra, estado="'sem_feedback'", motivo="'qualquer'", texto="NULL"),
        _periodo(inicio=outra, texto="NULL"), _periodo(inicio=outra, provedor="NULL"),
        _periodo(inicio=outra, texto=f"'{'a' * 901}'"),
        _visto(), _visto(escopo="'treino'"), _uso("'chat'"),
    ]
    for sql in ruins:
        _recusa(engine, sql)
    with engine.begin() as conn:  # treino com 701: o limite do periodo nao vale para o treino
        conn.exec_driver_sql("DELETE FROM feedback_professor")
    _recusa(engine, _prof(texto=f"'{'a' * 701}'"))
    command.downgrade(cfg, "base")
    engine.dispose()


def _conta(conn, tabela):
    return conn.exec_driver_sql(f"SELECT count(*) FROM {tabela}").scalar()


def test_0023_o_banco_nao_apaga_o_feedback_com_o_checkin_mas_apaga_com_a_atividade(db_url):  # noqa: F811
    cfg, engine = _cfg_e_engine(db_url)
    command.upgrade(cfg, "head")
    engine.dispose()
    eng = _com_fk(db_url)
    _mundo(eng)
    with eng.begin() as conn:
        conn.exec_driver_sql(_prof())
    # a cascata do check-in e do codigo: quem esquecer de apagar o feedback antes recebe erro, nao deixa texto para tras
    _recusa(eng, "DELETE FROM checkin_treino WHERE id = 1")
    with eng.begin() as conn:  # apagar a atividade leva o check-in, o feedback da IA e o do professor
        conn.exec_driver_sql("DELETE FROM atividade WHERE id = 1")
    with eng.connect() as conn:
        assert [_conta(conn, t) for t in ("checkin_treino", "feedback_treino", "feedback_professor")] == [0, 0, 0]
    eng.dispose()


def test_0023_apagar_professor_conta_e_atleta_leva_o_que_e_deles(db_url):  # noqa: F811
    cfg, engine = _cfg_e_engine(db_url)
    command.upgrade(cfg, "head")
    engine.dispose()
    eng = _com_fk(db_url)
    _mundo(eng)
    with eng.begin() as conn:
        conn.exec_driver_sql(_prof())
        conn.exec_driver_sql(_prof(professor=8))
        conn.exec_driver_sql(_periodo())
        conn.exec_driver_sql(_visto())
        conn.exec_driver_sql(_uso())
        conn.exec_driver_sql("DELETE FROM conta WHERE id = 1")
        conn.exec_driver_sql("DELETE FROM professor WHERE id = 7")
    with eng.connect() as conn:
        assert _conta(conn, "uso_ia") == 0
        assert conn.exec_driver_sql("SELECT professor_id FROM feedback_professor").all() == [(8,)]
    with eng.begin() as conn:  # `atividade.atleta_id` nao tem cascata: as atividades saem antes (como na exclusao da conta)
        conn.exec_driver_sql("DELETE FROM atividade")
        conn.exec_driver_sql(_prof(escopo="'semana'", atividade="NULL", periodo="'2026-11-02'", professor=8))
        conn.exec_driver_sql("DELETE FROM atleta WHERE id = 1")
    with eng.connect() as conn:
        assert [_conta(conn, t) for t in sorted(NOVAS)] == [0, 0, 0, 0]
    eng.dispose()
