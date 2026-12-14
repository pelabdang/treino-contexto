"""`esforco_garmin@1` (adendo 2 da ADR 0012, item 3): conversao pura e leitura do FIT. Valores inventados, sem rede."""

import math
from datetime import datetime, timezone

import pytest
from app.ingestao.garmin.esforco_garmin import VERSAO, converter_esforco, converter_sensacao
from app.ingestao.garmin.fit import ler_fit
from app.ingestao.garmin.leitor import ler_atividade_fit
from fit_tool.profile.profile_type import Sport
from tests.fit_esforco import fit_com_esforco

INICIO = datetime(2025, 4, 2, 8, 0, tzinfo=timezone.utc)


def test_versao():
    assert VERSAO == "esforco_garmin@1"


def test_conta_a_mao_70_e_75():
    assert converter_esforco(70) == (70 // 10, "valido") == (7, "valido")
    assert converter_sensacao(75) == (75 // 25 + 1, "valido") == (4, "valido")


@pytest.mark.parametrize("valor,esperado", [
    (10, (1, "valido")), (50, (5, "valido")), (70, (7, "valido")), (100, (10, "valido")), (70.0, (7, "valido")),
    (0, (None, "ausente")), (0.0, (None, "ausente")),
    (55, (None, "fora_da_escala")), (110, (None, "fora_da_escala")), (255, (None, "fora_da_escala")),
    (5, (None, "fora_da_escala")), (-10, (None, "fora_da_escala")), (70.5, (None, "fora_da_escala")),
    (None, (None, "ausente")), ("70", (None, "ausente")), (True, (None, "ausente")), (False, (None, "ausente")),
    (math.nan, (None, "ausente")), (math.inf, (None, "ausente")), (-math.inf, (None, "ausente")), ([70], (None, "ausente")),
])
def test_esforco(valor, esperado):
    assert converter_esforco(valor) == esperado


@pytest.mark.parametrize("valor,esperado", [
    (0, (1, "valido")), (25, (2, "valido")), (50, (3, "valido")), (75, (4, "valido")), (100, (5, "valido")), (75.0, (4, "valido")),
    (10, (None, "fora_da_escala")), (30, (None, "fora_da_escala")), (99, (None, "fora_da_escala")),
    (101, (None, "fora_da_escala")), (-25, (None, "fora_da_escala")), (255, (None, "fora_da_escala")),
    (None, (None, "ausente")), ("75", (None, "ausente")), (True, (None, "ausente")),
    (math.nan, (None, "ausente")), (math.inf, (None, "ausente")),
])
def test_sensacao(valor, esperado):
    assert converter_sensacao(valor) == esperado


def test_leitor_le_os_dois_campos_da_session():
    lido = ler_fit(fit_com_esforco(INICIO, rpe=70, feel=75))
    assert (lido.workout_rpe, lido.workout_feel) == (70, 75)


def test_leitor_sem_os_campos_devolve_none():
    lido = ler_fit(fit_com_esforco(INICIO))
    assert (lido.workout_rpe, lido.workout_feel) == (None, None)


def test_leitor_um_campo_so():
    lido = ler_fit(fit_com_esforco(INICIO, feel=50, sport=Sport.CYCLING))
    assert (lido.workout_rpe, lido.workout_feel) == (None, 50)


def test_valores_nao_aparecem_no_repr():
    lido = ler_fit(fit_com_esforco(INICIO, rpe=70, feel=75))
    assert "workout" not in repr(lido)


def test_valores_nao_aparecem_no_repr_da_atividade_importada():
    ativ = ler_atividade_fit(fit_com_esforco(INICIO, rpe=70, feel=75))
    assert (ativ.workout_rpe, ativ.workout_feel) == (70, 75)  # o campo existe; so o repr o esconde
    assert "workout" not in repr(ativ)


@pytest.mark.parametrize("valor", [10**400, -(10**400)])
def test_inteiro_gigante_e_ausente_sem_erro(valor):
    assert converter_esforco(valor) == (None, "ausente")
    assert converter_sensacao(valor) == (None, "ausente")
