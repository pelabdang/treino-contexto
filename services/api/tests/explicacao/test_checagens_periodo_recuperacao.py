"""Recuperação do período nas `checagens_periodo@4` e no ramo de período da `checagens_rascunho@3` (#894; adendo 3 da ADR 0019, seção 4).

Pacotes sintéticos: o TP02 (semana) e o TP04 (quinzena) das fixtures de período, mais o bloco `recuperacao` do `fatos_periodo@2` escrito à mão
(os valores dos exemplos 1 a 6 do adendo 3, docs/metricas/recuperacao-periodo.md). Os textos bons e ruins são os da seção 4. Nenhum dado real."""

import copy
import importlib.util
import sys
from pathlib import Path

import pytest
from app.explicacao import checagens as fb
from app.explicacao import checagens_periodo as cp
from app.explicacao import checagens_rascunho as cr


def _modulo(nome, caminho):
    spec = importlib.util.spec_from_file_location(nome, caminho)
    m = importlib.util.module_from_spec(spec)
    sys.modules[nome] = m
    spec.loader.exec_module(m)
    return m


O = _modulo("oraculo_feedback_894", Path(__file__).parent / "oraculo_feedback.py")
TEXTOS = {t["id"]: t for t in O.carregar("resumos")["textos"]}

SONO_DENTRO = {"medida": "sono", "estado": "dentro", "n": 6, "total": 7, "valor_texto": "7 h 3 min", "normal_texto": "7 h 15 min"}
SONO_ABAIXO = {"medida": "sono", "estado": "abaixo", "n": 5, "total": 7, "valor_texto": "6 h 15 min", "normal_texto": "7 h 15 min",
               "diferenca_texto": "1 h abaixo"}
VFC_ABAIXO = {"medida": "vfc", "estado": "abaixo", "n": 5, "total": 7, "valor_texto": "43 ms", "normal_texto": "48 ms", "diferenca_texto": "5 ms abaixo"}
FC_ACIMA = {"medida": "fc_repouso", "estado": "acima", "n": 6, "total": 7, "valor_texto": "60 bpm", "normal_texto": "52 bpm", "diferenca_texto": "8 bpm acima"}
SONO_POUCAS = {"medida": "sono", "estado": "poucas_noites", "n": 3, "total": 7}
VFC_APRENDENDO = {"medida": "vfc", "estado": "aprendendo", "n": 5, "total": 7, "valor_texto": "43 ms"}


def _pacote(*medidas, ident="TP02", estado="ok"):
    p = copy.deepcopy(TEXTOS[ident]["pacote"])
    p["recuperacao"] = {"estado": estado, "medidas": list(medidas)}
    return p


ABERTURA = "Foram 3 treinos de corrida na semana, com 155 min e 26,00 km.\n"  # TP02
DOR = "\nVocê registrou dor em 2 treinos."


def _ia(pacote, texto):
    return set(cp.checar_texto(pacote, texto).motivos)


def _rascunho(pacote, texto):
    return set(cr.checar_texto(pacote, texto).motivos)


def _tudo(pacote, texto):
    return _ia(pacote, texto), _rascunho(pacote, texto)


def test_versoes_e_codigos_novos():
    assert cp.VERSAO == "checagens_periodo@6" and cr.VERSAO == "checagens_rascunho@4" and fb.VERSAO == "checagens_feedback@10"
    for codigo in ("recuperacao_outra_comparacao", "recuperacao_comenta_falta"):
        assert codigo in cp.MOTIVOS and codigo in cr.MOTIVOS
    assert cp.MOTIVOS[: len(fb.MOTIVOS)] == fb.MOTIVOS


# ------------------------------------------------------------------ textos bons (os da seção 4, mais as formas de poucas noites e aprendendo)
BONS = {
    "B1_sono_dentro_e_vfc_abaixo": ((SONO_DENTRO, VFC_ABAIXO), ABERTURA
        + "Sono: 7 h 3 min por noite (mediana de 6 noites), dentro do normal de 7 h 15 min. A VFC ficou 5 ms abaixo do normal de 48 ms." + DOR),
    "B2_fc_acima_ao_lado_da_carga": ((FC_ACIMA,), ABERTURA + "A FC de repouso ficou 8 bpm acima do normal de 52 bpm.\nA carga foi 130,0 pontos." + DOR),
    "B3_poucas_noites_frase_fixa": ((SONO_POUCAS,), ABERTURA + "Sono: 3 de 7 noites com dado nesta semana; sem comparação com o normal." + DOR),
    "B4_sono_abaixo": ((SONO_ABAIXO,), ABERTURA + "Sono: 6 h 15 min por noite (mediana de 5 noites), 1 h abaixo do normal de 7 h 15 min." + DOR),
    "B5_aprendendo_diz_que_nao_ha_normal": ((VFC_APRENDENDO,), ABERTURA
        + "VFC: 43 ms por noite (mediana de 5 noites), ainda sem o normal para comparar." + DOR),
    "B6_sem_dado_nao_aparece_e_nao_e_citado": ((SONO_DENTRO,), ABERTURA + "Sono: 7 h 3 min por noite (mediana de 6 noites), dentro do normal." + DOR),
}


@pytest.mark.parametrize("ident", sorted(BONS))
def test_texto_bom_passa_na_ia_e_no_rascunho(ident):
    medidas, texto = BONS[ident]
    assert _tudo(_pacote(*medidas), texto) == (set(), set()), ident


def test_frase_fixa_da_quinzena():
    p = _pacote({"medida": "fc_repouso", "estado": "poucas_noites", "n": 7, "total": 14}, ident="TP04")
    abertura = "Foram 6 treinos nas 2 semanas, com 365 min e 63,00 km.\nA forma ainda tem poucos dias de histórico.\n"
    texto = abertura + "FC de repouso: 7 de 14 noites com dado nesta quinzena; sem comparação com o normal.\nVocê marcou cansaço em 1 treino."
    assert _tudo(p, texto) == (set(), set())
    # a frase de semana na quinzena (ou com outro total) não é a frase fixa
    assert "recuperacao_forma" in _ia(p, texto.replace("de 14 noites", "de 7 noites").replace("quinzena", "semana"))


def test_frase_fixa_so_com_os_numeros_do_pacote():
    p = _pacote(SONO_POUCAS)
    errada = ABERTURA + "Sono: 4 de 7 noites com dado nesta semana; sem comparação com o normal." + DOR
    assert "recuperacao_forma" in _ia(p, errada) and "numero_fora_do_pacote" in _ia(p, errada)


# ------------------------------------------------------------------ textos ruins da seção 4 (cada um com o código certo)
RUINS = {
    "causa": ((SONO_ABAIXO,), "O sono baixo explica o cansaço nos tiros.", "linguagem_causa"),
    "causa_reflexo": ((SONO_ABAIXO,), "Sono: 6 h 15 min por noite (mediana de 5 noites), reflexo da carga.", "linguagem_causa"),
    "conselho": ((SONO_ABAIXO,), "Durma mais nesta semana e reduza a carga.", "linguagem_conselho"),
    "julgamento": ((VFC_ABAIXO,), "VFC baixa: recuperação ruim.", "linguagem_julgamento"),
    "julgamento_clinico": ((FC_ACIMA,), "A FC de repouso ficou 8 bpm acima do normal de 52 bpm, um quadro preocupante.", "linguagem_julgamento"),
    "dia_e_noite": ((SONO_ABAIXO,), "Dormiu mal na terça e na quarta.", "recuperacao_outro_dia"),
    "noite_anterior": ((SONO_ABAIXO,), "Na noite anterior o sono foi de 6 h 15 min.", "recuperacao_outro_dia"),
    "outra_comparacao": ((FC_ACIMA,), "A FC de repouso subiu 8 bpm em relação à semana passada.", "recuperacao_outra_comparacao"),
    "melhorou": ((SONO_DENTRO,), "O sono melhorou: 7 h 3 min por noite (mediana de 6 noites).", "recuperacao_outra_comparacao"),
    "direcao_invertida": ((FC_ACIMA,), "A FC de repouso ficou 8 bpm abaixo do normal de 52 bpm.", "recuperacao_forma"),
    "dentro_com_aprendendo": ((SONO_DENTRO, VFC_APRENDENDO), "Sono e VFC dentro do normal.", "recuperacao_forma"),
    "comenta_a_falta": ((SONO_POUCAS,), "Como só houve 3 noites com dado, dá para ver que ele dormiu pouco.", "recuperacao_comenta_falta"),
    "nao_usou_o_relogio": ((SONO_POUCAS,), "Sono: 3 de 7 noites com dado nesta semana; não usou o relógio.", "recuperacao_comenta_falta"),
    "numero_fora": ((SONO_DENTRO,), "Sono de 7 h 40 min por noite.", "numero_fora_do_pacote"),
    "contagem_errada": ((SONO_DENTRO,), "Sono: 7 h 3 min por noite (mediana de 5 noites), dentro do normal de 7 h 15 min.", "numero_fora_do_pacote"),
    "medida_trocada": ((SONO_DENTRO, VFC_ABAIXO), "A VFC ficou 7 h 3 min abaixo do normal de 48 ms.", "recuperacao_mistura"),
    "ligada_a_carga": ((FC_ACIMA,), "A FC de repouso ficou 8 bpm acima do normal de 52 bpm, com a carga de 130,0 pontos.", "recuperacao_mistura"),
    "poucas_noites_com_comparacao": ((SONO_POUCAS,), "Sono: dentro do normal, só 3 de 7 noites.", "recuperacao_forma"),
    "medida_sem_dado_citada": ((SONO_DENTRO,), "A FC de repouso ficou 8 bpm acima do normal de 52 bpm.", "recuperacao_sem_pacote"),
    "aprendendo_sem_dizer": ((VFC_APRENDENDO,), "VFC: 43 ms por noite (mediana de 5 noites).", "recuperacao_sem_aprendendo"),
}


@pytest.mark.parametrize("ident", sorted(RUINS))
def test_texto_ruim_reprova_com_o_codigo_certo_na_ia_e_no_rascunho(ident):
    medidas, frase, codigo = RUINS[ident]
    ia, rascunho = _tudo(_pacote(*medidas), ABERTURA + frase + DOR)
    assert codigo in ia, (ident, ia)
    assert codigo in rascunho, (ident, rascunho)


def test_sem_o_bloco_ou_sem_dado_citar_a_recuperacao_reprova():
    texto = ABERTURA + "Sono: 7 h 3 min por noite (mediana de 6 noites), dentro do normal de 7 h 15 min." + DOR
    sem_bloco = copy.deepcopy(TEXTOS["TP02"]["pacote"])
    for p in (sem_bloco, _pacote(estado="sem_dado")):
        assert "recuperacao_sem_pacote" in _ia(p, texto) and "recuperacao_sem_pacote" in _rascunho(p, texto)


def test_texto_sem_recuperacao_nao_e_tocado_com_ou_sem_o_bloco():
    texto = ABERTURA + "A carga foi 130,0 pontos." + DOR
    assert _ia(_pacote(SONO_DENTRO), texto) == set() and _rascunho(_pacote(SONO_DENTRO), texto) == set()


def test_frase_de_treino_ao_lado_da_recuperacao_em_frases_separadas_passa():
    texto = ABERTURA + "Foram 3 treinos. A FC de repouso ficou 8 bpm acima do normal de 52 bpm. A carga foi 130,0 pontos." + DOR
    assert _tudo(_pacote(FC_ACIMA), texto) == (set(), set())


def test_linha_so_com_rotulo_e_valores_nao_reprova_por_verbo_mas_outra_linha_sem_verbo_sim():
    p = _pacote(SONO_DENTRO)
    ok = ABERTURA + "Sono: 7 h 3 min por noite (mediana de 6 noites), dentro do normal de 7 h 15 min." + DOR
    assert "forma_sem_verbo" not in _ia(p, ok)
    ruim = ABERTURA + "Duração de 155 min e carga de 130,0 pontos." + DOR
    assert {"forma_sem_verbo", "forma_sobra_fora_dos_campos"} & _ia(p, ruim)  # com rótulo e texto livre ("Duração"), a @6 diz sobra fora dos campos


def test_pacote_sem_recuperacao_do_treino_nao_muda_na_checagem_de_treino():
    """A `recuperacao` do treino (outro formato) segue pela `checagens_feedback`; a de período é só da `checagens_periodo`."""
    assert fb._recuperacao(["Sem nada."], {}) == set()
