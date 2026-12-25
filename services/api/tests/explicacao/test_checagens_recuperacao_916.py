"""Ajustes das checagens depois da rodada da #901 (#916): `checagens_periodo@4` e `checagens_rascunho@3`. Textos candidatos escritos à mão, em memória,
bons e ruins, sobre pacotes sintéticos (os do oráculo à mão, docs/metricas/recuperacao-periodo.md). Nenhuma chamada ao provedor, nenhum texto de modelo.

O que a rodada reprovou (contagens em docs/modulos/camada-llm.md) e o que muda aqui:
- `forma_linhas` no botão: 7 linhas contra o teto de 6; agora 6 mais o número de medidas do bloco.
- `recuperacao_forma` em `poucas_noites`: a frase pronta reescrita; agora passa se disser só n, total e "sem comparação com o normal".
- `linguagem_conselho` no rascunho: "recuperação" está na lista de conselho do treino; no período o substantivo sozinho não é conselho.
- `nome_fora_do_pacote` no rascunho: "; Sono: ..." (rótulo com maiúscula depois de ponto e vírgula); e o ";" separa frases (`recuperacao_mistura`).
Fonte: regra própria do projeto, sem artigo.
"""

import copy
import importlib.util
import sys
from pathlib import Path

import pytest
from app.explicacao import checagens_periodo as cp
from app.explicacao import checagens_rascunho as cr
from app.llm import prompt_periodo, prompt_rascunho

AQUI = Path(__file__).parent
_spec = importlib.util.spec_from_file_location("oraculo_feedback_916", AQUI / "oraculo_feedback.py")
O = importlib.util.module_from_spec(_spec)
sys.modules["oraculo_feedback_916"] = O
_spec.loader.exec_module(O)
TEXTOS = {t["id"]: t for t in O.carregar("resumos")["textos"]}

SONO = {"medida": "sono", "estado": "dentro", "n": 5, "total": 7, "valor_texto": "6 h 55 min", "normal_texto": "7 h 5 min"}
VFC = {"medida": "vfc", "estado": "abaixo", "n": 5, "total": 7, "valor_texto": "43 ms", "normal_texto": "48 ms", "diferenca_texto": "5 ms abaixo"}
FC = {"medida": "fc_repouso", "estado": "acima", "n": 7, "total": 7, "valor_texto": "60 bpm", "normal_texto": "52 bpm", "diferenca_texto": "8 bpm acima"}
SONO_POUCAS = {"medida": "sono", "estado": "poucas_noites", "n": 3, "total": 7}
VFC_POUCAS = {"medida": "vfc", "estado": "poucas_noites", "n": 3, "total": 7}
ABERTURA = "Foram 3 treinos de corrida na semana, com 155 min e 26,00 km."  # TP02, com dor em 2 treinos
DOR = "Você registrou dor em 2 treinos."
EXEMPLOS = ["Semana tranquila: três treinos leves e um longo, tudo dentro do planejado. Vamos manter essa base."]


def _pacote(*medidas, ident="TP02"):
    p = copy.deepcopy(TEXTOS[ident]["pacote"])
    if medidas:
        p["recuperacao"] = {"estado": "ok", "medidas": list(medidas)}
    return p


def _ia(pacote, texto):
    return cp.checar_texto(pacote, texto).motivos


def _rascunho(pacote, texto):
    return cr.checar_texto(pacote, texto, EXEMPLOS, []).motivos


def test_versoes():
    assert cp.VERSAO == "checagens_periodo@7" and cr.VERSAO == "checagens_rascunho@4"
    assert prompt_periodo.VERSAO == "feedback_periodo_prompt@4" and prompt_rascunho.VERSAO == "rascunho_prompt@4"


# ------------------------------------------------------------------ 1. linhas do botão
LINHAS_SONO = "Sono: 6 h 55 min por noite (mediana de 5 noites), dentro do normal de 7 h 5 min."
LINHAS_VFC = "VFC: 43 ms por noite (mediana de 5 noites), 5 ms abaixo do normal de 48 ms."
LINHAS_FC = "FC de repouso: 60 bpm por noite (mediana de 7 noites), 8 bpm acima do normal de 52 bpm."


def test_seis_linhas_mais_uma_por_medida():
    p = _pacote(SONO, VFC, FC)
    base = [ABERTURA, "A carga foi 130,0 pontos.", "A forma ficou com CTL 30,0.", "A carga pela PSE foi 660 UA.", DOR, "Você marcou calor em 1 treino."]
    assert len(base) == 6
    assert _ia(p, "\n".join(base)) == ()  # 6 linhas, como antes
    assert _ia(p, "\n".join(base + [LINHAS_SONO, LINHAS_VFC, LINHAS_FC])) == ()  # 9 = 6 + 3 medidas
    assert "forma_linhas" in _ia(p, "\n".join(base + [LINHAS_SONO, LINHAS_VFC, LINHAS_FC, "Foram 3 treinos."]))  # 10
    assert "forma_linhas" in _ia(_pacote(SONO), "\n".join(base + [LINHAS_SONO, LINHAS_SONO]))  # 8 com 1 medida


def test_sem_o_bloco_o_teto_continua_6():
    sete = [ABERTURA, "A carga foi 130,0 pontos.", "A carga pela PSE foi 660 UA.", DOR, "Você marcou calor em 1 treino.", "Foram 3 treinos.", "Foram 3 treinos."]
    assert "forma_linhas" in _ia(_pacote(), "\n".join(sete))
    assert "forma_linhas" not in _ia(_pacote(), "\n".join(sete[:6]))


def test_o_teto_de_caracteres_nao_muda():
    p = _pacote(SONO, VFC, FC)
    longa = "Sono: 6 h 55 min por noite (mediana de 5 noites), dentro do normal de 7 h 5 min" + ", " + "x" * 80 + "."
    assert "forma_tamanho_linha" in _ia(p, "\n".join([ABERTURA, longa, DOR]))


# ------------------------------------------------------------------ 2. "recuperação" não é conselho no período
def test_recuperacao_como_substantivo_passa_no_botao_e_no_rascunho():
    p = _pacote(SONO)
    texto = f"{ABERTURA}\nSobre a recuperação, o sono ficou em 6 h 55 min por noite, dentro do normal de 7 h 5 min.\n{DOR}"
    assert _ia(p, texto) == ()
    assert _rascunho(p, f"{ABERTURA} A recuperação da semana: o sono ficou em 6 h 55 min, dentro do normal de 7 h 5 min.") == ()


@pytest.mark.parametrize("frase,codigo", [
    ("Priorize a recuperação.", "linguagem_conselho"), ("Recomendo cuidar da recuperação.", "linguagem_conselho"),
    ("Descanse mais.", "linguagem_conselho"), ("Foi uma boa recuperação.", "linguagem_julgamento"),
    ("A recuperação foi ruim.", "linguagem_culpa"), ("O atleta está bem recuperado.", "linguagem_julgamento"),
])
def test_conselho_e_julgamento_de_verdade_continuam_reprovando(frase, codigo):
    p = _pacote(SONO)
    assert codigo in _ia(p, f"{ABERTURA}\n{frase}\n{DOR}")
    assert codigo in _rascunho(p, f"{ABERTURA} {frase} {DOR}")


def test_recuperacao_sem_medida_no_pacote_reprova():
    p = _pacote()
    assert "recuperacao_sem_pacote" in _ia(p, f"{ABERTURA}\nA recuperação ficou dentro do esperado.\n{DOR}")
    assert "recuperacao_sem_pacote" in _rascunho(p, f"{ABERTURA} A recuperação da semana foi estável.")


# ------------------------------------------------------------------ 3. rótulo em maiúscula e frases do rascunho
def test_rotulo_depois_de_ponto_e_virgula_nao_e_nome_proprio():
    p = _pacote(SONO)
    assert _rascunho(p, f"{ABERTURA} Sono: 6 h 55 min por noite (mediana de 5 noites), dentro do normal de 7 h 5 min.") == ()
    juntos = f"{ABERTURA[:-1]}; Sono: 6 h 55 min por noite (mediana de 5 noites), dentro do normal de 7 h 5 min."
    assert _rascunho(p, juntos) == ()  # o ";" separa a frase do treino da frase do sono (sem `recuperacao_mistura`)
    assert _ia(p, f"{ABERTURA}\n{LINHAS_SONO}\n{DOR}") == ()


def test_nome_proprio_de_verdade_continua_reprovando():
    p = _pacote(SONO)
    assert "nome_fora_do_pacote" in _rascunho(p, f"{ABERTURA} Foi uma semana boa para Carlos, que dormiu bem.")
    assert "nome_fora_do_pacote" in _rascunho(p, f"{ABERTURA[:-1]}, no Ibirapuera.")
    assert "nome_fora_do_pacote" in _ia(p, f"{ABERTURA}\nO treino foi em Curitiba.\n{DOR}")


def test_medida_na_mesma_frase_do_treino_continua_reprovando():
    p = _pacote(SONO)
    assert "recuperacao_mistura" in _rascunho(p, f"{ABERTURA[:-1]}, e o sono ficou em 6 h 55 min, dentro do normal de 7 h 5 min.")


# ------------------------------------------------------------------ 4. poucas_noites: frase pronta e frase reescrita
FIXA = "Sono: 3 de 7 noites com dado nesta semana; sem comparação com o normal."


@pytest.mark.parametrize("frase", [
    FIXA,
    "O sono teve 3 de 7 noites com dado, sem comparação com o normal.",
    "Sono: 3 de 7 noites com dado; sem comparação com o normal.",
    "Só 3 de 7 noites do sono tiveram dado, sem comparação com o normal.",
])
def test_poucas_noites_frase_pronta_ou_reescrita_passa(frase):
    p = _pacote(SONO_POUCAS)
    assert _ia(p, f"{ABERTURA}\n{frase}\n{DOR}") == ()
    assert _rascunho(p, f"{ABERTURA} {frase} {DOR}") == ()


@pytest.mark.parametrize("frase", [
    "O sono teve 3 de 7 noites com dado, 6 h 40 min por noite, sem comparação com o normal.",  # valor
    "O sono teve 4 de 7 noites com dado, sem comparação com o normal.",  # n trocado
    "O sono teve 3 de 8 noites com dado, sem comparação com o normal.",  # total trocado
    "O sono teve 3 de 7 noites com dado.",  # sem "sem comparação com o normal"
    "O sono teve 3 de 7 noites com dado, abaixo do normal.",  # direção
    "O sono teve 3 de 7 noites com dado, sem comparação com o normal, porque ele dormiu pouco.",  # causa e comentário
    "Sono: 3 de 7 noites com dado nesta semana; sem comparação com o normal; foi pouco sono.",  # comentário sobre a falta
    "O sono teve poucas noites com dado.",  # nem n nem total
])
def test_poucas_noites_com_valor_direcao_ou_comentario_continua_reprovando(frase):
    p = _pacote(SONO_POUCAS)
    assert _ia(p, f"{ABERTURA}\n{frase}\n{DOR}") != ()
    assert _rascunho(p, f"{ABERTURA} {frase} {DOR}") != ()


def test_poucas_noites_de_duas_medidas_na_mesma_frase_reprova():
    p = _pacote(SONO_POUCAS, VFC_POUCAS)
    assert "recuperacao_forma" in _ia(p, f"{ABERTURA}\nSono e VFC: 3 de 7 noites com dado nesta semana; sem comparação com o normal.\n{DOR}")


def test_poucas_noites_de_outra_medida_do_pacote_nao_vale():
    p = _pacote(SONO, VFC_POUCAS)  # o sono tem valor; só a VFC é poucas_noites
    assert "numero_fora_do_pacote" in _ia(p, f"{ABERTURA}\nO sono teve 3 de 7 noites com dado, sem comparação com o normal.\n{DOR}")  # o sono tem 5 de 7


def test_quinzena_poucas_noites_reescrita():
    p = copy.deepcopy(TEXTOS["TP04"]["pacote"])
    p["recuperacao"] = {"estado": "poucas_noites", "medidas": [{"medida": "sono", "estado": "poucas_noites", "n": 5, "total": 14}]}
    texto = ("Foram 6 treinos nas 2 semanas, com 365 min e 63,00 km.\nA forma ainda tem poucos dias de histórico.\n"
             "O sono teve 5 de 14 noites com dado nesta quinzena, sem comparação com o normal.\nVocê marcou cansaço em 1 treino.")
    assert _ia(p, texto) == () and _rascunho(p, texto.replace("\n", " ")) == ()


# ------------------------------------------------------------------ o que continua igual
def test_as_frases_do_prompt_seguem_passando():
    p = _pacote(SONO, VFC)
    assert _ia(p, f"{ABERTURA}\n{LINHAS_SONO}\n{LINHAS_VFC}\n{DOR}") == ()
    assert "recuperacao_forma" in _ia(p, f"{ABERTURA}\nSono: 6 h 55 min por noite, acima do normal de 7 h 5 min.\n{DOR}")  # direção invertida
    assert "numero_fora_do_pacote" in _ia(p, f"{ABERTURA}\nSono: 8 h por noite (mediana de 5 noites), dentro do normal de 7 h 5 min.\n{DOR}")


def test_ponto_e_virgula_que_continua_a_medida_nao_separa():
    p = _pacote(SONO_POUCAS)
    assert "recuperacao_comenta_falta" in _ia(p, f"{ABERTURA}\nSono: 3 de 7 noites com dado nesta semana; não usou o relógio.\n{DOR}")
    assert "recuperacao_comenta_falta" in _rascunho(p, f"{ABERTURA} Sono: 3 de 7 noites com dado nesta semana; não usou o relógio.")
