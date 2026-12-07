"""`checagens_rascunho@1` (#754): o que o oraculo da #757 nao cobre. Textos 100% sinteticos."""

import copy
import importlib.util
import sys
from pathlib import Path

import pytest
from app.explicacao import checagens_rascunho as cr

AQUI = Path(__file__).parent


def _modulo(nome, caminho):
    spec = importlib.util.spec_from_file_location(nome, caminho)
    m = importlib.util.module_from_spec(spec)
    sys.modules[nome] = m
    spec.loader.exec_module(m)
    return m


META9 = _modulo("oraculo_meta9_754", AQUI.parents[3] / "tests" / "fixtures" / "meta9" / "oraculo.py")
EXEMPLOS = ["Zefirina fechou a semana inteira.", "Hoje a Quiteria correu bem."]


def _p(ident="F01", **troca):
    p = copy.deepcopy(META9.PACOTES[ident])
    p.update(troca)
    return p


def _motivos(texto, pacote=None, exemplos=(), nomes=()):
    return set(cr.checar_texto(pacote or _p(), texto, exemplos, nomes).motivos)


def test_primeira_pessoa_professor_exclamacao_e_linhas_livres_passam():
    texto = "Eu vi o seu leve!\nComo professor, anotei 8,20 km em 47 min."
    assert _motivos(texto) == set()


@pytest.mark.parametrize("texto,exemplos,nomes", [
    ("Quiteria, vi o seu leve.", (), ()),  # vocativo na abertura, sem exemplo nenhum
    ("Quiteria correu 8,20 km.", EXEMPLOS, ()),  # abre a frase; o exemplo o usa como nome proprio no meio da frase
    ("Vi o seu leve.\nBelmira fez 8,20 km.", (), ("Belmira Fixture",)),  # nome de aluno do professor, abrindo a linha
    ("Vi o seu leve com a Belmira.", (), ()),
])
def test_nome_proprio_reprova_inclusive_no_comeco_da_frase(texto, exemplos, nomes):
    assert "nome_fora_do_pacote" in _motivos(texto, exemplos=exemplos, nomes=nomes)


def test_abertura_comum_com_virgula_nao_e_nome():
    assert _motivos("Hoje, vi o seu leve de 8,20 km.\nNo geral, foram 47 min.", exemplos=EXEMPLOS) == set()


def test_elogio_so_com_fato():
    texto = "Parabéns pelos 8,20 km."
    assert _motivos(texto) == set()  # F01: linha de base ok, tudo dentro, sem dor
    assert "elogio_sem_fato" in _motivos("Parabéns pelo treino.", _p("F02"))  # tem metrica fora
    assert "elogio_sem_fato" in _motivos("Parabéns pelo treino.", _p("F05"))  # com dor


@pytest.mark.parametrize("texto,motivo", [
    ("", "forma_vazio"),
    ("a" * 701, "forma_tamanho"),
    ("- 8,20 km", "forma_markdown"),
    ("Foram 8,20 km. \U0001F600", "forma_emoji"),
])
def test_forma(texto, motivo):
    assert motivo in _motivos(texto)


def test_700_caracteres_cabem():
    assert _motivos("a" * 700) == set()


def test_sem_checkin_a_frase_neutra_vale_uma_vez():
    p = _p(checkin={"estado": "sem_checkin"}, carga_pse={"estado": "sem_checkin"})
    assert _motivos("Sem check-in neste treino.", p) == set()
    assert "checkin_inexistente_citado" in _motivos("Sem check-in neste treino.\nSem check-in neste treino.", p)
    assert "checkin_inexistente_citado" in _motivos("Faça o check-in.", p)
    assert _motivos("A sensação térmica foi 19 °C.", p) == set()


def test_o_resultado_so_traz_codigos():
    r = cr.checar_texto(_p(), "Quiteria, descanse.", EXEMPLOS)
    assert not r.aprovado and set(r.motivos) <= set(cr.MOTIVOS)
