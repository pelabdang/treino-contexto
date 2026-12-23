"""`resumo_periodo.frases` com a recuperacao (#896; adendo 3 da ADR 0019, secao 4): uma linha por medida com dado, ate 90 caracteres, sem segunda
pessoa. Valores SINTETICOS a mao (os exemplos 1 a 6 do adendo; conta em docs/metricas/recuperacao-periodo.md). Nenhum dado real."""

import copy
import re
from datetime import date, timedelta

import pytest
from app.explicacao import fatos_periodo as fp
from app.explicacao import frases_periodo as fr
from app.metricas.recuperacao import Noite
from app.metricas.recuperacao_periodo import recuperacao_periodo

SEG = date(2030, 3, 11)
SONO_MIN = [400, 410, 420, 420, 425, 430, 435, 435, 440, 440, 445, 450, 460, 470]  # normal 7 h 15 min
VFC = [44, 45, 46, 46, 47, 47, 48, 48, 48, 49, 49, 50, 51, 52]  # normal 48 ms
FC = [50, 50, 51, 51, 52, 52, 52, 52, 53, 53, 54, 54, 55, 56]  # normal 52 bpm
SEGUNDA_PESSOA = re.compile(r"(?<!\w)(você|voce|vocês|seu|sua|seus|suas|teu|tua|te|ti)(?!\w)", re.IGNORECASE)
DATA = re.compile(r"\d{4}-\d{2}-\d{2}|\b\d{1,2}/\d{1,2}(/\d{2,4})?\b")


def _noites(sono=(), vfc=(), fc=(), normal=14):
    base = [Noite(SEG - timedelta(days=normal - i), sono_s=SONO_MIN[i] * 60, vfc_ms=VFC[i], fc_repouso_bpm=FC[i]) for i in range(normal)]
    n = max(len(sono), len(vfc), len(fc))
    pega = lambda xs, i, k=1: xs[i] * k if i < len(xs) else None  # noqa: E731
    return base + [Noite(SEG + timedelta(days=i), sono_s=pega(sono, i, 60), vfc_ms=pega(vfc, i), fc_repouso_bpm=pega(fc, i)) for i in range(n)]


def _pacote(noites, semanas=1):
    escopo = "quinzena" if semanas == 2 else "semana"
    treinos = [fp.TreinoDoPeriodo(semana=1, modalidade="corrida", duracao_s=3000, distancia_m=8000, tipo="leve", carga=60.0)]
    return fp.fatos_periodo(fp.EntradaDoPeriodo(escopo, treinos, [["leve"]] * semanas, None, recuperacao_periodo(SEG, semanas, noites)))


def _rec(frases):
    return [f for f in frases if re.match(r"(Sono|VFC|FC de repouso):", f)]


def test_as_tres_medidas_com_o_oraculo_do_adendo():
    p = _pacote(_noites(sono=[400, 415, 420, 425, 430, 445], vfc=[41, 43, 43, 44, 45], fc=[58, 58, 59, 60, 60, 61]))
    assert _rec(fr.frases_do_periodo(p)) == [
        "Sono: 7 h 3 min por noite, dentro do normal.",  # exemplo 1 (a frase do adendo)
        "VFC: 43 ms, 5 ms abaixo do normal de 48 ms.",  # exemplo 3
        "FC de repouso: 60 bpm, 8 bpm acima do normal de 52 bpm.",  # exemplo 4
    ]


def test_sono_abaixo_exemplo_2():
    p = _pacote(_noites(sono=[360, 370, 375, 380, 390]))
    assert _rec(fr.frases_do_periodo(p)) == ["Sono: 6 h 15 min por noite, 1 h abaixo do normal de 7 h 15 min."]


def test_poucas_noites_e_a_frase_fixa_da_semana_e_da_quinzena():
    assert _rec(fr.frases_do_periodo(_pacote(_noites(sono=[400, 415, 420])))) == ["Sono: 3 de 7 noites com dado nesta semana; sem comparação com o normal."]  # exemplo 5
    q = _pacote(_noites(vfc=[41, 43, 43, 44, 45, 45, 46]), semanas=2)
    assert _rec(fr.frases_do_periodo(q)) == ["VFC: 7 de 14 noites com dado nesta quinzena; sem comparação com o normal."]


def test_aprendendo_traz_o_valor_e_diz_que_ainda_nao_ha_normal():
    p = _pacote(_noites(sono=[400, 415, 420, 425, 430, 445], normal=13))  # exemplo 6: 13 noites no normal
    assert _rec(fr.frases_do_periodo(p)) == ["Sono: 7 h 3 min por noite, ainda sem o normal para comparar."]


def test_sem_dado_nao_gera_linha_e_sem_bloco_tambem():
    assert _rec(fr.frases_do_periodo(_pacote([]))) == []  # bloco sem_dado
    p = _pacote(_noites(vfc=[41, 43, 43, 44, 45]))
    assert [f.split(":")[0] for f in _rec(fr.frases_do_periodo(p))] == ["VFC"]  # sono e FC sem dado: sem linha
    sem_bloco = {k: v for k, v in p.items() if k != "recuperacao"}  # pacote @1
    assert _rec(fr.frases_do_periodo(sem_bloco)) == []


def test_a_linha_vem_depois_da_dor_e_antes_dos_tipos_omitidos():
    p = _pacote(_noites(vfc=[41, 43, 43, 44, 45]))
    p["checkins"] = {"com": 1, "sem": 0, "atalhos": {"dor": 1}}
    p["tipos_omitidos"] = 2
    frases = fr.frases_do_periodo(p)
    assert frases[-3:] == ["O aluno registrou dor em 1 treino.", "VFC: 43 ms, 5 ms abaixo do normal de 48 ms.", "Há mais 2 tipos de treino fora deste resumo."]


def test_ate_90_caracteres_sem_segunda_pessoa_data_nem_julgamento():
    casos = [
        _noites(sono=[400, 415, 420, 425, 430, 445], vfc=[41, 43, 43, 44, 45], fc=[58, 58, 59, 60, 60, 61]),
        _noites(sono=[360, 370, 375, 380, 390]), _noites(sono=[400, 415, 420]), _noites(vfc=[41, 43], fc=[58]),
        _noites(sono=[400, 415, 420, 425, 430, 445], normal=13),
    ]
    for semanas in (1, 2):
        for c in casos:
            linhas = _rec(fr.frases_do_periodo(_pacote(c, semanas)))
            assert all(0 < len(f) <= fr.FRASE_MAX_CARACTERES and f.endswith(".") for f in linhas)
            assert not any(SEGUNDA_PESSOA.search(f) or DATA.search(f) for f in linhas)
            assert not re.search(r"\b(ruim|boa|bom|melhor|pior|causa|porque|ontem|noite de|dormiu)\b", " ".join(linhas), re.I)


def test_pior_caso_de_comprimento_cabe_em_90():
    """Os textos mais longos que a `recuperacao_periodo@1` produz, em cada estado, com o rótulo mais longo (FC de repouso) e a quinzena."""
    longo = {"estado": "ok", "medidas": [
        {"medida": "sono", "estado": "acima", "n": 14, "total": 14, "valor_texto": "12 h 59 min", "normal_texto": "10 h 59 min", "diferenca_texto": "2 h acima"},
        {"medida": "vfc", "estado": "abaixo", "n": 14, "total": 14, "valor_texto": "100 ms", "normal_texto": "128 ms", "diferenca_texto": "28 ms abaixo"},
        {"medida": "fc_repouso", "estado": "acima", "n": 14, "total": 14, "valor_texto": "100 bpm", "normal_texto": "100 bpm", "diferenca_texto": "100 bpm acima"}]}
    p = _pacote(_noites(vfc=[41]))
    p["recuperacao"] = longo
    p["periodo"]["escopo"] = "quinzena"
    assert max(len(f) for f in _rec(fr.frases_do_periodo(p))) <= 90
    fixa = fr.frase_poucas_noites("fc_repouso", 13, 14, "quinzena")
    assert len(fixa) <= 90


def test_nao_altera_o_pacote():
    p = _pacote(_noites(vfc=[41, 43, 43, 44, 45]))
    antes = copy.deepcopy(p)
    fr.frases_do_periodo(p)
    assert p == antes


def test_a_frase_fixa_e_a_mesma_da_checagem_quando_ela_existe():
    from app.explicacao import checagens_periodo as cp

    if not hasattr(cp, "frase_poucas_noites"):
        pytest.skip("a checagem de recuperacao do periodo (#894) ainda nao esta no main")
    for medida in ("sono", "vfc", "fc_repouso"):
        for escopo, total in (("semana", 7), ("quinzena", 14)):
            assert fr.frase_poucas_noites(medida, 3, total, escopo) == cp.frase_poucas_noites(medida, 3, total, escopo)
