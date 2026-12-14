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


RECUPERACAO = {"estado": "ok", "medidas": [
    {"chave": "sono", "estado": "abaixo", "valor_texto": "5 h 45 min"},
    {"chave": "vfc", "estado": "aprendendo", "valor_texto": "41 ms"},
    {"chave": "fc_repouso", "estado": "sem_dado", "valor_texto": None}]}


@pytest.mark.parametrize("texto,motivo", [
    ("Na noite anterior você dormiu 5 h 45 min, acima do seu normal.", "recuperacao_forma"),  # invertida
    ("Na noite anterior a VFC ficou em 41 ms, abaixo do seu normal.", "recuperacao_forma"),  # aprendendo
    ("Na noite anterior a FC de repouso ficou acima do seu normal.", "recuperacao_forma"),  # sem dado
    ("Seu sono ficou acima do seu normal a semana toda.", "recuperacao_outro_dia"),
    ("Com o sono abaixo do seu normal, o pace ficou em 5:44/km.", "recuperacao_mistura"),
])
def test_recuperacao_nao_se_inverte_nem_se_inventa(texto, motivo):
    assert motivo in _motivos(texto, _p(recuperacao=RECUPERACAO))


@pytest.mark.parametrize("texto", [
    "O seu sono foi de 5 h 45 min, abaixo do seu normal.",
    "Na noite anterior a VFC ficou em 41 ms.",  # aprendendo, sem a frase que explica
    "Vi o seu leve de 8,20 km.\nO sono foi de 5 h 45 min.",
])
def test_recuperacao_correta_passa_sem_a_expressao_noite_anterior(texto):
    assert _motivos(texto, _p(recuperacao=RECUPERACAO)) == set()


def test_a_frase_pronta_de_sem_noite_continua_valendo():
    p = _p(recuperacao={"estado": "sem_dado", "motivo": "sem_noite"})
    assert _motivos("Sem dado de sono, VFC e FC de repouso da noite anterior.", p) == set()
    assert "recuperacao_sem_pacote" in _motivos("O seu sono foi anotado.", p)


@pytest.mark.parametrize("texto", ["Treine mais leve.", "Amanhã, treinem soltos."])
def test_treine_e_conselho(texto):
    assert "linguagem_conselho" in _motivos(texto)


@pytest.mark.parametrize("exemplo", [
    "Zefa mandou bem no longo.", "Zefa também correu solta.", "Zefa está firme.", "Zefa! Longo anotado.", "Zefa: longo anotado.",
    "Zefa — longo anotado.", "Zefa, longo anotado.",
])
def test_nome_que_abre_a_frase_no_exemplo_nao_volta_no_rascunho(exemplo):
    assert "nome_fora_do_pacote" in _motivos("Zefa correu 8,20 km.", exemplos=[exemplo])


@pytest.mark.parametrize("abertura", ["Contudo", "Entretanto", "Novamente", "Legal", "Comparando"])
def test_aberturas_comuns_nao_sao_nome(abertura):
    assert _motivos(f"{abertura}, foram 8,20 km.") == set()


# Exemplos e rascunhos plausiveis de professor, para a regra do nome do exemplo nao reprovar texto bom.
ESTILO = [
    "Treino saiu redondo.", "Ritmo ficou constante.", "Você mandou bem.", "Rodagem foi tranquila.", "Tudo saiu como combinado.",
    "Semana fechou completa.", "Vi o registro com calma.", "Anotei o seu longo.", "Gostei de ver a regularidade.", "Final saiu firme.",
    "Pace ficou estável.", "Hoje você segurou o começo.", "Seguimos na próxima.", "Intervalado foi feito por inteiro.",
]


@pytest.mark.parametrize("texto", [
    "Treino de 8,20 km anotado.", "Ritmo de 5:44/km no seu leve.", "Você fez 8,20 km em 47 min.", "Rodagem de 8,20 km registrada.",
    "Tudo anotado: 8,20 km em 47 min.", "Vi o seu leve.", "Anotei os 47 min.", "Pace médio de 5:44/km.", "Final com 47 min no total.",
])
def test_estilo_do_professor_nao_vira_nome(texto):
    assert "nome_fora_do_pacote" not in _motivos(texto, exemplos=ESTILO)


SEM = {"estado": "sem_checkin"}


@pytest.mark.parametrize("texto", [  # as frases da revisao do Caio no #771: a regra do feedback da IA, somada
    "Você marcou que o treino foi tranquilo.", "Você informou que estava disposto.", "Você respondeu que foi fácil.",
    "Você avaliou o treino como fácil.", "O treino parece ter sido cansativo.",
])
def test_sem_checkin_vale_tambem_a_regra_do_feedback_da_ia(texto):
    assert "checkin_inexistente_citado" in _motivos(texto, _p(checkin=SEM, carga_pse=SEM))
    assert "checkin_inexistente_citado" not in _motivos(texto)  # com check-in a regra nao se aplica


@pytest.mark.parametrize("texto", ["Nenhum atalho foi anotado.", "Sem atalhos hoje."])
def test_sem_checkin_a_lista_do_rascunho_continua_valendo(texto):
    assert "checkin_inexistente_citado" in _motivos(texto, _p(checkin=SEM, carga_pse=SEM))
