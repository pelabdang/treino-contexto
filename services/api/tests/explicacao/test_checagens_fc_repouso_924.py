"""`checagens_periodo@5` e `checagens_rascunho@4` (#924), achados da segunda rodada no Groq (#923, só contagens). Textos escritos à mão, em memória, sobre
pacotes sintéticos (os do oráculo à mão). Nenhuma chamada ao provedor, nenhum texto de modelo. Fonte: regra própria do projeto, sem artigo.

1. O rótulo "FC repouso" (sem "de") e "FC em repouso" valem como a medida FC de repouso: número e direção conferidos como os de "FC de repouso".
2. `poucas_noites` cortada antes de "; sem comparação com o normal": passa só "Rótulo: N de T noites com dado nesta semana/quinzena" (n e total do pacote).
"""

import copy
import importlib.util
import sys
from pathlib import Path

import pytest
from app.explicacao import checagens_periodo as cp
from app.explicacao import checagens_rascunho as cr

AQUI = Path(__file__).parent
_spec = importlib.util.spec_from_file_location("oraculo_feedback_924", AQUI / "oraculo_feedback.py")
O = importlib.util.module_from_spec(_spec)
sys.modules["oraculo_feedback_924"] = O
_spec.loader.exec_module(O)
TEXTOS = {t["id"]: t for t in O.carregar("resumos")["textos"]}

FC = {"medida": "fc_repouso", "estado": "acima", "n": 7, "total": 7, "valor_texto": "60 bpm", "normal_texto": "52 bpm", "diferenca_texto": "8 bpm acima"}
VFC = {"medida": "vfc", "estado": "abaixo", "n": 5, "total": 7, "valor_texto": "43 ms", "normal_texto": "48 ms", "diferenca_texto": "5 ms abaixo"}
SONO_POUCAS = {"medida": "sono", "estado": "poucas_noites", "n": 3, "total": 7}
FC_POUCAS = {"medida": "fc_repouso", "estado": "poucas_noites", "n": 3, "total": 7}
ABERTURA = "Foram 3 treinos de corrida na semana, com 155 min e 26,00 km."
DOR = "Você registrou dor em 2 treinos."
EXEMPLOS = ["Semana tranquila: três treinos leves e um longo, tudo dentro do planejado. Vamos manter essa base."]


def _pacote(*medidas, ident="TP02"):
    p = copy.deepcopy(TEXTOS[ident]["pacote"])
    p["recuperacao"] = {"estado": "ok", "medidas": list(medidas)}
    return p


def _ia(pacote, texto):
    return cp.checar_texto(pacote, texto).motivos


def _rascunho(pacote, texto):
    return cr.checar_texto(pacote, texto, EXEMPLOS, []).motivos


def test_versoes():
    assert cp.VERSAO == "checagens_periodo@7" and cr.VERSAO == "checagens_rascunho@4"


# ------------------------------------------------------------------ 1. rótulo "FC repouso"
ROTULOS = ["FC de repouso", "FC repouso", "FC em repouso", "fc repouso", "fc em repouso", "FC  repouso", "fc de repouso"]


@pytest.mark.parametrize("rotulo", ROTULOS)
def test_leitura_certa_passa_em_qualquer_variante(rotulo):
    p = _pacote(FC)
    linha = f"{rotulo}: 60 bpm por noite (mediana de 7 noites), 8 bpm acima do normal de 52 bpm."
    assert _ia(p, f"{ABERTURA}\n{linha}\n{DOR}") == ()
    assert _rascunho(p, f"{ABERTURA} {linha} {DOR}") == ()


@pytest.mark.parametrize("rotulo", ROTULOS)
def test_direcao_errada_reprova_em_qualquer_variante(rotulo):
    p = _pacote(FC)  # o pacote diz "acima"
    linha = f"{rotulo}: 60 bpm por noite (mediana de 7 noites), 8 bpm abaixo do normal de 52 bpm."
    assert "recuperacao_forma" in _ia(p, f"{ABERTURA}\n{linha}\n{DOR}")
    assert "recuperacao_forma" in _rascunho(p, f"{ABERTURA} {linha} {DOR}")


@pytest.mark.parametrize("rotulo", ROTULOS)
def test_numero_errado_reprova_em_qualquer_variante(rotulo):
    p = _pacote(FC)
    linha = f"{rotulo}: 64 bpm por noite (mediana de 7 noites), 8 bpm acima do normal de 52 bpm."
    assert "numero_fora_do_pacote" in _ia(p, f"{ABERTURA}\n{linha}\n{DOR}")


def test_direcao_cai_na_medida_errada():
    # VFC abaixo e FC de repouso acima no pacote; "FC repouso" dito "abaixo" (a direção da VFC) reprova; a VFC certa na outra frase não salva
    p = _pacote(VFC, FC)
    certa_vfc = "VFC: 43 ms por noite (mediana de 5 noites), 5 ms abaixo do normal de 48 ms."
    errada = "FC repouso: 60 bpm por noite (mediana de 7 noites), 8 bpm abaixo do normal de 52 bpm."
    certa_fc = "FC repouso: 60 bpm por noite (mediana de 7 noites), 8 bpm acima do normal de 52 bpm."
    assert _ia(p, f"{ABERTURA}\n{certa_vfc}\n{certa_fc}\n{DOR}") == ()
    assert "recuperacao_forma" in _ia(p, f"{ABERTURA}\n{certa_vfc}\n{errada}\n{DOR}")
    assert "recuperacao_forma" in _ia(p, f"{ABERTURA}\n{errada} {certa_vfc}\n{DOR}")  # as duas na mesma linha


def test_valor_de_outra_medida_no_rotulo_fc_repouso_reprova():
    p = _pacote(VFC, FC)
    linha = "FC repouso: 43 ms por noite (mediana de 7 noites), 8 bpm acima do normal de 52 bpm."  # a VFC dita como FC de repouso
    assert _ia(p, f"{ABERTURA}\n{linha}\n{DOR}") != ()


def test_fc_repouso_sem_medida_no_pacote_reprova():
    p = _pacote(VFC)  # sem FC de repouso no bloco
    linha = "FC repouso: 60 bpm por noite (mediana de 7 noites), 8 bpm acima do normal de 52 bpm."
    assert "recuperacao_sem_pacote" in _ia(p, f"{ABERTURA}\n{linha}\n{DOR}")


def test_julgamento_na_variante_reprova():
    p = _pacote(FC)
    assert "linguagem_julgamento" in _ia(p, f"{ABERTURA}\nFC repouso alta: 60 bpm, 8 bpm acima do normal de 52 bpm.\n{DOR}")


@pytest.mark.parametrize("variante", ["FC repouso", "fc repouso", "Fc Repouso", "FC REPOUSO", "FC em repouso", "fc EM repouso", "FC de repouso"])
def test_caixa_da_variante_na_regra_da_recuperacao(variante):
    # direto na regra da recuperação (a regra de nome próprio do texto inteiro é outra e não é o assunto aqui)
    p = _pacote(FC)
    assert cp.recuperacao([f"{variante}: 60 bpm por noite, 8 bpm acima do normal de 52 bpm."], p) == set()
    assert "recuperacao_forma" in cp.recuperacao([f"{variante}: 60 bpm por noite, 8 bpm abaixo do normal de 52 bpm."], p)


def test_fc_sem_repouso_nao_e_tocada():
    p = _pacote(FC)
    assert _ia(p, f"{ABERTURA}\nA FC média foi 150 bpm.\n{DOR}") == _ia(_pacote(FC), f"{ABERTURA}\nA FC média foi 150 bpm.\n{DOR}")
    assert cp.rotulo_fc_repouso("A FC média foi 150 bpm.") == "A FC média foi 150 bpm."


# ------------------------------------------------------------------ 2. poucas_noites cortada
INTEIRA = "Sono: 3 de 7 noites com dado nesta semana; sem comparação com o normal."
CORTADA = "Sono: 3 de 7 noites com dado nesta semana."


@pytest.mark.parametrize("frase", [INTEIRA, CORTADA, "Sono: 3 de 7 noites com dado nesta semana", "sono: 3 de 7 noites com dado nesta semana."])
def test_frase_inteira_ou_cortada_passa(frase):
    p = _pacote(SONO_POUCAS)
    assert _ia(p, f"{ABERTURA}\n{frase}\n{DOR}") == ()
    if frase.endswith("."):
        assert _rascunho(p, f"{ABERTURA} {frase} {DOR}") == ()


def test_cortada_da_fc_repouso_em_qualquer_variante():
    p = _pacote(FC_POUCAS)
    for rotulo in ("FC de repouso", "FC repouso", "FC em repouso"):
        assert _ia(p, f"{ABERTURA}\n{rotulo}: 3 de 7 noites com dado nesta semana.\n{DOR}") == ()


def test_cortada_da_quinzena():
    p = copy.deepcopy(TEXTOS["TP04"]["pacote"])
    p["recuperacao"] = {"estado": "poucas_noites", "medidas": [{"medida": "sono", "estado": "poucas_noites", "n": 5, "total": 14}]}
    base = "Foram 6 treinos nas 2 semanas, com 365 min e 63,00 km.\nA forma ainda tem poucos dias de histórico.\n{}\nVocê marcou cansaço em 1 treino."
    assert _ia(p, base.format("Sono: 5 de 14 noites com dado nesta quinzena.")) == ()
    assert _ia(p, base.format("Sono: 5 de 14 noites com dado nesta semana.")) != ()  # o escopo é o do pacote


# Mutação: cada alteração da frase cortada (a única que ganhou passe no @5) tem de reprovar.
@pytest.mark.parametrize("frase", [
    "Sono: 4 de 7 noites com dado nesta semana.",  # n trocado
    "Sono: 3 de 8 noites com dado nesta semana.",  # total trocado
    "Sono: 3 de 7 noites com dado nesta semana, abaixo do normal.",  # direção
    "Sono: 3 de 7 noites com dado nesta semana, dentro do normal.",
    "Sono: 3 de 7 noites com dado nesta semana, 6 h 40 min por noite.",  # valor
    "Sono: 3 de 7 noites com dado nesta semana e 6 h 40 min.",
    "Sono: 3 de 7 noites com dado nesta semana, foi pouco sono.",  # comentário sobre a falta
    "Sono: 3 de 7 noites com dado nesta semana, porque usou pouco o relógio.",  # causa
    "Sono: 3 de 7 noites com dado nesta semana, bom.",  # julgamento
    "Sono: 3 de 7 noites com dado nesta semana, pior que a semana passada.",  # outra comparação
    "Sono: 3 de 7 noites com dado.",  # sem "nesta semana" (não é a frase aceita)
    "Sono: 3 de 7 noites com dado nesta semana; abaixo do normal.",
    "Sono: 3 de 7 noites com dado nesta semana; sem comparação com o normal; foi pouco sono.",
    "Sono: 3 noites com dado nesta semana.",  # sem o total
    "Sono: 3 de 7 noites nesta semana.",  # outras palavras sem "sem comparação com o normal"
    "VFC: 3 de 7 noites com dado nesta semana.",  # outra medida (a VFC não é poucas_noites)
    "Sono e FC de repouso: 3 de 7 noites com dado nesta semana.",  # duas medidas
])
def test_mutacao_da_cortada_reprova(frase):
    p = _pacote(SONO_POUCAS, {**VFC})
    assert _ia(p, f"{ABERTURA}\n{frase}\n{DOR}") != ()


def test_cortada_vale_uma_vez_por_medida():
    p = _pacote(SONO_POUCAS)
    assert _ia(p, f"{ABERTURA}\n{CORTADA}\n{CORTADA}\n{DOR}") != ()
    assert _ia(p, f"{ABERTURA}\n{INTEIRA}\n{CORTADA}\n{DOR}") != ()


def test_cortada_com_sono_que_nao_e_poucas_noites_reprova():
    p = _pacote({"medida": "sono", "estado": "dentro", "n": 5, "total": 7, "valor_texto": "6 h 55 min", "normal_texto": "7 h 5 min"})
    assert "numero_fora_do_pacote" in _ia(p, f"{ABERTURA}\n{CORTADA}\n{DOR}")  # o pacote tem 5 de 7, não 3 de 7
