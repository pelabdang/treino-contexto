"""`fatos_periodo@1` (issue #816; ADR 0019, item 6; adendo 25 da ADR 0004). Valores esperados escritos à mão nas fixtures
`resumos.json` (`fixtures_feedback_resumos@2`, R01 a R08 e TP02, TP03, TP04, TP07, TP08); aqui a função pura as reproduz.

Fonte: regra própria do projeto, sem artigo. Nota: docs/metricas/fatos-periodo.md.
"""

import copy
import importlib.util
import json
import re
import sys
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest
from app.explicacao import fatos_periodo as fp
from app.llm.limites_feedback import PACOTE_MAX_CARACTERES
from app.servicos import periodo as per
from app.servicos.carga_pse_leitura import duracao_pt
from app.servicos.distancia_texto import distancia_da_atividade


def _oraculo():
    caminho = Path(__file__).parent / "oraculo_feedback.py"
    spec = importlib.util.spec_from_file_location("oraculo_feedback_816", caminho)
    m = importlib.util.module_from_spec(spec)
    sys.modules["oraculo_feedback_816"] = m
    spec.loader.exec_module(m)
    return m


O = _oraculo()
RE = O.carregar("resumos")
PERIODOS = {p["id"]: p for p in RE["periodos"]}
TEXTOS = {t["periodo"]: t for t in RE["textos"]}
ESPERADOS_NA_MAO = ["R01", "R02", "R03", "R04", "R05", "R06"]


def _plano(vigencias: list[dict], segunda: date) -> list[str] | None:
    validas = [v for v in vigencias if date.fromisoformat(v["vigente_desde"]) <= segunda]
    return max(validas, key=lambda v: v["vigente_desde"])["tipos"] if validas else None


def _entrada(caso: dict) -> fp.EntradaDoPeriodo:
    """A entrada a partir da fixture, como a P1.6 vai montá-la: o treino entra pela data local (`periodo.py`) e vira "semana 1" ou "semana 2"."""
    escopo, inicio = caso["escopo"], date.fromisoformat(caso["inicio"])
    treinos = []
    for a in caso["atividades"]:
        semana = per.semana_da_data(O.dia_local(a), escopo, inicio)
        if semana is None:
            continue  # fora do período (R05: 23/12 e 07/01)
        treinos.append(fp.TreinoDoPeriodo(
            semana=semana, modalidade=a["modalidade"], duracao_s=a["min"] * 60, distancia_m=a["m"], tipo=a["tipo"],
            carga=a["carga"], carga_pse=a["ua"], atalhos=a["atalhos"],
            medidas=[fp.MedidaNormal(estado, dif) for _, estado, dif in a.get("metricas", [])]))
    vigencias = RE["vigencias"][caso["vigencias"]]
    planos = [_plano(vigencias, s.segunda) for s in per.semanas_do_periodo(escopo, inicio)]
    forma = None
    if "forma" in caso:
        f = caso["forma"]
        dia = lambda x: fp.DiaDaForma(x["ctl"], x["atl"], x["tsb"])  # noqa: E731
        forma = fp.FormaDoPeriodo(f["estado"], dia(f["domingo"]) if "domingo" in f else None,
                                  dia(f["anterior"]) if "anterior" in f else None)
    return fp.EntradaDoPeriodo(escopo, treinos, planos, forma)


def _semana_padrao_como_fixture(pacote: dict) -> list:
    return [{t["tipo"]: [t["previsto"], t["feito"]] for t in s["tipos"]} if s["estado"] == "ok" else s["estado"]
            for s in pacote["semana_padrao"]]


# ------------------------------------------------------------------ R01 a R08 contra os valores feitos à mão
@pytest.mark.parametrize("ident", sorted(PERIODOS))
def test_pacote_bate_com_os_valores_feitos_a_mao(ident):
    caso = PERIODOS[ident]
    e, p = caso["esperado"], fp.fatos_periodo(_entrada(caso))
    assert p["versao"] == "fatos_periodo@2"
    assert p["periodo"]["escopo"] == caso["escopo"] and p["periodo"]["semanas"] == (2 if caso["escopo"] == "quinzena" else 1)
    assert p["periodo"]["treinos"] == e["treinos"]
    assert p["periodo"]["duracao_texto"] == duracao_pt(e["minutos"])
    por_modalidade = {m["modalidade"]: m for m in p["periodo"]["por_modalidade"]}
    assert set(por_modalidade) == set(e["por_modalidade"])
    for modalidade, soma in e["por_modalidade"].items():
        assert por_modalidade[modalidade]["treinos"] == soma["treinos"]
        assert por_modalidade[modalidade]["duracao_texto"] == duracao_pt(soma["minutos"])
        assert por_modalidade[modalidade]["distancia_texto"] == distancia_da_atividade(modalidade, soma["m"])
    assert _semana_padrao_como_fixture(p) == e["semana_padrao"]
    assert p["carga"] == O.carga_do_pacote(caso["escopo"], e)
    assert {k: p["checkins"][k] for k in ("com", "sem", "atalhos")} == e["checkins"]
    assert p["forma"] == O.forma_do_pacote(caso.get("forma", {"estado": "sem_serie"}))
    normal = {n["tipo"]: {k: n[k] for k in ("dentro", "fora", "aprendendo", "fora_textos")} for n in p["normal"]}
    assert normal == e.get("normal", {})
    assert "tipos_omitidos" not in p


@pytest.mark.parametrize("ident", sorted(TEXTOS))
def test_pacote_igual_ao_das_fixtures_de_texto(ident):
    """O pacote que as fixtures de texto (TP02, TP03, TP04, TP07, TP08) usam é exatamente o que a função devolve."""
    assert fp.fatos_periodo(_entrada(PERIODOS[ident])) == TEXTOS[ident]["pacote"]


def test_distancia_total_so_com_uma_modalidade():
    """R01 mistura corrida, natação e ciclismo: a distância de modalidades diferentes não se soma (`null`); cada uma sai por modalidade."""
    p = fp.fatos_periodo(_entrada(PERIODOS["R01"]))
    assert p["periodo"]["distancia_texto"] is None
    assert {m["modalidade"]: m["distancia_texto"] for m in p["periodo"]["por_modalidade"]} == {
        "corrida": "44,00 km", "ciclismo": "28,00 km", "natacao": "1.600 m"}
    assert [m["modalidade"] for m in p["periodo"]["por_modalidade"]] == ["corrida", "ciclismo", "natacao"]  # mais treinos primeiro
    assert fp.fatos_periodo(_entrada(PERIODOS["R02"]))["periodo"]["distancia_texto"] == "26,00 km"


# ------------------------------------------------------------------ contas à mão
def test_r01_a_mao():
    """R01: carga 30,0 + 60,0 + 35,5 + 90,0 + 20,5 = 236,0 (2 treinos sem carga: natação e ciclismo); UA 160 + 400 + 200 + 180 + 630 = 1570;
    CTL 42,0 − 40,0 = 2,0 acima; ATL 55,0 − 45,0 = 10,0 acima; TSB −13,0 − (−5,0) = −8,0, 8,0 abaixo."""
    p = fp.fatos_periodo(_entrada(PERIODOS["R01"]))
    assert p["carga"] == {"carga_texto": "236,0 pontos", "carga_pse_texto": "1570 UA", "treinos_sem_carga": 2}
    assert p["forma"] == {"versao": "serie_carga@2", "estado": "ok", "ctl_texto": "42,0", "atl_texto": "55,0", "tsb_texto": "−13,0",
                          "diferenca_ctl_texto": "2,0 acima", "diferenca_atl_texto": "10,0 acima", "diferenca_tsb_texto": "8,0 abaixo"}
    assert p["checkins"] == {"com": 5, "sem": 2, "atalhos": {"calor": 1, "cansaco": 2}}
    assert [t["tipo"] for t in p["semana_padrao"][0]["tipos"]] == ["leve", "intervalado", "longo"]
    assert p["semana_padrao"][0]["tipos"][0] == {"tipo": "leve", "previsto": 2, "feito": 3}  # o plano tem 2 "leve" (padrao_a)


def test_r05_so_as_duas_semanas_do_periodo_e_sem_carga_pse():
    """R05: 23/12 e 07/01 ficam fora; a semana 1 (24 a 30/12) tem 20,0 e a semana 2 (31/12 a 06/01), 22,0 + 50,0 + 55,5 = 127,5.
    Nenhum treino do período tem carga pela PSE: `null`, não zero."""
    p = fp.fatos_periodo(_entrada(PERIODOS["R05"]))
    assert p["periodo"]["treinos"] == 4
    assert p["carga"] == {"semanas": [{"semana": 1, "carga_texto": "20,0 pontos", "carga_pse_texto": None},
                                      {"semana": 2, "carga_texto": "127,5 pontos", "carga_pse_texto": None}]}


# ------------------------------------------------------------------ ausência não é zero
def test_ausencia_nao_e_zero():
    base = dict(modalidade="corrida", duracao_s=1800)
    sem_nada = fp.EntradaDoPeriodo("semana", [fp.TreinoDoPeriodo(1, **base)], [None])
    p = fp.fatos_periodo(sem_nada)
    assert p["carga"] == {"carga_texto": None, "carga_pse_texto": None, "treinos_sem_carga": 1}
    assert p["periodo"]["distancia_texto"] is None  # sem distância: `null`, nunca "0,00 km"
    com_zero = fp.EntradaDoPeriodo("semana", [fp.TreinoDoPeriodo(1, carga=0.0, carga_pse=0.0, **base)], [None])
    assert fp.fatos_periodo(com_zero)["carga"] == {"carga_texto": "0,0 pontos", "carga_pse_texto": "0 UA"}  # zero medido é zero; sem contador


def test_carga_e_carga_pse_nunca_se_somam():
    t = [fp.TreinoDoPeriodo(1, "corrida", 1800, carga=10.0, carga_pse=100), fp.TreinoDoPeriodo(1, "corrida", 1800, carga=5.5, carga_pse=50)]
    c = fp.fatos_periodo(fp.EntradaDoPeriodo("semana", t, [None]))["carga"]
    assert c == {"carga_texto": "15,5 pontos", "carga_pse_texto": "150 UA"}


# ------------------------------------------------------------------ forma
def _forma(estado, domingo=None, anterior=None):
    t = [fp.TreinoDoPeriodo(1, "corrida", 1800)]
    return fp.fatos_periodo(fp.EntradaDoPeriodo("semana", t, [None], fp.FormaDoPeriodo(estado, domingo, anterior)))["forma"]


def test_numeros_da_forma_so_em_ok_mesmo_com_numeros_na_entrada():
    dia = fp.DiaDaForma(30.0, 28.0, 2.0)
    for estado in ("poucos_dias", "sem_serie"):
        assert _forma(estado, dia, dia) == {"versao": "serie_carga@2", "estado": estado}
    assert fp.fatos_periodo(fp.EntradaDoPeriodo("semana", [fp.TreinoDoPeriodo(1, "corrida", 1800)], [None]))["forma"]["estado"] == "sem_serie"
    with pytest.raises(ValueError):
        _forma("aprendendo")


def test_diferenca_zero_vira_sem_diferenca():
    """CTL 30,0 e 30,0: 0,0; ATL 28,04 e 28,0 arredondam para 28,0 e 28,0: 0,0; TSB +2,0 e +1,5: 0,5 acima."""
    f = _forma("ok", fp.DiaDaForma(30.0, 28.04, 2.0), fp.DiaDaForma(30.0, 28.0, 1.5))
    assert (f["diferenca_ctl_texto"], f["diferenca_atl_texto"], f["diferenca_tsb_texto"]) == ("sem diferença", "sem diferença", "0,5 acima")
    assert fp.diferenca_texto(1.0, 2.0) == "1,0 abaixo" and fp.diferenca_texto(2.0, 1.0) == "1,0 acima"


def test_tsb_com_sinal_e_zero_sem_sinal():
    assert _forma("ok", fp.DiaDaForma(30.0, 30.0, 0.0), fp.DiaDaForma(30.0, 30.0, 0.0))["tsb_texto"] == "0,0"
    assert _forma("ok", fp.DiaDaForma(30.0, 28.0, 2.0), None)["tsb_texto"] == "+2,0"
    assert _forma("ok", fp.DiaDaForma(28.0, 30.0, -2.0), None)["tsb_texto"] == "−2,0"


def test_forma_ok_sem_domingo_anterior_tem_diferenca_null():
    f = _forma("ok", fp.DiaDaForma(30.0, 28.0, 2.0), None)
    assert (f["ctl_texto"], f["diferenca_ctl_texto"], f["diferenca_atl_texto"], f["diferenca_tsb_texto"]) == ("30,0", None, None, None)


# ------------------------------------------------------------------ tipos omitidos e teto
def _com_cinco_tipos(escopo="semana"):
    quantos = {"leve": 4, "intervalado": 3, "longo": 2, "fartlek": 1, "moderado": 1}  # as fixtures: `tipos_omitidos`
    t = [fp.TreinoDoPeriodo(1, "corrida", 1800, distancia_m=5000, tipo=tipo, carga=20.0, carga_pse=100, atalhos=[],
                            medidas=[fp.MedidaNormal("fora", f"{tipo} mais lento"), fp.MedidaNormal("dentro")])
         for tipo, n in quantos.items() for _ in range(n)]
    plano = ["leve", "intervalado", "longo", "fartlek", "moderado"]
    return fp.EntradaDoPeriodo(escopo, t, [plano] * (2 if escopo == "quinzena" else 1))


def test_so_os_tres_tipos_com_mais_treinos_e_tipos_omitidos():
    f = RE["tipos_omitidos"]
    p = fp.fatos_periodo(_com_cinco_tipos())
    assert [n["tipo"] for n in p["normal"]] == f["entram"]  # leve (4), intervalado (3), longo (2)
    assert [t["tipo"] for t in p["semana_padrao"][0]["tipos"]] == ["leve", "intervalado", "longo"]  # na ordem da semana-padrão
    assert p["tipos_omitidos"] == f["tipos_omitidos"] == 2
    assert "fartlek" not in json.dumps(p) and "moderado" not in json.dumps(p)  # nem o nome do que ficou de fora
    assert list(p)[-1] == "tipos_omitidos"
    # os totais do período não perdem o que ficou de fora
    assert p["periodo"]["treinos"] == 11 and p["checkins"]["com"] == 11


def test_tipos_omitidos_conta_tambem_o_previsto_e_nao_feito():
    t = [fp.TreinoDoPeriodo(1, "corrida", 1800, tipo="leve")]
    p = fp.fatos_periodo(fp.EntradaDoPeriodo("semana", t, [["leve", "intervalado", "longo", "tiro"]]))
    assert p["tipos_omitidos"] == 1
    assert [x["tipo"] for x in p["semana_padrao"][0]["tipos"]] == ["leve", "intervalado", "longo"]  # empate em 0 treinos: pelo nome do tipo


def test_sem_tipos_omitidos_a_chave_nao_existe():
    p = fp.fatos_periodo(_entrada(PERIODOS["R02"]))
    assert "tipos_omitidos" not in p


def _o_maior_pacote():
    """Quinzena com 3 modalidades, 3 tipos com 4 medidas cada (3 `fora` por tipo, com o texto mais longo da linha de base), forma `ok` e os 5 atalhos."""
    t = []
    for semana in (1, 2):
        for tipo in ("leve", "intervalado", "longo"):
            t.append(fp.TreinoDoPeriodo(semana, "corrida", 2700, 8000, tipo, 30.0, 180, list(fp.ATALHOS),
                                        [fp.MedidaNormal("fora", "1 min 25 s/km mais lento"), fp.MedidaNormal("fora", "12 bpm mais alta"),
                                         fp.MedidaNormal("fora", "13,5 pontos por hora mais alta"), fp.MedidaNormal("aprendendo")]))
        t.append(fp.TreinoDoPeriodo(semana, "ciclismo", 3600, 28000, None, None, None, None))
        t.append(fp.TreinoDoPeriodo(semana, "natacao", 2400, 1600, None, None, 200, []))
    forma = fp.FormaDoPeriodo("ok", fp.DiaDaForma(142.0, 155.0, -13.0), fp.DiaDaForma(140.0, 145.0, -5.0))
    plano = ["leve", "intervalado", "leve", "longo", "moderado"]
    return fp.fatos_periodo(fp.EntradaDoPeriodo("quinzena", t, [plano, plano], forma))


def test_o_maior_pacote_cabe_no_teto():
    p = _o_maior_pacote()
    assert p["tipos_omitidos"] == 1
    assert fp.tamanho(p) == len(json.dumps(p, ensure_ascii=False, separators=(",", ":")))  # JSON compacto, caracteres
    assert fp.tamanho(p) <= PACOTE_MAX_CARACTERES == 3500 and fp.cabe(p)
    # sobra espaço para o bloco `recuperacao` da meta seguinte (cerca de 500 caracteres, ADR 0019, adendo 3, seção 7)
    assert fp.tamanho(p) + 500 <= PACOTE_MAX_CARACTERES


def test_pacote_que_passa_do_teto_nao_e_cortado():
    """Quem chama decide `pedido_grande_demais`: a função devolve o pacote inteiro e `cabe` diz que não cabe."""
    medidas = [fp.MedidaNormal("fora", f"{i} min 25 s/km mais lento") for i in range(150)]
    t = [fp.TreinoDoPeriodo(1, "corrida", 1800, tipo="leve", medidas=medidas)]
    p = fp.fatos_periodo(fp.EntradaDoPeriodo("semana", t, [None]))
    assert len(p["normal"][0]["fora_textos"]) == 150
    assert fp.tamanho(p) > PACOTE_MAX_CARACTERES and not fp.cabe(p)


# ------------------------------------------------------------------ o que nunca entra
DATA = re.compile(r"\d{4}-\d{2}-\d{2}|\b\d{1,2}/\d{1,2}(/\d{2,4})?\b")  # ISO ou dd/mm
PROIBIDO = re.compile(r"observa|sono_h|sono_horas|vfc|fc_repouso|repouso|recuperacao|hrv|inicio|atividade_id|atleta|nome|latitude|longitude|\.fit", re.I)


def _entrada_com_dados_proibidos():
    """Cada treino e a entrada carregam, além do que a função lê, dado que nunca pode sair: observação, datas, ids, nomes, posição, sono, VFC, FC de repouso."""
    entrada = _entrada(PERIODOS["R01"])
    sujo = []
    for i, t in enumerate(entrada.treinos):
        s = SimpleNamespace(**vars(t))
        s.observacao = "OBSERVACAO-SINTETICA-123"
        s.dia, s.inicio_utc, s.data = "2030-03-04", "2030-03-04T09:00:00+00:00", "04/03"
        s.atividade_id, s.arquivo, s.inicio_lat, s.inicio_lon = 10_000 + i, "treino_ana_modelo.fit", -23.5, -46.6
        s.sono_h, s.vfc_ms, s.fc_repouso_bpm = 6.5, 48, 51
        sujo.append(s)
    e = SimpleNamespace(**vars(entrada))
    e.treinos = sujo
    e.recuperacao = {"sono_h": 6.5, "vfc": 48, "fc_repouso": 51}
    e.atleta_nome, e.professor_nome, e.periodo_inicio = "Ana Modelo", "Carlos Exemplo", "2030-03-04"
    return e


def test_json_do_pacote_nao_tem_data_observacao_nem_recuperacao_mesmo_com_esses_dados_na_entrada():
    p = fp.fatos_periodo(_entrada_com_dados_proibidos())
    bruto = fp.compacto(p)
    assert bruto == fp.compacto(fp.fatos_periodo(_entrada(PERIODOS["R01"])))  # o mesmo pacote de sempre
    assert not DATA.search(bruto), DATA.search(bruto)
    assert "OBSERVACAO-SINTETICA-123" not in bruto
    assert not PROIBIDO.search(bruto), PROIBIDO.search(bruto)
    assert "Ana Modelo" not in bruto and "Carlos" not in bruto and "10000" not in bruto


@pytest.mark.parametrize("ident", sorted(PERIODOS))
def test_nenhum_pacote_tem_data_nem_recuperacao(ident):
    bruto = fp.compacto(fp.fatos_periodo(_entrada(PERIODOS[ident])))
    assert not DATA.search(bruto) and not PROIBIDO.search(bruto)


def test_checkins_so_levam_os_atalhos_conhecidos_e_o_texto_livre_nao_entra():
    t = [fp.TreinoDoPeriodo(1, "corrida", 1800, atalhos=["dor", "OBSERVACAO-SINTETICA", "calor", "dor"]),
         fp.TreinoDoPeriodo(1, "corrida", 1800, atalhos=[]), fp.TreinoDoPeriodo(1, "corrida", 1800)]
    c = fp.fatos_periodo(fp.EntradaDoPeriodo("semana", t, [None]))["checkins"]
    assert c == {"com": 2, "sem": 1, "atalhos": {"calor": 1, "dor": 1}}  # um atalho repetido no mesmo treino conta uma vez


# ------------------------------------------------------------------ ordem das chaves, porta aberta e entrada inválida
def test_ordem_das_chaves_e_a_do_adendo_25():
    assert list(fp.fatos_periodo(_entrada(PERIODOS["R02"]))) == ["versao", "periodo", "semana_padrao", "normal", "carga", "forma", "checkins"]  # sem recuperacao: sem a chave
    assert fp.ORDEM_DAS_CHAVES == ("versao", "periodo", "semana_padrao", "normal", "carga", "forma", "checkins", "recuperacao", "tipos_omitidos")
    assert [nome for nome, _ in fp.BLOCOS] == list(fp.ORDEM_DAS_CHAVES[1:-1])


def test_a_porta_fica_aberta_para_um_bloco_depois_de_checkins(monkeypatch):
    """ADR 0019, adendo 3, seção 7: o bloco novo entra depois de `checkins` sem mudar os blocos existentes."""
    antes = fp.fatos_periodo(_entrada(PERIODOS["R02"]))
    monkeypatch.setattr(fp, "BLOCOS", fp.BLOCOS + (("bloco_novo", lambda ctx: {"estado": "teste"}),))
    depois = fp.fatos_periodo(_entrada(PERIODOS["R02"]))
    assert list(depois) == list(antes) + ["bloco_novo"]
    assert {k: depois[k] for k in antes} == antes


def test_periodo_sem_treino_nao_tem_pacote():
    assert fp.fatos_periodo(fp.EntradaDoPeriodo("semana", [], [None])) is None


def test_entrada_invalida():
    um = [fp.TreinoDoPeriodo(1, "corrida", 1800)]
    with pytest.raises(ValueError):
        fp.fatos_periodo(fp.EntradaDoPeriodo("treino", um, [None]))
    with pytest.raises(ValueError):
        fp.fatos_periodo(fp.EntradaDoPeriodo("quinzena", um, [None]))  # uma semana-padrão por semana
    with pytest.raises(ValueError):
        fp.fatos_periodo(fp.EntradaDoPeriodo("semana", [fp.TreinoDoPeriodo(2, "corrida", 1800)], [None]))


def test_a_funcao_nao_altera_a_entrada():
    entrada = _entrada(PERIODOS["R04"])
    antes = copy.deepcopy(entrada)
    fp.fatos_periodo(entrada)
    assert entrada == antes


def test_funcao_pura_sem_banco_rede_nem_relogio():
    fonte = Path(fp.__file__).read_text(encoding="utf-8")
    assert not re.search(r"^\s*(import|from)\s+(sqlalchemy|httpx|requests|socket|datetime|time|app\.db|app\.llm\.camada)", fonte, re.M)
