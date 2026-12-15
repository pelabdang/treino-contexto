"""Período fechado, janela de 12 semanas e `periodo_texto` (#814). Datas inventadas; o "hoje" vem do caso, nunca do relógio."""

import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

from app.servicos import periodo as p

FIXTURE = Path(__file__).parent / "fixtures" / "feedback_professor" / "resumos.json"
DADOS = json.loads(FIXTURE.read_text(encoding="utf-8"))
D = date.fromisoformat


@pytest.mark.parametrize("caso", [c for c in DADOS["elegibilidade"] if c["estado"] != "sem_treinos"], ids=lambda c: c["id"])
def test_elegibilidade_do_resumos_json(caso):
    assert p.estado_do_periodo(caso["escopo"], D(caso["inicio"]), D(caso["hoje"])) == caso["estado"]


def test_e08_sem_treino_e_periodo_fechado_o_resumo_e_de_outra_camada():
    # E08: o período é fechado; "sem treinos" é decisão de quem conta as atividades.
    assert p.estado_do_periodo("semana", D("2030-03-04"), D("2030-03-15")) == p.FECHADA


def test_domingo_ainda_nao_passou_e_segunda_seguinte_fecha():
    assert p.estado_do_periodo("semana", D("2030-03-04"), D("2030-03-10")) == p.EM_CURSO
    assert p.estado_do_periodo("semana", D("2030-03-04"), D("2030-03-11")) == p.FECHADA


def test_chave_valida_mesmo_em_curso_tem_prioridade_de_chave_invalida():
    assert p.estado_do_periodo("semana", D("2030-03-12"), D("2030-03-15")) == p.CHAVE_INVALIDA
    assert p.estado_do_periodo("quinzena", D("2030-03-12"), D("2030-03-30")) == p.CHAVE_INVALIDA


def test_quinzena_fora_da_janela_se_a_primeira_semana_sai():
    hoje = D("2030-03-15")
    assert p.estado_do_periodo("quinzena", D("2029-12-17"), hoje) == p.FECHADA
    assert p.estado_do_periodo("quinzena", D("2029-12-10"), hoje) == p.FORA_DA_JANELA


def test_janela_comeca_na_12a_segunda_para_tras():
    assert p.primeira_segunda_da_janela(D("2030-03-15")) == D("2029-12-17")
    # numa segunda, a semana em curso e a que acabou de fechar: a janela anda junto
    assert p.primeira_segunda_da_janela(D("2030-03-11")) == D("2029-12-17")
    assert p.primeira_segunda_da_janela(D("2030-03-17")) == D("2029-12-17")
    assert p.primeira_segunda_da_janela(D("2030-03-18")) == D("2029-12-24")


def test_lista_de_semanas_fechadas_12_itens_mais_recente_primeiro():
    lista = p.periodos_fechados("semana", D("2030-03-15"))
    assert len(lista) == 12
    assert lista[0].inicio == D("2030-03-04") and lista[-1].inicio == D("2029-12-17")
    assert all(a.inicio > b.inicio for a, b in zip(lista, lista[1:]))
    assert all(p.estado_do_periodo("semana", x.inicio, D("2030-03-15")) == p.FECHADA for x in lista)


def test_lista_de_quinzenas_so_com_as_duas_semanas_na_janela():
    hoje = D("2030-03-15")
    lista = p.periodos_fechados("quinzena", hoje)
    assert len(lista) == 11
    assert lista[0].inicio == D("2030-02-25") and lista[0].fim == D("2030-03-10")
    assert lista[-1].inicio == D("2029-12-17") and lista[-1].fim == D("2029-12-30")
    assert all(p.estado_do_periodo("quinzena", x.inicio, hoje) == p.FECHADA for x in lista)


def test_quinzenas_sobrepoem_se_pelo_fim_sem_calendario_fixo():
    a, b = p.periodos_fechados("quinzena", D("2030-03-15"))[:2]
    assert a.inicio - b.inicio == timedelta(days=7)


def test_ultimo_periodo_fechado():
    assert p.ultimo_periodo_fechado("semana", D("2030-03-15")) == p.Periodo("semana", D("2030-03-04"))
    assert p.ultimo_periodo_fechado("quinzena", D("2030-03-15")) == p.Periodo("quinzena", D("2030-02-25"))
    # no domingo a semana ainda esta em curso: vale a anterior
    assert p.ultimo_periodo_fechado("semana", D("2030-03-10")).inicio == D("2030-02-25")
    # na segunda, a semana que acabou de fechar
    assert p.ultimo_periodo_fechado("semana", D("2030-03-11")).inicio == D("2030-03-04")


def test_virada_de_ano_quinzena():
    # R05: quinzena 24/12/2029 a 06/01/2030, hoje 07/01/2030
    hoje = D("2030-01-07")
    per = p.Periodo("quinzena", D("2029-12-24"))
    assert p.estado_do_periodo("quinzena", per.inicio, hoje) == p.FECHADA
    assert per.fim == D("2030-01-06")
    assert [(s.segunda, s.domingo) for s in per.semanas] == [(D("2029-12-24"), D("2029-12-30")), (D("2029-12-31"), D("2030-01-06"))]
    assert p.ultimo_periodo_fechado("quinzena", hoje) == per
    assert p.ultimo_periodo_fechado("quinzena", D("2030-01-06")).inicio == D("2029-12-17")


def test_ano_bissexto_e_fim_de_fevereiro():
    # 2028 e bissexto: 28/02 a 05/03 passa por 29/02
    per = p.Periodo("quinzena", D("2028-02-21"))
    assert per.fim == D("2028-03-05")
    assert p.data_no_periodo(D("2028-02-29"), "quinzena", per.inicio)


def test_r04_quinzena_cruza_o_mes_e_cada_dia_cai_na_sua_semana():
    r = next(x for x in DADOS["periodos"] if x["id"] == "R04")
    ini = D(r["inicio"])
    assert p.estado_do_periodo("quinzena", ini, D(r["hoje"])) == p.FECHADA
    dias = [D(a["dia"]) for a in r["atividades"]]
    assert [p.semana_da_data(d, "quinzena", ini) for d in dias] == [1, 1, 1, 1, 2, 2]


def test_r05_dias_de_fora_ficam_de_fora():
    r = next(x for x in DADOS["periodos"] if x["id"] == "R05")
    ini = D(r["inicio"])
    dentro = [p.data_no_periodo(D(a["dia"]), "quinzena", ini) for a in r["atividades"]]
    assert dentro == [False, True, True, True, True, False]


def test_r06_horario_de_verao_usa_o_fuso_de_cada_atividade():
    r = next(x for x in DADOS["periodos"] if x["id"] == "R06")
    ini = D(r["inicio"])
    assert p.estado_do_periodo("semana", ini, D(r["hoje"])) == p.FECHADA
    assert [(s.segunda, s.domingo) for s in p.semanas_do_periodo("semana", ini)] == [(D("2030-03-25"), D("2030-03-31"))]
    # valores do resumos.json: so a 2a e a 3a atividade sao da semana (a 1a e do domingo 24; a 4a, 00:30 de 01/04 com UTC+2)
    dentro = [p.atividade_no_periodo(datetime.fromisoformat(a["inicio_utc"]), a["fuso_min"], "semana", ini) for a in r["atividades"]]
    assert dentro == [False, True, True, False]
    assert sum(dentro) == r["esperado"]["treinos"]


def test_horario_de_verao_mesmo_instante_cai_em_dias_diferentes_conforme_o_fuso():
    ini = D("2030-03-25")
    inst = datetime(2030, 3, 31, 22, 30, tzinfo=timezone.utc)
    assert p.atividade_no_periodo(inst, 60, "semana", ini)  # 23:30 do domingo 31 (fuso antigo, UTC+1)
    assert not p.atividade_no_periodo(inst, 120, "semana", ini)  # 00:30 de 01/04 (UTC+2): ja e a outra semana
    d1 = datetime(2030, 3, 24, 22, 30, tzinfo=timezone.utc)
    assert not p.atividade_no_periodo(d1, 60, "semana", ini)  # 23:30 do domingo 24
    assert p.atividade_no_periodo(d1.replace(hour=23), 60, "semana", ini)  # 00:30 da segunda 25


def test_sem_fuso_usa_sao_paulo_e_ingenuo_e_utc():
    ini = D("2030-03-25")
    # 02:00 UTC de 25/03 = 23:00 de 24/03 em Sao Paulo (UTC-3): ainda a semana anterior
    assert not p.atividade_no_periodo(datetime(2030, 3, 25, 2, 0), None, "semana", ini)
    assert p.atividade_no_periodo(datetime(2030, 3, 25, 3, 0), None, "semana", ini)


@pytest.mark.parametrize("escopo,inicio,hoje,esperado", [
    ("semana", "2030-11-18", "2030-12-14", "Semana de 18/11 a 24/11"),
    ("quinzena", "2030-11-11", "2030-12-14", "Quinzena de 11/11 a 24/11"),
    ("semana", "2029-11-19", "2030-12-14", "Semana de 19/11/29 a 25/11/29"),
    ("quinzena", "2029-12-24", "2030-01-14", "Quinzena de 24/12/29 a 06/01/30"),
    ("quinzena", "2029-12-24", "2030-01-08", "Quinzena de 24/12/29 a 06/01/30"),
    ("semana", "2030-01-07", "2030-01-14", "Semana de 07/01 a 13/01"),
])
def test_periodo_texto(escopo, inicio, hoje, esperado):
    assert p.periodo_texto(escopo, D(inicio), D(hoje)) == esperado
    assert p.alvo_texto(escopo, D(inicio), D(hoje)) == esperado


def test_comprimento_das_frases_prontas():
    # pior caso: quinzena com ano nas duas datas. A tela mostra numa linha so; teto de 31 caracteres (o do api.md).
    pior = p.periodo_texto("quinzena", D("2029-12-24"), D("2031-06-01"))
    assert pior == "Quinzena de 24/12/29 a 06/01/30"
    textos = [p.periodo_texto(e, x.inicio, D("2031-06-01")) for e in p.ESCOPOS for x in p.periodos_fechados(e, D("2030-03-15"))]
    assert max(len(t) for t in textos) <= 31
    assert len(pior) <= 31
    assert len(p.periodo_texto("semana", D("2030-11-18"), D("2030-12-14"))) <= 30


def test_periodo_texto_nao_tem_data_no_formato_iso_nem_dia_da_semana():
    t = p.periodo_texto("semana", D("2030-03-04"), D("2030-03-15"))
    assert "2030" not in t and "-" not in t


def test_validar_periodo_codigos():
    hoje = D("2030-03-15")
    assert p.validar_periodo("semana", D("2030-03-04"), hoje) == p.Periodo("semana", D("2030-03-04"))
    for escopo, ini in [("semana", "2030-03-05"), ("semana", "2030-03-11"), ("quinzena", "2030-03-04"), ("semana", "2029-12-10")]:
        with pytest.raises(p.ErroDePeriodo) as e:
            p.validar_periodo(escopo, D(ini), hoje)
        assert e.value.tipo == "periodo_invalido"
        det = e.value.detalhe()
        assert det[0]["type"] == "periodo_invalido" and ini not in det[0]["msg"]
    # fora da janela passa so quando a rota deixa (texto do professor ja guardado); em curso e fora da segunda nunca
    assert p.validar_periodo("semana", D("2029-12-10"), hoje, permitir_fora_da_janela=True).inicio == D("2029-12-10")
    for escopo, ini in [("semana", "2030-03-05"), ("semana", "2030-03-11")]:
        with pytest.raises(p.ErroDePeriodo):
            p.validar_periodo(escopo, D(ini), hoje, permitir_fora_da_janela=True)


@pytest.mark.parametrize("escopo,atividade,inicio,ok", [
    ("treino", 7, None, True),
    ("semana", None, D("2030-03-04"), True),
    ("quinzena", None, D("2030-03-04"), True),
    ("treino", None, None, False),
    ("treino", 7, D("2030-03-04"), False),
    ("semana", None, None, False),
    ("semana", 7, D("2030-03-04"), False),
    (None, None, None, False),
    ("mes", None, D("2030-03-04"), False),
])
def test_alvo_invalido(escopo, atividade, inicio, ok):
    if ok:
        p.validar_alvo(escopo, atividade, inicio)
    else:
        with pytest.raises(p.ErroDePeriodo) as e:
            p.validar_alvo(escopo, atividade, inicio)
        assert e.value.tipo == "alvo_invalido"


def test_modulo_nao_le_o_relogio():
    fonte = Path(p.__file__).read_text(encoding="utf-8")
    assert "now(" not in fonte and "today(" not in fonte


def test_treino_e_escopo_desconhecido_nao_dao_500():
    hoje = D("2030-03-15")
    for escopo in ("treino", "mes", ""):
        assert p.periodos_fechados(escopo, hoje) == []
        assert p.ultimo_periodo_fechado(escopo, hoje) is None
        with pytest.raises(p.ErroDePeriodo) as e:
            p.estado_do_periodo(escopo, D("2030-03-04"), hoje)
        assert e.value.tipo == "alvo_invalido"
        with pytest.raises(p.ErroDePeriodo):
            p.validar_periodo(escopo, D("2030-03-04"), hoje)
