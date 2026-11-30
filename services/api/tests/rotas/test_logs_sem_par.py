"""Logs sem o par professor e atleta (decisao do Theo, 30/11). Professor e atletas SINTETICOS, com sessao de verdade.

Professor e aluno juntos num log dizem quem acompanha quem (dado de saude indireto): as rotas de conexao, aceite e desfazer logam so a conta.
"""

from __future__ import annotations

import logging

from app.servicos import consentimento as cons

from tests.rotas.test_desfazer_e_listas import ANA, BIA, LIA, PAULO, TERMO, _conectar, _h, client, tempo  # noqa: F401


def _logs_de_rotas(caplog):
    return [r.getMessage() for r in caplog.records if r.name.startswith("app.rotas.")]


def _sem_par(mensagens):
    for m in mensagens:
        assert "professor=" not in m or "atleta=" not in m, m  # nunca os dois ids na mesma linha
        assert f"atleta={ANA}" not in m and f"atleta={BIA}" not in m, m


def test_aceitar_pelo_convite_loga_so_a_conta(client, session, caplog):  # noqa: F811
    caplog.set_level(logging.DEBUG)
    _conectar(client, session, "ana", ANA, PAULO)
    logs = _logs_de_rotas(caplog)
    assert any(m.startswith("convite: aceito conta=") for m in logs)
    _sem_par(logs)


def test_desfazer_pelos_dois_lados_e_o_apelido_logam_so_a_conta(client, session, caplog):  # noqa: F811
    caplog.set_level(logging.DEBUG)
    _conectar(client, session, "ana", ANA, PAULO)
    assert client.delete(f"/professores/{PAULO}/alunos/{ANA}", headers=_h(client, "paulo")).status_code == 204
    _conectar(client, session, "ana", ANA, PAULO)
    assert client.delete(f"/atletas/{ANA}/conexoes/{PAULO}", headers=_h(client, "ana")).status_code == 204
    _conectar(client, session, "bia", BIA, LIA)
    assert client.delete(f"/atletas/{BIA}/professores/{LIA}/consentimento", headers=_h(client, "bia")).status_code == 204
    logs = _logs_de_rotas(caplog)
    assert [m.split("=")[0] for m in logs if "desfeit" in m] == ["aluno desfeito pelo professor: conta", "conexao desfeita pelo atleta: conta",
                                                                  "conexao desfeita pelo atleta: conta"]
    _sem_par(logs)


def test_aceitar_o_consentimento_loga_so_a_conta(client, session, caplog):  # noqa: F811
    from app.db.models import VinculoProfessorAtleta
    session.add(VinculoProfessorAtleta(professor_id=PAULO, atleta_id=ANA))  # vinculo antigo do operador, sem aceite
    session.commit()
    caplog.set_level(logging.DEBUG)
    r = client.put(f"/atletas/{ANA}/professores/{PAULO}/consentimento", json={"termo_versao": cons.TERMO_VIGENTE}, headers=_h(client, "ana"))
    assert r.status_code == 200
    logs = _logs_de_rotas(caplog)
    assert any(m.startswith("consentimento aceito: conta=") for m in logs)
    _sem_par(logs)
