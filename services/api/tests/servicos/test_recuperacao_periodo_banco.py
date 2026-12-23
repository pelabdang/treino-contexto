"""`recuperacao_periodo@1` lida do BANCO (issue #895, P4 da Meta 20; ADR 0019, adendo 3, seções 1 a 3). Noites SINTÉTICAS na
`recuperacao_dia`, com os números do adendo (conta à mão em docs/metricas/recuperacao-periodo.md). Sem data fixa de relógio: a leitura não usa
relógio, só a segunda-feira do período."""

from datetime import date, timedelta

import pytest
from app.db.models import Atleta, RecuperacaoDia
from app.metricas import recuperacao_periodo as rp
from app.servicos import recuperacao_periodo_banco as rpb
from sqlalchemy import event, select
from tests import noites_de_teste as nt

SEG = date(2030, 3, 11)  # segunda-feira sintética que abre o período
assert SEG.weekday() == 0


def _atleta(session, nome="Atleta Ficticio"):
    a = Atleta(nome=nome)
    session.add(a)
    session.flush()
    return a.id


def _medida(r, chave):
    return next(m for m in r.medidas if m.chave == chave)


def _estados(r):
    return {m.chave: m.estado for m in r.medidas}


def test_semana_com_as_tres_medidas_bate_com_o_oraculo(session):
    a = _atleta(session)
    nt.normal(session, a, SEG)
    nt.periodo(session, a, SEG, sono=nt.SONO_DENTRO, vfc=nt.VFC_ABAIXO, fc=nt.FC_ACIMA)
    r = rpb.recuperacao_do_periodo(session, a, "semana", SEG)
    assert (r.versao, r.estado, r.total_noites) == ("recuperacao_periodo@1", "ok", 7)
    assert _estados(r) == {"sono": "dentro", "vfc": "abaixo", "fc_repouso": "acima"}
    assert (_medida(r, "sono").n, _medida(r, "sono").total) == (6, 7)
    assert (_medida(r, "sono").valor_texto, _medida(r, "sono").normal_texto) == ("7 h 3 min", "7 h 15 min")
    assert (_medida(r, "vfc").valor_texto, _medida(r, "vfc").diferenca_texto) == ("43 ms", "5 ms abaixo")
    assert (_medida(r, "fc_repouso").valor_texto, _medida(r, "fc_repouso").diferenca_texto) == ("60 bpm", "8 bpm acima")


def test_quinzena_junta_as_14_noites_e_o_normal_termina_antes_da_primeira_semana(session):
    a = _atleta(session)
    nt.normal(session, a, SEG)
    # 5 noites em cada semana: a quinzena tem 10 de 14 noites (mínimo 8); os valores da segunda semana estão no período, não no normal
    nt.periodo(session, a, SEG, vfc=[41, 43, 43, 44, 45, None, None, 41, 43, 43, 44, 45])
    r = rpb.recuperacao_do_periodo(session, a, "quinzena", SEG)
    m = _medida(r, "vfc")
    assert (r.total_noites, m.total, m.n, m.estado, m.valor_texto, m.normal_texto) == (14, 14, 10, "abaixo", "43 ms", "48 ms")


def test_periodo_sem_nenhuma_noite_e_sem_dado(session):
    a = _atleta(session)
    r = rpb.recuperacao_do_periodo(session, a, "semana", SEG)
    assert r.estado == "sem_dado" and set(_estados(r).values()) == {"sem_dado"}


def test_so_o_normal_gravado_o_periodo_sem_noite_e_sem_dado(session):
    a = _atleta(session)
    nt.normal(session, a, SEG)
    assert rpb.recuperacao_do_periodo(session, a, "semana", SEG).estado == "sem_dado"


def test_poucas_noites_nao_traz_valor_nem_comparacao(session):
    a = _atleta(session)
    nt.normal(session, a, SEG)
    nt.periodo(session, a, SEG, sono=[400, 415, 420])  # 3 de 7, abaixo do mínimo de 4
    r = rpb.recuperacao_do_periodo(session, a, "semana", SEG)
    m = _medida(r, "sono")
    assert (r.estado, m.estado, m.n, m.total, m.valor, m.valor_texto) == ("poucas_noites", "poucas_noites", 3, 7, None, None)


def test_normal_aprendendo_com_13_noites_traz_o_valor_sem_normal(session):
    a = _atleta(session)
    nt.normal(session, a, SEG, sono=nt.SONO_MIN[:13], vfc=[], fc=[])
    nt.periodo(session, a, SEG, sono=nt.SONO_DENTRO)
    m = _medida(rpb.recuperacao_do_periodo(session, a, "semana", SEG), "sono")
    assert (m.estado, m.valor_texto, m.normal_texto, m.diferenca_texto) == ("aprendendo", "7 h 3 min", None, None)


def test_as_medidas_sao_independentes(session):
    a = _atleta(session)
    nt.normal(session, a, SEG)
    nt.periodo(session, a, SEG, fc=nt.FC_ACIMA)  # sono e VFC sem nenhuma noite no período
    r = rpb.recuperacao_do_periodo(session, a, "semana", SEG)
    assert r.estado == "ok" and _estados(r) == {"sono": "sem_dado", "vfc": "sem_dado", "fc_repouso": "acima"}


def test_a_janela_do_normal_vai_de_28_antes_da_segunda_ate_a_vespera(session):
    """A noite de `segunda - 28` entra no normal e a de `segunda - 29` não; a do domingo seguinte ao período (segunda + 7) não entra."""
    a = _atleta(session)
    for i in range(14):  # 14 noites de VFC dentro da janela: o normal existe...
        nt.gravar(session, a, SEG - timedelta(days=28 - i), vfc=48)
    nt.periodo(session, a, SEG, vfc=[48, 48, 48, 48, 48])
    antes = _medida(rpb.recuperacao_do_periodo(session, a, "semana", SEG), "vfc")
    assert (antes.estado, antes.n_normal) == ("dentro", 14)
    nt.gravar(session, a, SEG - timedelta(days=29), vfc=48)  # fora da janela: não muda o n do normal
    nt.gravar(session, a, SEG + timedelta(days=7), vfc=10)  # noite de domingo para segunda: é do período seguinte
    depois = _medida(rpb.recuperacao_do_periodo(session, a, "semana", SEG), "vfc")
    assert (depois.estado, depois.n, depois.n_normal, depois.valor) == ("dentro", 5, 14, 48)


def test_o_periodo_nao_entra_no_proprio_normal(session):
    """Com o período anormal e sem nada antes, o normal fica `aprendendo`: as noites do período não viram o normal delas mesmas."""
    a = _atleta(session)
    nt.periodo(session, a, SEG, vfc=[20] * 7)
    m = _medida(rpb.recuperacao_do_periodo(session, a, "semana", SEG), "vfc")
    assert (m.estado, m.n_normal) == ("aprendendo", 0)


def test_outro_atleta_nunca_entra(session):
    a, b = _atleta(session), _atleta(session, "Outro Ficticio")
    nt.normal(session, a, SEG)
    nt.periodo(session, a, SEG, vfc=nt.VFC_ABAIXO)
    nt.normal(session, b, SEG, vfc=[100] * 14)
    nt.periodo(session, b, SEG, sono=[300] * 7, vfc=[10] * 7, fc=[90] * 7)
    r = rpb.recuperacao_do_periodo(session, a, "semana", SEG)
    assert _estados(r) == {"sono": "sem_dado", "vfc": "abaixo", "fc_repouso": "sem_dado"}
    assert _medida(r, "vfc").valor_texto == "43 ms"


def test_noite_que_chega_depois_muda_o_resultado(session):
    a = _atleta(session)
    nt.normal(session, a, SEG)
    nt.periodo(session, a, SEG, vfc=[41, 43, 43])  # 3 de 7: poucas noites
    assert _medida(rpb.recuperacao_do_periodo(session, a, "semana", SEG), "vfc").estado == "poucas_noites"
    nt.gravar(session, a, SEG + timedelta(days=3), vfc=44)  # a busca do Garmin traz a noite de quinta
    nt.gravar(session, a, SEG + timedelta(days=4), vfc=45)
    m = _medida(rpb.recuperacao_do_periodo(session, a, "semana", SEG), "vfc")
    assert (m.estado, m.n, m.valor_texto) == ("abaixo", 5, "43 ms")


def test_uma_consulta_so_e_so_a_recuperacao_dia(session):
    a = _atleta(session)
    nt.normal(session, a, SEG)
    nt.periodo(session, a, SEG, sono=nt.SONO_DENTRO, vfc=nt.VFC_ABAIXO, fc=nt.FC_ACIMA)
    session.expire_all()
    comandos = []
    grava = lambda conn, cursor, statement, *args: comandos.append(statement)  # noqa: E731
    engine = session.get_bind()
    event.listen(engine, "before_cursor_execute", grava)
    try:
        rpb.recuperacao_do_periodo(session, a, "quinzena", SEG)
    finally:
        event.remove(engine, "before_cursor_execute", grava)
    assert len(comandos) == 1 and "recuperacao_dia" in comandos[0]


def test_janela_de_leitura():
    assert rpb.janela_de_leitura("semana", SEG) == (SEG - timedelta(days=28), SEG + timedelta(days=6))
    assert rpb.janela_de_leitura("quinzena", SEG) == (SEG - timedelta(days=28), SEG + timedelta(days=13))


def test_nao_grava_nada(session):
    a = _atleta(session)
    nt.normal(session, a, SEG)
    antes = session.scalars(select(RecuperacaoDia.importado_em).order_by(RecuperacaoDia.id)).all()
    rpb.recuperacao_do_periodo(session, a, "semana", SEG)
    assert session.scalars(select(RecuperacaoDia.importado_em).order_by(RecuperacaoDia.id)).all() == antes
    assert not session.new and not session.dirty


@pytest.mark.parametrize("escopo", ["semana", "quinzena"])
def test_total_de_noites_acompanha_o_escopo(session, escopo):
    a = _atleta(session)
    assert rpb.recuperacao_do_periodo(session, a, escopo, SEG).total_noites == (7 if escopo == "semana" else 14) == rp.DIAS_POR_SEMANA * (1 if escopo == "semana" else 2)
