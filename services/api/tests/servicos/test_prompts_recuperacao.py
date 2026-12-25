"""Prompts de período com a recuperação (#897; adendo 3 da ADR 0019, seções 4 e 5): `feedback_periodo_prompt@4` e `rascunho_prompt@4`.

Lição da #878: antes de o prompt mandar uma frase, ela passa pelas checagens em memória (`checagens_periodo@4`, `checagens_rascunho@3`) sobre um pacote
com o bloco `recuperacao`. Pacotes e valores sintéticos, os do oráculo à mão (docs/metricas/recuperacao-periodo.md). Nenhuma chamada ao provedor."""

import copy
import importlib.util
import sys
from pathlib import Path

import pytest
from app.explicacao import checagens_periodo as cp
from app.explicacao import checagens_rascunho as cr
from app.llm import limites_feedback as lim
from app.llm import prompt_periodo, prompt_rascunho

AQUI = Path(__file__).parents[1] / "explicacao"
_spec = importlib.util.spec_from_file_location("oraculo_feedback_897", AQUI / "oraculo_feedback.py")
O = importlib.util.module_from_spec(_spec)
sys.modules["oraculo_feedback_897"] = O
_spec.loader.exec_module(O)
TEXTOS = {t["id"]: t for t in O.carregar("resumos")["textos"]}

SONO_DENTRO = {"medida": "sono", "estado": "dentro", "n": 6, "total": 7, "valor_texto": "7 h 3 min", "normal_texto": "7 h 15 min"}
VFC_ABAIXO = {"medida": "vfc", "estado": "abaixo", "n": 5, "total": 7, "valor_texto": "43 ms", "normal_texto": "48 ms", "diferenca_texto": "5 ms abaixo"}
VFC_APRENDENDO = {"medida": "vfc", "estado": "aprendendo", "n": 5, "total": 7, "valor_texto": "43 ms"}
FC_POUCAS = {"medida": "fc_repouso", "estado": "poucas_noites", "n": 3, "total": 7}
SONO_POUCAS = {"medida": "sono", "estado": "poucas_noites", "n": 3, "total": 7}

ABERTURA = "Foram 3 treinos de corrida na semana, com 155 min e 26,00 km.\n"  # TP02, com dor em 2 treinos
DOR = "\nVocê registrou dor em 2 treinos."


def _pacote(*medidas, ident="TP02"):
    p = copy.deepcopy(TEXTOS[ident]["pacote"])
    p["recuperacao"] = {"estado": "ok", "medidas": list(medidas)}
    return p


def test_versoes_e_tetos():
    assert prompt_periodo.VERSAO == "feedback_periodo_prompt@4" and prompt_rascunho.VERSAO == "rascunho_prompt@4"
    assert len(prompt_periodo.TEXTO) <= lim.PROMPT_MAX_CARACTERES and len(prompt_rascunho.TEXTO) <= lim.PROMPT_MAX_CARACTERES


@pytest.mark.parametrize("prompt", [prompt_periodo.TEXTO, prompt_rascunho.TEXTO], ids=["botao", "rascunho"])
def test_a_secao_da_recuperacao_diz_o_que_o_adendo_manda(prompt):
    for trecho in ('"fatos.recuperacao"', '_texto"', '"estado"', "ainda sem o normal para comparar",
                   "Sono: N de T noites com dado nesta semana; sem comparação com o normal.", "causa, conselho, julgamento nem outra comparação", '"quinzena" na quinzena'):
        assert trecho in prompt, trecho
    assert "outro dia" not in prompt and "ontem" not in prompt  # nenhum exemplo de noite ou dia, nem como contraexemplo


def test_o_botao_nao_proibe_mais_o_ha_e_o_modelo_do_prompt_e_o_que_as_checagens_aceitam():
    assert 'nunca "há"' not in prompt_periodo.TEXTO and "Não há série de forma." in prompt_periodo.TEXTO
    modelo = "Sono: 7 h 3 min por noite, dentro do normal de 7 h 15 min."  # `@4` (#916): sem a "mediana de 6 noites", para caber nos 4.000 caracteres
    assert modelo in prompt_periodo.TEXTO
    p = _pacote(SONO_DENTRO)
    assert not cp.checar_texto(p, ABERTURA + modelo + DOR).motivos
    assert not cr.checar_texto(p, ABERTURA + modelo + DOR).motivos


def test_o_prompt_do_botao_diz_6_mais_uma_linha_por_medida_e_o_dois_em_algarismos():
    assert "mais 1 por medida da recuperação" in prompt_periodo.TEXTO and '"2 treinos", não "dois"' in prompt_periodo.TEXTO
    assert "cada medida numa frase própria, com ponto final" in prompt_rascunho.TEXTO and 'copie "Sono: N de T' in prompt_rascunho.TEXTO
    assert 'copie "Sono: N de T' in prompt_periodo.TEXTO


# As frases que o prompt manda, preenchidas com o pacote, nas checagens em memória (a IA do atleta e o rascunho do professor).
FRASES = {
    "valor_e_normal": ((SONO_DENTRO,), "Sono: 7 h 3 min por noite (mediana de 6 noites), dentro do normal de 7 h 15 min."),
    "diferenca": ((VFC_ABAIXO,), "A VFC ficou 5 ms abaixo do normal de 48 ms."),
    "aprendendo": ((VFC_APRENDENDO,), "VFC: 43 ms por noite (mediana de 5 noites), ainda sem o normal para comparar."),
    "poucas_noites_sono": ((SONO_POUCAS,), "Sono: 3 de 7 noites com dado nesta semana; sem comparação com o normal."),
    "poucas_noites_fc": ((FC_POUCAS,), "FC de repouso: 3 de 7 noites com dado nesta semana; sem comparação com o normal."),
    "resultado_e_recuperacao_separados": ((SONO_DENTRO,), "A carga foi 130,0 pontos. Sono: 7 h 3 min por noite (mediana de 6 noites), dentro do normal de 7 h 15 min."),
    "ausencia_com_ha": ((), "Não há série de forma."),
}


@pytest.mark.parametrize("ident", sorted(FRASES))
def test_frases_do_prompt_passam_nas_checagens_de_ia_e_de_rascunho(ident):
    medidas, frase = FRASES[ident]
    p = _pacote(*medidas)
    if ident == "ausencia_com_ha":  # "Não há série de forma." é a frase para forma sem série: com a forma calculada, a @6 a reprova por campo
        p["forma"] = {"versao": "serie_carga@2", "estado": "sem_serie"}
    texto = ABERTURA + frase + DOR
    assert cp.checar_texto(p, texto).motivos == (), (ident, cp.checar_texto(p, texto).motivos)
    assert cr.checar_texto(p, texto).motivos == (), (ident, cr.checar_texto(p, texto).motivos)


def test_frase_fixa_da_quinzena_do_prompt():
    p = copy.deepcopy(TEXTOS["TP04"]["pacote"])
    p["recuperacao"] = {"estado": "ok", "medidas": [{"medida": "sono", "estado": "poucas_noites", "n": 7, "total": 14}]}
    texto = ("Foram 6 treinos nas 2 semanas, com 365 min e 63,00 km.\nA forma ainda tem poucos dias de histórico.\n"
             "Sono: 7 de 14 noites com dado nesta quinzena; sem comparação com o normal.\nVocê marcou cansaço em 1 treino.")
    assert cp.frase_poucas_noites("sono", 7, 14, "quinzena") in texto
    assert cp.checar_texto(p, texto).motivos == () and cr.checar_texto(p, texto).motivos == ()


def test_o_pedido_com_o_bloco_leva_so_o_que_o_prompt_diz_e_o_prompt_cabe_com_o_pacote_maximo():
    from app.explicacao import fatos_periodo as fp
    from app.servicos import feedback_ia_periodo as fip

    pacote = _pacote(SONO_DENTRO, VFC_ABAIXO)
    pedido = fip.montar_pedido(pacote)
    assert pedido.sistema == prompt_periodo.TEXTO and pedido.usuario == {"fatos": pacote}
    assert "recuperacao" in fp.ORDEM_DAS_CHAVES
    tokens = (len(prompt_periodo.TEXTO) + lim.PACOTE_MAX_CARACTERES) / 3.3 + 1200
    assert tokens < 8000
