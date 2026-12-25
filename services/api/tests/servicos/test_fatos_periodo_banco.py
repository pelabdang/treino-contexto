"""Pacote de período montado do BANCO (issue #818, P1.6; ADR 0019, item 6): o banco sintético reproduz R01 a R08 das fixtures
`resumos.json` e o pacote sai igual ao da função pura com a entrada da fixture. Tudo sintético; a observação do check-in, o sono, a VFC
e a FC de repouso são marcadores que nunca podem aparecer no pacote.

Forma: as fixtures trazem CTL, ATL e TSB como ENTRADA; do banco eles saem da `serie_carga@2`. Por isso a forma é conferida à parte, contra a
série calculada de forma independente; o resto do pacote é comparado inteiro. Fonte: regra própria do projeto, sem artigo.
Nota: docs/metricas/fatos-periodo.md.
"""

import importlib.util
import json
import re
import sys
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path

import pytest
from app.db.models import (
    Assessoria,
    Atividade,
    Atleta,
    CargaAtividade,
    CheckinTreino,
    Professor,
    RecuperacaoDia,
    SemanaPadrao,
    SemanaPadraoItem,
    VinculoProfessorAtleta,
)
from app.explicacao import fatos_periodo as fp
from app.metricas import carga as cg
from app.metricas.serie_carga import AtividadeCarga, calcular_serie
from app.servicos import fatos_periodo_banco as fb
from app.servicos import periodo as per
from app.servicos.carga_textos import numero_texto, tsb_texto
from app.servicos.consentimento import TERMO_VIGENTE
from app.servicos.fuso import data_local
from app.servicos.linha_base_leitura import linha_base_da_atividade
from sqlalchemy import event, select

_spec = importlib.util.spec_from_file_location(
    "oraculo_feedback_818", Path(__file__).parents[1] / "explicacao" / "oraculo_feedback.py")
O = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = O
_spec.loader.exec_module(O)

RE = O.carregar("resumos")
PERIODOS = {p["id"]: p for p in RE["periodos"]}
TEXTOS = {t["periodo"]: t for t in RE["textos"]}
AGORA = datetime(2030, 4, 20, 12, 0, tzinfo=UTC)
MARCADOR = "MARCADOR-OBSERVACAO-SINTETICO"
MARCADOR_NOME = "MARCADOR-NOME-SINTETICO"
MARCADOR_ARQUIVO = "MARCADOR-ARQUIVO-SINTETICO"
SEM_NOITES = {"estado": "sem_dado", "medidas": []}
FORMA_ESPERADA = {"R01": "poucos_dias", "R02": "ok", "R03": "sem_serie", "R04": "poucos_dias", "R05": "poucos_dias",
                  "R06": "poucos_dias", "R07": "poucos_dias", "R08": "poucos_dias"}


# ------------------------------------------------------------------ semeadura
def _atleta(session, nome="Atleta Ficticio"):
    a = Atleta(nome=nome)
    session.add(a)
    session.flush()
    return a


def _vigencias(session, atleta, vigencias):
    for v in vigencias:
        sp = SemanaPadrao(atleta_id=atleta.id, vigente_desde=date.fromisoformat(v["vigente_desde"]), definido_por="professor")
        session.add(sp)
        session.flush()
        for dia, tipo in enumerate(v["tipos"], start=1):
            session.add(SemanaPadraoItem(semana_padrao_id=sp.id, dia_semana=dia, modalidade="corrida", tipo_treino=tipo))
    session.flush()


def _carga(session, atividade, valor, versao=cg.VERSAO):
    if valor is None:
        session.add(CargaAtividade(atividade_id=atividade.id, estado="sem_carga", motivo="sem_fc", granularidade="atividade",
                                   entrada="x", versao=versao, calculado_em=AGORA))
    else:
        session.add(CargaAtividade(atividade_id=atividade.id, estado="calculada", carga=valor, metodo="rtss", cobertura_pct=100.0,
                                   granularidade="atividade", entrada="x", versao=versao, calculado_em=AGORA))


def _checkin(session, atividade, pse, atalhos, texto=MARCADOR):
    marcados = {a: a in atalhos for a in fp.ATALHOS}
    session.add(CheckinTreino(atividade_id=atividade.id, pse=pse, sensacao=3, nada_a_relatar=False, texto=texto, versao="checkin@1",
                              registrado_em=AGORA, atualizado_em=AGORA, **marcados))


def _atividade(session, atleta, n, inicio, fuso_min, modalidade="corrida", tipo="leve", minutos=30, metros=5000.0, fc=140.0, carga=None,
               pse=None, atalhos=(), subtipo=None, linha_carga=True, versao_carga=cg.VERSAO, **kw):
    a = Atividade(atleta_id=atleta.id, fonte="t", fonte_id=str(n), modalidade=modalidade, subtipo=subtipo, inicio=inicio, fuso_min=fuso_min,
                  duracao_s=minutos * 60.0, distancia_m=metros, fc_media=fc, tipo_treino=tipo, **kw)
    session.add(a)
    session.flush()
    if subtipo not in cg.SUBTIPOS_IGNORADOS and linha_carga:
        _carga(session, a, carga, versao_carga)
    if pse is not None:
        _checkin(session, a, pse, atalhos)
    return a


def _inicio_do_caso(a):
    if "dia" in a:
        return datetime.combine(date.fromisoformat(a["dia"]), time(12, 0), tzinfo=UTC), -180  # 09h locais: a data local é a da fixture
    return datetime.fromisoformat(a["inicio_utc"]), a["fuso_min"]


def _semear_caso(session, caso, atleta=None, prefixo="c"):
    """Semeia o caso da fixture: as atividades, a carga e os check-ins (com a observação marcada). Se o caso traz métricas (R02), 8 treinos leves
    de histórico (pace 340 s/km, FC 140, 48 pontos/h) para a linha de base sair do `aprendendo`."""
    atleta = atleta or _atleta(session)
    _vigencias(session, atleta, RE["vigencias"][caso["vigencias"]])
    historico = []
    if any("metricas" in a for a in caso["atividades"]):
        for k in range(8):
            historico.append(_atividade(session, atleta, f"{prefixo}h{k}", datetime(2030, 1, 2, 12, tzinfo=UTC) + timedelta(days=6 * k), -180,
                                        minutos=34, metros=6000.0, carga=48 * 34 / 60))
    atividades = []
    for n, a in enumerate(caso["atividades"]):
        inicio, fuso = _inicio_do_caso(a)
        pse = None if a["atalhos"] is None else a["ua"] // a["min"] if a["ua"] is not None else 5
        atividades.append(_atividade(session, atleta, f"{prefixo}{n}", inicio, fuso, modalidade=a["modalidade"], tipo=a["tipo"],
                                     minutos=a["min"], metros=float(a["m"]), carga=a["carga"], pse=pse, atalhos=a["atalhos"] or ()))
    session.commit()
    return atleta, historico, atividades


def _pacote(session, atleta, caso, **kw):
    return fb.fatos_do_periodo(session, atleta.id, caso["escopo"], date.fromisoformat(caso["inicio"]), **kw)


def _esperado_da_fixture(caso):
    """O pacote da função pura com a entrada escrita na fixture (como a #841 testa)."""
    escopo, inicio = caso["escopo"], date.fromisoformat(caso["inicio"])
    treinos = []
    for a in caso["atividades"]:
        semana = per.semana_da_data(O.dia_local(a), escopo, inicio)
        if semana is None:
            continue
        treinos.append(fp.TreinoDoPeriodo(
            semana=semana, modalidade=a["modalidade"], duracao_s=a["min"] * 60, distancia_m=a["m"], tipo=a["tipo"], carga=a["carga"],
            carga_pse=a["ua"], atalhos=a["atalhos"], medidas=[fp.MedidaNormal(e, d) for _, e, d in a.get("metricas", [])]))
    planos = []
    for s in per.semanas_do_periodo(escopo, inicio):
        validas = [v for v in RE["vigencias"][caso["vigencias"]] if date.fromisoformat(v["vigente_desde"]) <= s.segunda]
        planos.append(max(validas, key=lambda v: v["vigente_desde"])["tipos"] if validas else None)
    forma = None
    if "forma" in caso:
        f = caso["forma"]
        dia = lambda x: fp.DiaDaForma(x["ctl"], x["atl"], x["tsb"])  # noqa: E731
        forma = fp.FormaDoPeriodo(f["estado"], dia(f["domingo"]) if "domingo" in f else None, dia(f["anterior"]) if "anterior" in f else None)
    return fp.fatos_periodo(fp.EntradaDoPeriodo(escopo, treinos, planos, forma))


def _consultas(session, funcao):
    """Os comandos SQL que `funcao` manda ao banco."""
    comandos = []
    engine = session.get_bind()
    grava = lambda conn, cursor, statement, *a: comandos.append(statement)  # noqa: E731
    event.listen(engine, "before_cursor_execute", grava)
    try:
        resultado = funcao()
    finally:
        event.remove(engine, "before_cursor_execute", grava)
    return comandos, resultado


# ------------------------------------------------------------------ R01 a R08
@pytest.mark.parametrize("ident", sorted(PERIODOS))
def test_banco_reproduz_o_pacote_das_fixtures(session, ident):
    caso = PERIODOS[ident]
    atleta, _, _ = _semear_caso(session, caso)
    do_banco, esperado = _pacote(session, atleta, caso), _esperado_da_fixture(caso)
    assert do_banco["forma"]["versao"] == "serie_carga@2" and do_banco["forma"]["estado"] == FORMA_ESPERADA[ident]
    # `normal`: a fixture traz as métricas como ENTRADA; do banco vêm da `linha_base@4` real (conferida à parte em `test_normal_do_banco`).
    # Sem histórico no banco (todos menos R02) ainda é tudo `aprendendo`; em R02, o histórico semeado dá `dentro`.
    if "metricas" not in json.dumps(caso):
        assert esperado["normal"] == []
        assert all(n["dentro"] == n["fora"] == 0 and n["aprendendo"] > 0 for n in do_banco["normal"])
    else:
        assert [(n["tipo"], n["dentro"], n["fora"], n["aprendendo"]) for n in do_banco["normal"]] == [("leve", 6, 0, 0), ("longo", 0, 0, 3)]
    do_banco["normal"] = esperado["normal"]
    assert do_banco.pop("recuperacao") == SEM_NOITES  # sem noite no banco: o bloco existe e so diz `sem_dado` (fixtures sem recuperacao)
    if ident in ("R03", "R04", "R07"):
        assert do_banco["forma"] == esperado["forma"]  # a forma da fixture é sem número: igual também
    do_banco["forma"] = esperado["forma"]  # os números da forma (`ok`) são conferidos em `test_forma_do_banco_bate_com_a_serie`
    assert do_banco == esperado


@pytest.mark.parametrize("ident", sorted(TEXTOS))
def test_pacote_do_banco_igual_ao_das_fixtures_de_texto(session, ident):
    """O pacote que as fixtures de texto usam (TP02, TP03, TP04, TP07, TP08) é o que o banco produz, fora a forma e o `normal` (acima)."""
    caso = PERIODOS[ident]
    atleta, _, _ = _semear_caso(session, caso)
    do_banco, da_fixture = _pacote(session, atleta, caso), TEXTOS[ident]["pacote"]
    fora = ("forma", "normal", "recuperacao")
    assert {k: v for k, v in do_banco.items() if k not in fora} == {k: v for k, v in da_fixture.items() if k not in fora}


def _cenario_normal(session):
    """Histórico de 8 leves a 240 s/km (o piso do desvio do pace é 3%: 7,2 s/km), mais 3 treinos no período de 18/02/2030: um leve a 240, um
    leve a 260 (20 s/km mais lento: z = 2,8, fora) e um longo sem histórico (aprendendo)."""
    atleta = _atleta(session)
    for k in range(8):
        _atividade(session, atleta, f"h{k}", datetime(2030, 1, 2, 12, tzinfo=UTC) + timedelta(days=6 * k), -180, minutos=24, metros=6000.0, carga=20.0)
    _atividade(session, atleta, "dentro", datetime(2030, 2, 18, 12, tzinfo=UTC), -180, minutos=24, metros=6000.0, carga=20.0)
    _atividade(session, atleta, "fora", datetime(2030, 2, 21, 12, tzinfo=UTC), -180, minutos=26, metros=6000.0, carga=21.7)
    _atividade(session, atleta, "longo", datetime(2030, 2, 23, 12, tzinfo=UTC), -180, tipo="longo", minutos=80, metros=13000.0, carga=70.0)
    session.commit()
    return atleta


def test_normal_do_banco(session):
    """`leve`: 2 treinos x 3 métricas = 5 dentro e 1 fora ("20 s/km mais lento"); `longo`: 3 aprendendo; a ordem é a dos treinos (leve primeiro)."""
    atleta = _cenario_normal(session)
    p = fb.fatos_do_periodo(session, atleta.id, "semana", date(2030, 2, 18))
    assert p["normal"] == [{"tipo": "leve", "dentro": 5, "fora": 1, "aprendendo": 0, "fora_textos": ["20 s/km mais lento"]},
                           {"tipo": "longo", "dentro": 0, "fora": 0, "aprendendo": 3, "fora_textos": []}]


def test_diferenca_do_normal_igual_a_da_linha_de_base_da_tela(session):
    """A `diferenca_texto` do pacote é a mesma que a tela de treino mostra (`linha_base_da_atividade`)."""
    atleta = _cenario_normal(session)
    atividades = session.scalars(select(Atividade).where(Atividade.fonte_id.in_(["dentro", "fora", "longo"]))).all()
    da_tela = [m.diferenca_texto for a in atividades for m in linha_base_da_atividade(session, a).metricas if m.estado == "fora"]
    assert da_tela == ["20 s/km mais lento"]
    assert fb.fatos_do_periodo(session, atleta.id, "semana", date(2030, 2, 18))["normal"][0]["fora_textos"] == da_tela


def test_forma_do_banco_bate_com_a_serie(session):
    """R02: a forma sai da `serie_carga@2` do banco no domingo (24/02/2030) e no domingo anterior (17/02/2030), com a conta feita aqui à parte."""
    caso = PERIODOS["R02"]
    atleta, historico, atividades = _semear_caso(session, caso)
    entradas = [AtividadeCarga(data_local(a.inicio, a.fuso_min), a.carga.carga if a.carga.estado == "calculada" else None,
                               None if a.carga.estado == "calculada" else a.carga.motivo) for a in historico + atividades]
    serie = {d.dia: d for d in calcular_serie(entradas, ate=date(2030, 2, 24)).dias}
    dom, ant = serie[date(2030, 2, 24)], serie[date(2030, 2, 17)]
    assert not dom.aprendendo and not ant.aprendendo
    f = _pacote(session, atleta, caso)["forma"]
    assert f == {"versao": "serie_carga@2", "estado": "ok", "ctl_texto": numero_texto(dom.ctl), "atl_texto": numero_texto(dom.atl),
                 "tsb_texto": tsb_texto(dom.tsb), "diferenca_ctl_texto": fp.diferenca_texto(dom.ctl, ant.ctl),
                 "diferenca_atl_texto": fp.diferenca_texto(dom.atl, ant.atl), "diferenca_tsb_texto": fp.diferenca_texto(dom.tsb, ant.tsb)}


# ------------------------------------------------------------------ forma: estados e domingos
def _periodo_com_serie(session, primeiro_dia_com_carga, escopo="semana", inicio=date(2030, 3, 4)):
    atleta = _atleta(session)
    _atividade(session, atleta, "antigo", datetime.combine(primeiro_dia_com_carga, time(12), tzinfo=UTC), -180, carga=40.0)
    _atividade(session, atleta, "dentro", datetime.combine(inicio + timedelta(days=2), time(12), tzinfo=UTC), -180, carga=60.0)
    session.commit()
    return atleta, fb.fatos_do_periodo(session, atleta.id, escopo, inicio)["forma"]


def test_forma_poucos_dias_no_domingo_aprendendo(session):
    _, f = _periodo_com_serie(session, date(2030, 3, 10) - timedelta(days=41))
    assert f == {"versao": "serie_carga@2", "estado": "poucos_dias"}


def test_forma_ok_sem_domingo_anterior_quando_o_anterior_ainda_aprendia(session):
    """O domingo é o 43º dia da série (já não aprende) e o domingo anterior é o 36º (aprendia): os números do domingo saem, a diferença é `null`."""
    _, f = _periodo_com_serie(session, date(2030, 3, 10) - timedelta(days=42))
    assert f["estado"] == "ok" and f["ctl_texto"] and f["tsb_texto"]
    assert f["diferenca_ctl_texto"] is f["diferenca_atl_texto"] is f["diferenca_tsb_texto"] is None


def test_forma_quinzena_compara_com_o_domingo_antes_do_periodo(session):
    atleta, f = _periodo_com_serie(session, date(2030, 3, 4) - timedelta(days=90), "quinzena")
    entradas = [AtividadeCarga(date(2030, 3, 4) - timedelta(days=90), 40.0), AtividadeCarga(date(2030, 3, 6), 60.0)]
    serie = {d.dia: d for d in calcular_serie(entradas, ate=date(2030, 3, 17)).dias}
    dom, ant = serie[date(2030, 3, 17)], serie[date(2030, 3, 3)]  # domingo da semana 2 e o domingo anterior à quinzena
    assert f["ctl_texto"] == numero_texto(dom.ctl) and f["diferenca_ctl_texto"] == fp.diferenca_texto(dom.ctl, ant.ctl)
    assert f["diferenca_atl_texto"] == fp.diferenca_texto(dom.atl, ant.atl)


def test_forma_sem_serie_quando_a_carga_so_comeca_depois_do_domingo(session):
    atleta = _atleta(session)
    _atividade(session, atleta, "a", datetime(2030, 3, 6, 12, tzinfo=UTC), -180, carga=None)  # no período, sem carga
    _atividade(session, atleta, "b", datetime(2030, 4, 2, 12, tzinfo=UTC), -180, carga=30.0)  # a série só começa depois
    session.commit()
    assert fb.fatos_do_periodo(session, atleta.id, "semana", date(2030, 3, 4))["forma"] == {"versao": "serie_carga@2", "estado": "sem_serie"}


def test_forma_nao_depende_do_relogio(session):
    """O fim da série é o domingo do período, não o "hoje": o pacote de um período antigo não muda com o dia em que é lido."""
    caso = PERIODOS["R02"]
    atleta, _, _ = _semear_caso(session, caso)
    antes = _pacote(session, atleta, caso)
    _atividade(session, atleta, "depois", datetime(2030, 3, 20, 12, tzinfo=UTC), -180, carga=80.0)  # treino posterior não muda o domingo
    session.commit()
    assert _pacote(session, atleta, caso) == antes


# ------------------------------------------------------------------ período, semana 1 e 2, fuso
def test_sem_treino_no_periodo(session):
    atleta = _atleta(session)
    _atividade(session, atleta, "fora", datetime(2030, 3, 12, 12, tzinfo=UTC), -180, carga=30.0)  # na semana seguinte
    session.commit()
    assert fb.fatos_do_periodo(session, atleta.id, "semana", date(2030, 3, 4)) is None
    assert fb.tem_treino_no_periodo(session, atleta.id, "semana", date(2030, 3, 4)) is False
    assert fb.tem_treino_no_periodo(session, atleta.id, "semana", date(2030, 3, 11)) is True
    assert fb.entrada_do_periodo(session, atleta.id, "semana", date(2030, 3, 4)).treinos == []
    assert fb.tem_treino_no_periodo(session, atleta.id, "quinzena", date(2030, 3, 4)) is True  # a semana 2 tem treino


def test_pai_e_troca_do_multiesporte_nao_sao_treino(session):
    atleta = _atleta(session)
    for n, subtipo in enumerate(("multiesporte_pai", "troca")):
        _atividade(session, atleta, f"m{n}", datetime(2030, 3, 6, 12, tzinfo=UTC), -180, subtipo=subtipo)
    session.commit()
    assert fb.tem_treino_no_periodo(session, atleta.id, "semana", date(2030, 3, 4)) is False
    assert fb.fatos_do_periodo(session, atleta.id, "semana", date(2030, 3, 4)) is None
    _atividade(session, atleta, "parte", datetime(2030, 3, 6, 13, tzinfo=UTC), -180, subtipo="multiesporte_parte")
    session.commit()
    assert fb.fatos_do_periodo(session, atleta.id, "semana", date(2030, 3, 4))["periodo"]["treinos"] == 1


def test_semana_1_e_2_da_quinzena_na_fronteira_do_domingo_para_a_segunda(session):
    """Domingo 10/03 23:30 locais é da semana 1; segunda 11/03 00:30 locais é da semana 2 (a data local, não a UTC)."""
    atleta = _atleta(session)
    _atividade(session, atleta, "dom", datetime(2030, 3, 11, 2, 30, tzinfo=UTC), -180, carga=10.0)  # 10/03 23:30 em UTC-3
    _atividade(session, atleta, "seg", datetime(2030, 3, 11, 3, 30, tzinfo=UTC), -180, carga=20.0)  # 11/03 00:30 em UTC-3
    session.commit()
    e = fb.entrada_do_periodo(session, atleta.id, "quinzena", date(2030, 3, 4))
    assert [(t.semana, t.carga) for t in e.treinos] == [(1, 10.0), (2, 20.0)]
    carga = fb.fatos_do_periodo(session, atleta.id, "quinzena", date(2030, 3, 4))["carga"]["semanas"]
    assert [(s["semana"], s["carga_texto"]) for s in carga] == [(1, "10,0 pontos"), (2, "20,0 pontos")]


def test_fuso_proprio_de_cada_atividade_e_horario_de_verao(session):
    """R06: a data local usa o `fuso_min` de cada atividade (UTC+1 antes de 31/03/2030, UTC+2 depois): só 2 treinos entram na semana."""
    caso = PERIODOS["R06"]
    atleta, _, atividades = _semear_caso(session, caso)
    e = fb.entrada_do_periodo(session, atleta.id, "semana", date(2030, 3, 25))
    assert sorted(t.atividade.fonte_id for t in fb._atividades_do_periodo(session, atleta.id, "semana", date(2030, 3, 25))) == ["c1", "c2"]
    assert len(e.treinos) == 2


def test_atividade_sem_fuso_usa_sao_paulo(session):
    """Sem `fuso_min`, vale America/Sao_Paulo (ADR 0003): 11/03 02:30 UTC é 10/03 23:30 local, ainda na semana de 04/03."""
    atleta = _atleta(session)
    _atividade(session, atleta, "a", datetime(2030, 3, 11, 2, 30, tzinfo=UTC), None, carga=10.0)
    session.commit()
    assert fb.tem_treino_no_periodo(session, atleta.id, "semana", date(2030, 3, 4)) is True
    assert fb.tem_treino_no_periodo(session, atleta.id, "semana", date(2030, 3, 11)) is False


def test_vigencia_que_muda_no_meio_da_quinzena(session):
    """R04: a vigência de 27/02 (quarta) vale só a partir da segunda seguinte; a semana 1 usa a de 01/02, a semana 2 a de 27/02."""
    atleta, _, _ = _semear_caso(session, PERIODOS["R04"])
    e = fb.entrada_do_periodo(session, atleta.id, "quinzena", date(2030, 2, 25))
    assert e.semana_padrao == [["leve", "intervalado"], ["leve", "intervalado", "longo"]]


def test_semana_padrao_sem_vigencia_ou_sem_tipo_e_none(session):
    atleta = _atleta(session)
    _atividade(session, atleta, "a", datetime(2030, 3, 6, 12, tzinfo=UTC), -180)
    sp = SemanaPadrao(atleta_id=atleta.id, vigente_desde=date(2030, 3, 4), definido_por="professor")
    session.add(sp)
    session.flush()
    session.add(SemanaPadraoItem(semana_padrao_id=sp.id, dia_semana=2, modalidade="natacao", tipo_treino=None))  # dia previsto sem tipo
    session.commit()
    assert fb.entrada_do_periodo(session, atleta.id, "semana", date(2030, 3, 4)).semana_padrao == [None]
    assert fb.entrada_do_periodo(session, atleta.id, "semana", date(2030, 2, 25)).semana_padrao == [None]  # antes de qualquer vigência


def test_semana_padrao_vale_pela_segunda_e_na_ordem_dos_dias(session):
    atleta = _atleta(session)
    _atividade(session, atleta, "a", datetime(2030, 3, 6, 12, tzinfo=UTC), -180)
    sp = SemanaPadrao(atleta_id=atleta.id, vigente_desde=date(2030, 3, 4), definido_por="professor")  # vigente desde a própria segunda
    session.add(sp)
    session.flush()
    for dia, tipo in ((5, "longo"), (2, "leve"), (3, "leve")):
        session.add(SemanaPadraoItem(semana_padrao_id=sp.id, dia_semana=dia, modalidade="corrida", tipo_treino=tipo))
    session.commit()
    assert fb.entrada_do_periodo(session, atleta.id, "semana", date(2030, 3, 4)).semana_padrao == [["leve", "leve", "longo"]]


# ------------------------------------------------------------------ carga e check-in
def test_treino_sem_carga_e_ausencia_nao_e_zero(session):
    """Sem linha, linha `sem_carga` e linha de versão antiga: `carga = None`. Nunca zero; o contador `treinos_sem_carga` conta os três."""
    atleta = _atleta(session)
    _atividade(session, atleta, "a", datetime(2030, 3, 5, 12, tzinfo=UTC), -180, linha_carga=False)
    _atividade(session, atleta, "b", datetime(2030, 3, 6, 12, tzinfo=UTC), -180, carga=None)
    _atividade(session, atleta, "c", datetime(2030, 3, 7, 12, tzinfo=UTC), -180, carga=99.0, pse=4, versao_carga="carga@1")
    session.commit()
    e = fb.entrada_do_periodo(session, atleta.id, "semana", date(2030, 3, 4))
    assert [t.carga for t in e.treinos] == [None, None, None]
    assert fp.fatos_periodo(e)["carga"] == {"carga_texto": None, "carga_pse_texto": "120 UA", "treinos_sem_carga": 3}


def test_carga_pse_so_com_check_in_e_zero_medido_e_zero(session):
    atleta = _atleta(session)
    _atividade(session, atleta, "a", datetime(2030, 3, 5, 12, tzinfo=UTC), -180, minutos=30, carga=10.0)  # sem check-in
    _atividade(session, atleta, "b", datetime(2030, 3, 6, 12, tzinfo=UTC), -180, minutos=30, carga=10.0, pse=0)  # PSE 0 medida
    _atividade(session, atleta, "c", datetime(2030, 3, 7, 12, tzinfo=UTC), -180, minutos=0, carga=None, pse=5)  # sem duração
    session.commit()
    e = fb.entrada_do_periodo(session, atleta.id, "semana", date(2030, 3, 4))
    assert [t.carga_pse for t in e.treinos] == [None, 0.0, None]
    assert fp.fatos_periodo(e)["carga"]["carga_pse_texto"] == "0 UA"


def test_checkins_com_e_sem_e_atalhos(session):
    atleta = _atleta(session)
    _atividade(session, atleta, "a", datetime(2030, 3, 5, 12, tzinfo=UTC), -180, pse=6, atalhos=("dor", "calor"))
    _atividade(session, atleta, "b", datetime(2030, 3, 6, 12, tzinfo=UTC), -180)  # sem check-in
    _atividade(session, atleta, "c", datetime(2030, 3, 7, 12, tzinfo=UTC), -180, pse=3, atalhos=())  # com check-in, sem atalho
    session.commit()
    e = fb.entrada_do_periodo(session, atleta.id, "semana", date(2030, 3, 4))
    assert [t.atalhos for t in e.treinos] == [["dor", "calor"], None, []]
    assert fp.fatos_periodo(e)["checkins"] == {"com": 2, "sem": 1, "atalhos": {"calor": 1, "dor": 1}}


# ------------------------------------------------------------------ o que nunca entra
def _cenario_sensivel(session, caso, com_dados_sensiveis):
    atleta = _atleta(session, MARCADOR_NOME if com_dados_sensiveis else "Atleta Ficticio")
    _semear_caso(session, caso, atleta, prefixo="s" if com_dados_sensiveis else "n")
    if com_dados_sensiveis:
        for a in session.scalars(select(Atividade).where(Atividade.atleta_id == atleta.id)):
            a.arquivo_bruto = f"/dados/{MARCADOR_ARQUIVO}/{a.id}.fit"
        for k in range(60):  # sono, VFC e FC de repouso em todas as noites, do período e de antes
            session.add(RecuperacaoDia(atleta_id=atleta.id, origem="garmin_connect", noite=date.fromisoformat(caso["inicio"]) - timedelta(days=35) + timedelta(days=k), sono_s=23456,
                                       vfc_ms=73.7, fc_repouso_bpm=41, versao_leitura="recuperacao_leitura@1", importado_em=AGORA))
    session.commit()
    return atleta


@pytest.mark.parametrize("ident", ["R01", "R02", "R04", "R05"])
def test_nada_sensivel_chega_ao_pacote(session, ident):
    """Observação, nome, arquivo e as noites cruas: o pacote só muda no bloco `recuperacao`, que leva só estado, `n`, total e `*_texto`; o JSON não
    traz marcador, valor cru, data nem ID."""
    caso = PERIODOS[ident]
    sem = _pacote(session, _cenario_sensivel(session, caso, False), caso)
    atleta = _cenario_sensivel(session, caso, True)
    assert session.scalar(select(RecuperacaoDia.id).where(RecuperacaoDia.atleta_id == atleta.id).limit(1)) is not None
    assert session.scalar(select(CheckinTreino.id).where(CheckinTreino.texto == MARCADOR).limit(1)) is not None
    com = _pacote(session, atleta, caso)
    assert sem.pop("recuperacao") == SEM_NOITES
    bloco = com.pop("recuperacao")
    assert com == sem  # fora a recuperação, nada muda com os dados sensíveis
    # 60 noites, de 35 dias antes do período em diante: o período tem noites (23456 s = 6 h 31 min, 74 ms, 41 bpm), todas iguais
    assert bloco["estado"] == "ok"
    for m in bloco["medidas"]:
        assert set(m) <= set(fp.CAMPOS_DA_MEDIDA)
    texto = fp.compacto({**com, "recuperacao": bloco})
    for proibido in (MARCADOR, MARCADOR_NOME, MARCADOR_ARQUIVO, "23456", "73,7", "73.7", "fc_repouso_bpm", "vfc_ms", "sono_s", ".fit", "mediana", "desvio"):
        assert proibido not in texto
    assert not re.search(r"\d{4}-\d{2}-\d{2}", texto) and not re.search(r"\d{1,2}/\d{2}(/\d{2,4})?", texto)  # nenhuma data (ISO ou dd/mm)


def test_a_observacao_nem_e_lida_e_a_recuperacao_e_uma_consulta_so(session):
    """Nenhum comando SQL do pacote lê `checkin_treino.texto` ou `sensacao`; a `recuperacao_dia` é lida em UMA consulta (e só dela)."""
    caso = PERIODOS["R01"]
    atleta = _cenario_sensivel(session, caso, True)
    session.expire_all()
    comandos, e = _consultas(session, lambda: fb.entrada_do_periodo(session, atleta.id, "semana", date(2030, 3, 4)))
    juntos = " ".join(comandos).lower()
    assert "checkin_treino" in juntos  # o check-in é lido (PSE e atalhos)...
    assert "checkin_treino.texto" not in juntos and "checkin_treino.sensacao" not in juntos  # ...mas só as colunas que o pacote usa
    assert sum("recuperacao_dia" in c.lower() for c in comandos) == 1
    assert MARCADOR not in repr(e.treinos) and MARCADOR_NOME not in repr(e.treinos)
    assert all(isinstance(t.atalhos, list) or t.atalhos is None for t in e.treinos)


# ------------------------------------------------------------------ outro atleta, outro professor
def test_outro_atleta_nunca_entra(session):
    """O atleta B treina nas mesmas datas, com outros tipos, cargas, check-ins e semana-padrão, e tem histórico no normal: o pacote do A não muda."""
    caso = PERIODOS["R02"]
    a, _, _ = _semear_caso(session, caso)
    sozinho = _pacote(session, a, caso)
    b = _atleta(session, "Outro Atleta Ficticio")
    _vigencias(session, b, [{"vigente_desde": "2029-12-01", "tipos": ["longo", "longo", "longo"]}])
    for k in range(9):
        _atividade(session, b, f"b{k}", datetime(2030, 2, 18, 9, tzinfo=UTC) + timedelta(days=k % 6), -180, modalidade="ciclismo", tipo="longo",
                   minutos=200, metros=80000.0, carga=300.0, pse=9, atalhos=("dor", "cansaco", "calor"))
        _atividade(session, b, f"bl{k}", datetime(2030, 1, 5, 9, tzinfo=UTC) + timedelta(days=k), -180, tipo="leve", minutos=34,
                   metros=6000.0, carga=500.0)  # histórico do B no mesmo tipo do A, com carga muito diferente
    session.commit()
    assert _pacote(session, a, caso) == sozinho
    assert fb.fatos_do_periodo(session, b.id, "semana", date(2030, 2, 18))["periodo"]["por_modalidade"][0]["modalidade"] == "ciclismo"
    assert all(t.atividade.atleta_id == a.id for t in fb._atividades_do_periodo(session, a.id, "semana", date(2030, 2, 18)))


def _professor_com_vinculo(session, atleta, consentido=True, revogado=False, nome="Professor Ficticio"):
    ass = Assessoria(nome="Assessoria Ficticia")
    session.add(ass)
    session.flush()
    prof = Professor(assessoria_id=ass.id, nome=nome)
    session.add(prof)
    session.flush()
    session.add(VinculoProfessorAtleta(
        professor_id=prof.id, atleta_id=atleta.id, consentimento_em=datetime(2030, 1, 1, tzinfo=UTC) if consentido else None,
        termo_versao=TERMO_VIGENTE if consentido else None, consentimento_revogado_em=datetime(2030, 2, 1, tzinfo=UTC) if revogado else None))
    session.flush()
    return prof


def test_atleta_de_outro_professor_nao_entra(session):
    caso = PERIODOS["R01"]
    atleta, _, _ = _semear_caso(session, caso)
    dono = _professor_com_vinculo(session, atleta)
    outro = Professor(assessoria_id=dono.assessoria_id, nome="Outro Professor Ficticio")
    session.add(outro)
    session.commit()
    inicio = date.fromisoformat(caso["inicio"])
    assert fb.fatos_do_periodo(session, atleta.id, "semana", inicio, professor_id=dono.id, agora=AGORA)["periodo"]["treinos"] == 7
    assert fb.fatos_do_periodo(session, atleta.id, "semana", inicio) is not None  # sem professor: o atleta lendo o próprio
    for funcao in (fb.fatos_do_periodo, fb.entrada_do_periodo, fb.tem_treino_no_periodo):
        with pytest.raises(fb.AtletaForaDoAlcance):
            funcao(session, atleta.id, "semana", inicio, professor_id=outro.id, agora=AGORA)


@pytest.mark.parametrize("situacao", [{"consentido": False}, {"revogado": True}])
def test_sem_consentimento_ou_com_consentimento_retirado_nao_entra(session, situacao):
    caso = PERIODOS["R01"]
    atleta, _, _ = _semear_caso(session, caso)
    prof = _professor_com_vinculo(session, atleta, **situacao)
    session.commit()
    with pytest.raises(fb.AtletaForaDoAlcance):
        fb.fatos_do_periodo(session, atleta.id, "semana", date.fromisoformat(caso["inicio"]), professor_id=prof.id, agora=AGORA)


def test_atleta_inexistente_com_professor_e_fora_do_alcance(session):
    ass = Assessoria(nome="Assessoria Ficticia")
    session.add(ass)
    session.flush()
    prof = Professor(assessoria_id=ass.id, nome="Professor Ficticio")
    session.add(prof)
    session.commit()
    with pytest.raises(fb.AtletaForaDoAlcance):
        fb.fatos_do_periodo(session, 9999, "semana", date(2030, 3, 4), professor_id=prof.id, agora=AGORA)


# ------------------------------------------------------------------ contrato da chamada
def test_chave_que_nao_e_segunda_ou_escopo_invalido(session):
    atleta = _atleta(session)
    for chamada in (fb.fatos_do_periodo, fb.entrada_do_periodo, fb.tem_treino_no_periodo):
        with pytest.raises(per.ErroDePeriodo) as e1:
            chamada(session, atleta.id, "semana", date(2030, 3, 5))
        assert e1.value.tipo == per.PERIODO_INVALIDO
        with pytest.raises(per.ErroDePeriodo) as e2:
            chamada(session, atleta.id, "treino", date(2030, 3, 4))
        assert e2.value.tipo == per.ALVO_INVALIDO


def test_o_pacote_cabe_no_teto_e_nao_traz_nada_fora_dos_blocos(session):
    caso = PERIODOS["R01"]
    atleta, _, _ = _semear_caso(session, caso)
    p = _pacote(session, atleta, caso)
    assert fp.cabe(p) and tuple(p) == fp.ORDEM_DAS_CHAVES[:-1]  # com a `recuperacao` (sem noite: `sem_dado`), depois de `checkins`
    assert p["versao"] == fb.VERSAO == "fatos_periodo@2"


# ------------------------------------------------------------------ consultas
def _atividades_extras(session, atleta, n):
    for k in range(n):
        _atividade(session, atleta, f"x{k}", datetime(2030, 3, 4, 9, tzinfo=UTC) + timedelta(days=k % 14, hours=k // 14), -180,
                   tipo=("leve", "longo", "intervalado")[k % 3], pse=4 + k % 3, atalhos=("dor",) if k % 2 else ())
    session.commit()


def test_numero_de_consultas_nao_cresce_com_o_numero_de_treinos(session):
    """Sem N+1: 3 treinos ou 27 (quinzena), o mesmo número de comandos SQL."""
    atleta = _atleta(session)
    _vigencias(session, atleta, RE["vigencias"]["padrao_a"])
    _atividades_extras(session, atleta, 3)
    session.expire_all()
    poucos, _ = _consultas(session, lambda: fb.fatos_do_periodo(session, atleta.id, "quinzena", date(2030, 3, 4)))
    outro = _atleta(session, "Segundo Ficticio")
    _vigencias(session, outro, RE["vigencias"]["padrao_a"])
    _atividades_extras(session, outro, 27)
    session.expire_all()
    muitos, p = _consultas(session, lambda: fb.fatos_do_periodo(session, outro.id, "quinzena", date(2030, 3, 4)))
    assert p["periodo"]["treinos"] == 27
    assert len(muitos) == len(poucos)
    assert len(muitos) <= 16
