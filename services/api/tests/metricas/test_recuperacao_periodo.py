"""`recuperacao_periodo@1` (issue #892, adendo 3 da ADR 0019). Valores SINTÉTICOS, escritos à mão; a conta de cada caso
está em docs/metricas/recuperacao-periodo.md. Nenhum dado real."""

from datetime import date, timedelta

import pytest
from app.metricas import recuperacao_periodo as rp
from app.metricas.recuperacao import Noite
from app.metricas.recuperacao_periodo import recuperacao_periodo

SEG = date(2030, 3, 11)  # segunda-feira sintética que abre o período
assert SEG.weekday() == 0

SONO_MIN = [400, 410, 420, 420, 425, 430, 435, 435, 440, 440, 445, 450, 460, 470]  # normal: mediana 435, desvio 21,75 min
VFC = [44, 45, 46, 46, 47, 47, 48, 48, 48, 49, 49, 50, 51, 52]  # normal: mediana 48, MAD 1,5, desvio 2,4
FC = [50, 50, 51, 51, 52, 52, 52, 52, 53, 53, 54, 54, 55, 56]  # normal: mediana 52, MAD 1, desvio 2,6

CAMPO = {"sono": "sono_s", "vfc": "vfc_ms", "fc_repouso": "fc_repouso_bpm"}


def _normal(chave, valores, fim=1):
    """Uma noite por valor, em ``SEG - n`` até ``SEG - fim`` (a mais antiga primeiro); sono em minutos vira segundos."""
    k = 60 if chave == "sono" else 1
    n = len(valores)
    return [Noite(SEG - timedelta(days=n + fim - 1 - i), **{CAMPO[chave]: v * k}) for i, v in enumerate(valores)]


def _periodo(chave, valores, dias=None):
    """Noites do período: ``valores[i]`` na data ``SEG + dias[i]`` (por padrão, dias 0, 1, 2...). ``None`` = noite sem a medida."""
    k = 60 if chave == "sono" else 1
    dias = dias if dias is not None else range(len(valores))
    return [Noite(SEG + timedelta(days=d), **{CAMPO[chave]: None if v is None else v * k}) for d, v in zip(dias, valores)]


def _med(r, chave):
    return next(m for m in r.medidas if m.chave == chave)


def test_versao_e_minimos():
    assert rp.VERSAO == "recuperacao_periodo@1"
    assert (rp.minimo_do_periodo(7), rp.minimo_do_periodo(14)) == (4, 8)


# Exemplos 1 a 6 do adendo 3 ----------------------------------------------------------------------------------------

def test_exemplo_1_sono_dentro():  # mediana (420+425)/2 = 422,5 min; z = (422,5-435)/21,75 = -0,5747
    r = recuperacao_periodo(SEG, 1, _normal("sono", SONO_MIN) + _periodo("sono", [400, 415, 420, 425, 430, 445]))
    m = _med(r, "sono")
    assert (r.estado, r.total_noites, m.estado, m.n, m.total, m.minimo) == ("ok", 7, "dentro", 6, 7, 4)
    assert (m.valor, m.mediana, m.desvio) == (25350, 26100, 1305)
    assert m.z == pytest.approx(-0.5747, abs=1e-4)
    assert (m.valor_texto, m.normal_texto, m.diferenca_texto) == ("7 h 3 min", "7 h 15 min", None)


def test_exemplo_2_sono_abaixo():  # mediana 375 min; z = -60/21,75 = -2,7586; 435 - 375 = 60 min
    r = recuperacao_periodo(SEG, 1, _normal("sono", SONO_MIN) + _periodo("sono", [360, 370, 375, 380, 390]))
    m = _med(r, "sono")
    assert (m.estado, m.n, m.valor) == ("abaixo", 5, 22500)
    assert m.z == pytest.approx(-2.7586, abs=1e-4)
    assert (m.valor_texto, m.normal_texto, m.diferenca_texto) == ("6 h 15 min", "7 h 15 min", "1 h abaixo")


def test_exemplo_3_vfc_abaixo():  # normal 48, MAD 1,5, desvio max(2,2239; 2,4) = 2,4; período 43; z = -2,0833
    r = recuperacao_periodo(SEG, 1, _normal("vfc", VFC) + _periodo("vfc", [41, 43, 43, 44, 45]))
    m = _med(r, "vfc")
    assert (m.estado, m.n, m.valor, m.mediana) == ("abaixo", 5, 43, 48)
    assert m.desvio == pytest.approx(2.4)
    assert m.z == pytest.approx(-2.0833, abs=1e-4)
    assert (m.valor_texto, m.normal_texto, m.diferenca_texto) == ("43 ms", "48 ms", "5 ms abaixo")


def test_exemplo_4_fc_repouso_acima():  # normal 52, MAD 1, desvio max(1,4826; 2,6) = 2,6; período (59+60)/2 = 59,5; z = 2,8846
    r = recuperacao_periodo(SEG, 1, _normal("fc_repouso", FC) + _periodo("fc_repouso", [58, 58, 59, 60, 60, 61]))
    m = _med(r, "fc_repouso")
    assert (m.estado, m.n, m.valor, m.mediana) == ("acima", 6, 59.5, 52)
    assert m.desvio == pytest.approx(2.6)
    assert m.z == pytest.approx(2.8846, abs=1e-4)
    assert (m.valor_texto, m.normal_texto, m.diferenca_texto) == ("60 bpm", "52 bpm", "8 bpm acima")


def test_exemplo_5_poucas_noites():  # 3 noites de sono (menos de 4): sem valor, sem comparação
    r = recuperacao_periodo(SEG, 1, _normal("sono", SONO_MIN) + _periodo("sono", [400, 415, 420]))
    m = _med(r, "sono")
    assert (r.estado, m.estado, m.n, m.total, m.minimo) == ("poucas_noites", "poucas_noites", 3, 7, 4)
    assert (m.valor, m.mediana, m.desvio, m.z) == (None, None, None, None)
    assert (m.valor_texto, m.normal_texto, m.diferenca_texto) == (None, None, None)


def test_exemplo_6_aprendendo_com_13_noites_no_normal():  # traz o valor do período, sem normal nem diferença
    r = recuperacao_periodo(SEG, 1, _normal("sono", SONO_MIN[:13]) + _periodo("sono", [400, 415, 420, 425, 430, 445]))
    m = _med(r, "sono")
    assert (r.estado, m.estado, m.valor, m.n_normal) == ("ok", "aprendendo", 25350, 13)
    assert (m.mediana, m.desvio, m.z, m.normal_texto, m.diferenca_texto) == (None, None, None, None, None)
    assert m.valor_texto == "7 h 3 min"


def test_normal_com_14_noites_ja_compara():
    m = _med(recuperacao_periodo(SEG, 1, _normal("sono", SONO_MIN) + _periodo("sono", [420] * 4)), "sono")
    assert (m.estado, m.n_normal) == ("dentro", 14)


# Mínimos 4 de 7 e 8 de 14 ----------------------------------------------------------------------------------------

@pytest.mark.parametrize("n,estado", [(3, "poucas_noites"), (4, "dentro")])
def test_minimo_4_de_7(n, estado):
    m = _med(recuperacao_periodo(SEG, 1, _normal("sono", SONO_MIN) + _periodo("sono", [435] * n)), "sono")
    assert (m.estado, m.n, m.minimo) == (estado, n, 4)


@pytest.mark.parametrize("n,estado", [(7, "poucas_noites"), (8, "dentro")])
def test_minimo_8_de_14(n, estado):
    m = _med(recuperacao_periodo(SEG, 2, _normal("sono", SONO_MIN) + _periodo("sono", [435] * n)), "sono")
    assert (m.estado, m.n, m.total, m.minimo) == (estado, n, 14, 8)


def test_a_quinzena_junta_as_duas_semanas_com_um_valor_so():
    # 4 noites em 400 na 1a semana e 4 em 440 na 2a: mediana (400, 400, 400, 400, 440 ...) = (400+440)/2 = 420 min = 7 h
    valores = [400] * 4 + [440] * 4
    r = recuperacao_periodo(SEG, 2, _normal("sono", SONO_MIN) + _periodo("sono", valores, [0, 1, 2, 3, 7, 8, 9, 10]))
    m = _med(r, "sono")
    assert (m.estado, m.n, m.valor, m.valor_texto) == ("dentro", 8, 25200, "7 h")
    assert m.z == pytest.approx(-0.6897, abs=1e-4)  # (25200 - 26100) / 1305


def test_o_periodo_nao_entra_no_proprio_normal_nem_as_duas_semanas_da_quinzena():
    # a 1a e a 2a semana trazem 14 valores muito baixos; o normal continua o das 28 noites antes da 1a segunda
    r = recuperacao_periodo(SEG, 2, _normal("sono", SONO_MIN) + _periodo("sono", [200] * 14))
    m = _med(r, "sono")
    assert (m.estado, m.mediana, m.n_normal) == ("abaixo", 26100, 14)
    assert m.diferenca_texto == "3 h 55 min abaixo"  # 435 - 200 = 235 min


# Janela de 28 noites ----------------------------------------------------------------------------------------------

def test_janela_inclui_segunda_menos_28_e_exclui_menos_29():
    parcial = _normal("sono", SONO_MIN[:13])  # 13 noites: SEG-13 .. SEG-1
    com_28 = parcial + [Noite(SEG - timedelta(days=28), sono_s=26100)]
    com_29 = parcial + [Noite(SEG - timedelta(days=29), sono_s=26100)]
    periodo = _periodo("sono", [435] * 4)
    assert _med(recuperacao_periodo(SEG, 1, com_28 + periodo), "sono").n_normal == 14
    assert _med(recuperacao_periodo(SEG, 1, com_29 + periodo), "sono").n_normal == 13


def test_noite_de_domingo_para_segunda_e_do_periodo_seguinte():
    # a noite da segunda seguinte (SEG+7) não é da semana; é da quinzena
    base = _normal("sono", SONO_MIN) + _periodo("sono", [435] * 3)
    extra = Noite(SEG + timedelta(days=7), sono_s=435 * 60)
    assert _med(recuperacao_periodo(SEG, 1, base + [extra]), "sono").n == 3
    assert _med(recuperacao_periodo(SEG, 2, base + [extra]), "sono").n == 4
    # e a de SEG-1 é do normal, não da semana
    assert _med(recuperacao_periodo(SEG, 1, base), "sono").n == 3


# Arredondamentos --------------------------------------------------------------------------------------------------

def test_mediana_par_arredonda_so_depois_e_a_diferenca_e_entre_valores_arredondados():
    # normal 48,5 (47x2, 48x5, 49x4, 50x3: 7a e 8a = 48 e 49), MAD 0,5, desvio max(0,7413; 2,425) = 2,425
    normal = [47, 47, 48, 48, 48, 48, 48, 49, 49, 49, 49, 50, 50, 50]
    r = recuperacao_periodo(SEG, 1, _normal("vfc", normal) + _periodo("vfc", [43.6] * 5))
    m = _med(r, "vfc")
    assert (m.mediana, m.valor) == (48.5, 43.6)
    assert m.z == pytest.approx(-2.0206, abs=1e-4)  # (43,6 - 48,5) / 2,425
    # 48,5 -> 49 (meio para cima) e 43,6 -> 44: o texto usa os valores arredondados
    assert (m.valor_texto, m.normal_texto, m.diferenca_texto) == ("44 ms", "49 ms", "5 ms abaixo")


def test_diferenca_do_texto_nao_e_a_diferenca_dos_valores_crus():
    # normal 52 e período 59,4: cru 7,4; arredondados 59 e 52 = 7 bpm. z = 7,4/2,6 = 2,846: acima
    r = recuperacao_periodo(SEG, 1, _normal("fc_repouso", FC) + _periodo("fc_repouso", [59.4] * 4))
    m = _med(r, "fc_repouso")
    assert (m.estado, m.valor_texto, m.diferenca_texto) == ("acima", "59 bpm", "7 bpm acima")


def test_mediana_de_minutos_com_meio_arredonda_para_cima():
    # 422,5 min -> 423 = 7 h 3 min (exemplo 1); 421,5 min -> 422 = 7 h 2 min
    r = recuperacao_periodo(SEG, 1, _normal("sono", SONO_MIN) + _periodo("sono", [410, 421, 422, 430]))
    assert _med(r, "sono").valor_texto == "7 h 2 min"


# z exatamente 2,0 e número par e ímpar ---------------------------------------------------------------------------

def test_z_exatamente_menos_2_e_abaixo():  # mediana (390+393)/2 = 391,5 min = 23490 s; (23490 - 26100) / 1305 = -2,0
    r = recuperacao_periodo(SEG, 1, _normal("sono", SONO_MIN) + _periodo("sono", [380, 390, 393, 400]))
    m = _med(r, "sono")
    assert (m.z, m.estado) == (-2.0, "abaixo")
    assert m.diferenca_texto == "43 min abaixo"  # 435 - 392 (391,5 arredondado)


def test_z_exatamente_mais_2_e_acima():  # mediana (477+480)/2 = 478,5 min = 28710 s; (28710 - 26100) / 1305 = 2,0
    r = recuperacao_periodo(SEG, 1, _normal("sono", SONO_MIN) + _periodo("sono", [470, 477, 480, 490]))
    m = _med(r, "sono")
    assert (m.z, m.estado) == (2.0, "acima")
    assert m.diferenca_texto == "44 min acima"  # 479 - 435


def test_vfc_exatamente_em_mais_ou_menos_2_com_o_piso_decimal_do_normal_do_exemplo_3():  # #917
    # normal 48, desvio = max(1,4826 x 1,5; 0,05 x 48) = 2,4 (em float 2,4000000000000004); (52,8 - 48) / 2,4 = +2,0 e (43,2 - 48) / 2,4 = -2,0 na conta exata
    for valor, estado, diferenca in ((52.8, "acima", "5 ms acima"), (43.2, "abaixo", "5 ms abaixo")):
        m = _med(recuperacao_periodo(SEG, 1, _normal("vfc", VFC) + _periodo("vfc", [valor] * 5)), "vfc")
        assert (m.estado, m.diferenca_texto) == (estado, diferenca), valor
        assert abs(m.z) == pytest.approx(2.0, abs=1e-9)


def test_vfc_logo_antes_do_limite_continua_dentro():  # (52,7 - 48) / 2,4 = 1,9583; (43,3 - 48) / 2,4 = -1,9583
    for valor in (52.7, 43.3):
        assert _med(recuperacao_periodo(SEG, 1, _normal("vfc", VFC) + _periodo("vfc", [valor] * 5)), "vfc").estado == "dentro"


def test_fc_de_repouso_exatamente_no_limite_nos_dois_sentidos():  # normal 52, desvio 2,6 (0,05 x 52); 52 +- 5,2 = 57,2 e 46,8
    for valor, estado in ((57.2, "acima"), (46.8, "abaixo")):
        assert _med(recuperacao_periodo(SEG, 1, _normal("fc_repouso", FC) + _periodo("fc_repouso", [valor] * 5)), "fc_repouso").estado == estado, valor


def test_logo_dentro_do_limite_e_dentro():  # mediana 392 min (ímpar de noites); z = (23520 - 26100) / 1305 = -1,977
    r = recuperacao_periodo(SEG, 1, _normal("sono", SONO_MIN) + _periodo("sono", [380, 391, 392, 392, 400]))
    m = _med(r, "sono")
    assert (m.estado, m.valor) == ("dentro", 392 * 60)
    assert m.z == pytest.approx(-1.9770, abs=1e-4)


def test_numero_impar_de_noites_e_a_do_meio():
    m = _med(recuperacao_periodo(SEG, 1, _normal("fc_repouso", FC) + _periodo("fc_repouso", [50, 52, 90, 53, 51])), "fc_repouso")
    assert (m.valor, m.estado) == (52, "dentro")  # a noite fora do comum (90) não puxa o período


# Noite que chega depois, período sem noite, estado do bloco ---------------------------------------------------------

def test_noite_que_chega_depois_muda_o_resultado():
    normal = _normal("sono", SONO_MIN)
    antes = recuperacao_periodo(SEG, 1, normal + _periodo("sono", [420, 425, 430]))
    depois = recuperacao_periodo(SEG, 1, normal + _periodo("sono", [420, 425, 430, 440]))
    assert (antes.estado, _med(antes, "sono").n, _med(antes, "sono").valor) == ("poucas_noites", 3, None)
    assert (depois.estado, _med(depois, "sono").n, _med(depois, "sono").valor) == ("ok", 4, 427.5 * 60)
    assert _med(depois, "sono").valor_texto == "7 h 8 min"  # 427,5 -> 428


def test_periodo_sem_noite_e_sem_dado():
    r = recuperacao_periodo(SEG, 1, _normal("sono", SONO_MIN))
    assert (r.estado, r.total_noites) == ("sem_dado", 7)
    assert [(m.chave, m.estado, m.n) for m in r.medidas] == [("sono", "sem_dado", 0), ("vfc", "sem_dado", 0), ("fc_repouso", "sem_dado", 0)]
    assert all(m.valor is None and m.valor_texto is None for m in r.medidas)


def test_nenhuma_noite_gravada_e_sem_dado():
    for semanas in (1, 2):
        assert recuperacao_periodo(SEG, semanas, []).estado == "sem_dado"


def test_periodo_antes_da_primeira_noite_gravada_e_sem_dado():
    # a primeira noite gravada é SEG+14: nada cai na semana nem na quinzena, e o normal fica vazio
    depois = [Noite(SEG + timedelta(days=14 + i), sono_s=26100, vfc_ms=48, fc_repouso_bpm=52) for i in range(20)]
    for semanas in (1, 2):
        r = recuperacao_periodo(SEG, semanas, depois)
        assert (r.estado, [m.estado for m in r.medidas]) == ("sem_dado", ["sem_dado"] * 3)


def test_quinzena_com_a_janela_antes_da_primeira_semana_gravada():
    # a primeira noite gravada é o início da 1a semana; o normal (as 28 noites antes) está vazio: aprendendo
    noites = _periodo("sono", [435] * 14)
    r = recuperacao_periodo(SEG, 2, noites)
    m = _med(r, "sono")
    assert (r.estado, m.estado, m.n, m.n_normal, m.valor_texto) == ("ok", "aprendendo", 14, 0, "7 h 15 min")


def test_noites_sem_nenhuma_medida_sao_sem_dado():
    r = recuperacao_periodo(SEG, 1, [Noite(SEG + timedelta(days=i)) for i in range(7)])
    assert r.estado == "sem_dado"


def test_medidas_independentes_e_estado_do_bloco():
    # 5 noites com sono; 2 delas também com VFC; nenhuma com FC de repouso
    noites = _normal("sono", SONO_MIN) + [
        Noite(SEG + timedelta(days=i), sono_s=435 * 60, vfc_ms=48 if i < 2 else None) for i in range(5)]
    r = recuperacao_periodo(SEG, 1, noites)
    assert [(m.chave, m.estado, m.n) for m in r.medidas] == [
        ("sono", "dentro", 5), ("vfc", "poucas_noites", 2), ("fc_repouso", "sem_dado", 0)]
    assert r.estado == "ok"
    so_vfc = recuperacao_periodo(SEG, 1, _periodo("vfc", [48, 48]))
    assert so_vfc.estado == "poucas_noites"  # há noites com valor, nenhuma medida chega ao mínimo


def test_bloco_ok_com_so_uma_medida_aprendendo():
    r = recuperacao_periodo(SEG, 1, _periodo("fc_repouso", [52] * 4))
    assert (r.estado, _med(r, "fc_repouso").estado) == ("ok", "aprendendo")


def test_entradas_invalidas():
    with pytest.raises(ValueError):
        recuperacao_periodo(SEG, 3, [])
    with pytest.raises(ValueError):
        recuperacao_periodo(SEG + timedelta(days=1), 1, [])
