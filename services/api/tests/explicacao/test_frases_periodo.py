"""`resumo_periodo.frases` (#817; adendo 25 da ADR 0004, tabela das frases). Frases esperadas escritas à mão para R01 a R07 de `resumos.json`.

Fonte: regra própria do projeto, sem artigo. Nota: docs/metricas/fatos-periodo.md.
"""

import copy
import importlib.util
import re
import sys
from pathlib import Path

import pytest
from app.explicacao import fatos_periodo as fp
from app.explicacao import frases_periodo as fr

AQUI = Path(__file__).parent


def _modulo(nome, caminho):
    spec = importlib.util.spec_from_file_location(nome, caminho)
    m = importlib.util.module_from_spec(spec)
    sys.modules[nome] = m
    spec.loader.exec_module(m)
    return m


T = _modulo("test_fatos_periodo_817", AQUI / "test_fatos_periodo.py")  # reusa a montagem da entrada a partir das fixtures


def _frases(ident):
    return fr.frases_do_periodo(fp.fatos_periodo(T._entrada(T.PERIODOS[ident])))


ESPERADAS = {
    # R01: 355 min = 40+50+40+45+60+90+30; modalidades mistas, sem distância total; leve 3 feitos de 2 previstos (padrao_a tem 2 "leve")
    "R01": [
        "7 treinos e 355 min.",
        "Corrida: 5 treinos, 255 min e 44,00 km.",
        "Ciclismo: 1 treino, 60 min e 28,00 km.",
        "Natação: 1 treino, 40 min e 1.600 m.",
        "Semana 1, feito/previsto: leve 3/2, intervalado 1/1, longo 1/1.",
        "Carga: 236,0 pontos.",
        "Carga pela PSE: 1570 UA.",
        "2 treinos sem carga calculada.",
        "Condicionamento (CTL) 42,0, fadiga (ATL) 55,0, forma (TSB) −13,0.",
        "CTL: 2,0 acima do domingo anterior.",
        "ATL: 10,0 acima do domingo anterior.",
        "TSB: 8,0 abaixo do domingo anterior.",
        "Check-in em 5 de 7 treinos.",
        "Calor marcado em 1 treino.",
        "Cansaço marcado em 2 treinos.",
    ],
    "R02": [
        "3 treinos, 155 min e 26,00 km.",
        "Semana 1, feito/previsto: leve 2/1, intervalado 0/1, longo 1/1.",
        "Leve, medidas: 5 no normal, 1 fora, 0 aprendendo.",
        "Longo, medidas: 0 no normal, 0 fora, 3 aprendendo.",
        "Leve, fora do normal: 20 s/km mais lento.",
        "Carga: 130,0 pontos.",
        "Carga pela PSE: 660 UA.",
        "Condicionamento (CTL) 30,0, fadiga (ATL) 28,0, forma (TSB) +2,0.",
        "CTL: 1,0 abaixo do domingo anterior.",
        "ATL: 5,0 abaixo do domingo anterior.",
        "TSB: 4,0 acima do domingo anterior.",
        "Check-in em 2 de 3 treinos.",
        "Calor marcado em 1 treino.",
        "O aluno registrou dor em 2 treinos.",
    ],
    "R03": [
        "1 treino, 40 min e 1.600 m.",
        "Semana 1: sem semana-padrão.",
        "Carga pela PSE: 200 UA.",
        "1 treino sem carga calculada.",
        "Check-in em 1 de 1 treino.",
    ],
    "R04": [
        "6 treinos, 365 min e 63,00 km.",
        "Semana 1, feito/previsto: leve 2/1, intervalado 1/1.",
        "Semana 2, feito/previsto: leve 1/1, intervalado 0/1, longo 1/1.",
        "Semana 1, carga: 210,0 pontos.",
        "Semana 1, carga pela PSE: 1350 UA.",
        "Semana 2, carga: 135,0 pontos.",
        "Semana 2, carga pela PSE: 180 UA.",
        "Forma: poucos dias de histórico.",
        "Check-in em 5 de 6 treinos.",
        "Cansaço marcado em 1 treino.",
    ],
    # R05: 5000 + 5000 + 7000 + 10000 = 27000 m; forma sem número de entrada = sem_serie, nenhuma frase; nenhum check-in
    "R05": [
        "4 treinos, 160 min e 27,00 km.",
        "Semana 1: sem semana-padrão.",
        "Semana 2: sem semana-padrão.",
        "Semana 1, carga: 20,0 pontos.",
        "Semana 2, carga: 127,5 pontos.",
        "Check-in em 0 de 4 treinos.",
    ],
    "R06": [
        "2 treinos, 60 min e 10,00 km.",
        "Semana 1: sem semana-padrão.",
        "Carga: 40,0 pontos.",
        "Check-in em 0 de 2 treinos.",
    ],
    "R07": [
        "5 treinos, 225 min e 39,00 km.",
        "Semana 1: sem semana-padrão.",
        "Semana 2: sem semana-padrão.",
        "Semana 1, carga: 75,5 pontos.",
        "Semana 1, carga pela PSE: 460 UA.",
        "Semana 2, carga pela PSE: 150 UA.",
        "Semana 1, 1 treino sem carga calculada.",
        "Semana 2, 2 treinos sem carga calculada.",
        "Forma: poucos dias de histórico.",
        "Check-in em 3 de 5 treinos.",
        "O aluno registrou dor em 1 treino.",
    ],
}


@pytest.mark.parametrize("ident", sorted(ESPERADAS))
def test_frases_feitas_a_mao(ident):
    assert _frases(ident) == ESPERADAS[ident]


SEGUNDA_PESSOA = re.compile(r"(?<!\w)(você|voce|vocês|seu|sua|seus|suas|teu|tua|te|ti)(?!\w)", re.IGNORECASE)
DATA = re.compile(r"\d{4}-\d{2}-\d{2}|\b\d{1,2}/\d{1,2}(/\d{2,4})?\b")


def _todas():
    nomes = sorted(T.PERIODOS) + [f"texto-{i}" for i in T.TEXTOS]
    for ident in sorted(T.PERIODOS):
        yield ident, _frases(ident)
    for ident, caso in T.TEXTOS.items():
        yield f"texto-{ident}", fr.frases_do_periodo(caso["pacote"])
    assert nomes


def test_todas_as_frases_tem_ate_90_caracteres_e_terminam_em_ponto():
    for _, frases in _todas():
        assert frases
        assert all(0 < len(f) <= 90 and f.endswith(".") for f in frases), [f for f in frases if len(f) > 90]


def test_nenhuma_segunda_pessoa_nem_data():
    for ident, frases in _todas():
        # "leve 3/2" (feito/previsto) não é data: a barra de dd/mm só se confere fora dessas frases
        assert not any(SEGUNDA_PESSOA.search(f) for f in frases), ident
        assert not any(DATA.search(f) for f in frases if "feito/previsto" not in f), ident


def test_frases_do_professor_na_forma_do_adendo_para_a_dor():
    assert "O aluno registrou dor em 2 treinos." in _frases("R02") and "O aluno registrou dor em 1 treino." in _frases("R07")
    assert not any("Você" in f for _, fs in _todas() for f in fs)


def test_o_que_passa_de_90_vira_duas_frases_sem_cortar():
    p = copy.deepcopy(T.TEXTOS["R02"]["pacote"])
    tipos = ["intervalado", "fartlek", "progressivo", "moderado"]
    p["semana_padrao"] = [{"semana": 1, "estado": "ok", "tipos": [{"tipo": t, "previsto": 10, "feito": 12} for t in tipos]}]
    frases = [f for f in fr.frases_do_periodo(p) if f.startswith("Semana 1")]
    assert len(frases) == 2 and all(len(f) <= 90 for f in frases)
    itens = re.findall(r"(\w+) 12/10", " ".join(frases))
    assert itens == tipos  # nenhum item perdido nem cortado, mesma ordem
    assert all(f.startswith("Semana 1, feito/previsto:") for f in frases)


def test_diferenca_zero_e_tipos_omitidos():
    p = copy.deepcopy(T.TEXTOS["R02"]["pacote"])
    p["forma"]["diferenca_ctl_texto"] = "sem diferença"
    p["tipos_omitidos"] = 2
    frases = fr.frases_do_periodo(p)
    assert "CTL: sem diferença do domingo anterior." in frases
    assert frases[-1] == "Há mais 2 tipos de treino fora deste resumo."
    p["tipos_omitidos"] = 1
    assert fr.frases_do_periodo(p)[-1] == "Há mais 1 tipo de treino fora deste resumo."


def test_forma_so_com_numero_em_ok_e_blocos_sem_dado_nao_geram_frase():
    p = copy.deepcopy(T.TEXTOS["R02"]["pacote"])
    p["forma"] = {"versao": "serie_carga@2", "estado": "sem_serie"}
    p["carga"] = {"carga_texto": None, "carga_pse_texto": None}
    p["normal"] = []
    p["checkins"] = {"com": 0, "sem": 0, "atalhos": {}}
    assert fr.frases_do_periodo(p)[1:] == ["Semana 1, feito/previsto: leve 2/1, intervalado 0/1, longo 1/1."]


def test_sem_treinos_texto():
    assert fr.resumo_periodo(None, "semana") == {"frases": [], "sem_treinos_texto": "Sem treinos nesta semana."}
    assert fr.resumo_periodo(None, "quinzena") == {"frases": [], "sem_treinos_texto": "Sem treinos nesta quinzena."}
    com = fr.resumo_periodo(T.TEXTOS["R02"]["pacote"], "semana")
    assert com["sem_treinos_texto"] is None and com["frases"][0] == "3 treinos, 155 min e 26,00 km."


def test_nao_altera_o_pacote_e_a_ordem_e_a_da_tabela():
    p = T.TEXTOS["R02"]["pacote"]
    antes = copy.deepcopy(p)
    fr.frases_do_periodo(p)
    assert p == antes and len(fr.BLOCOS) == 15


def test_diferenca_da_forma_na_quinzena_diz_domingo_anterior_a_quinzena():
    """#847: na quinzena o `anterior` é o domingo anterior à quinzena; na semana segue "do domingo anterior"."""
    p = copy.deepcopy(T.TEXTOS["R02"]["pacote"])
    assert p["periodo"]["escopo"] == "semana"
    p["periodo"]["escopo"] = "quinzena"
    p["forma"]["diferenca_ctl_texto"] = "sem diferença"  # a mais longa: 52 caracteres, cabe nos 90
    frases = fr.frases_do_periodo(p)
    assert "CTL: sem diferença do domingo anterior à quinzena." in frases
    assert "ATL: 5,0 abaixo do domingo anterior à quinzena." in frases
    assert "TSB: 4,0 acima do domingo anterior à quinzena." in frases
    assert all(len(f) <= fr.FRASE_MAX_CARACTERES for f in frases)
    assert not any(f.endswith("do domingo anterior.") for f in frases)
