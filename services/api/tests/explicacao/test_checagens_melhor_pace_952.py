"""#952 (Meta 21, `checagens_feedback@11`, `checagens_periodo@7`, `forma_campos@2`): "melhor pace", "FC do melhor tiro" e os tipos da semana padrão.

A `@10` lia "melhor pace" como `pace` (pace médio), que o pacote do intervalado não traz, e reprovava texto certo que a `@9` aprovava. Textos escritos à mão sobre os
pacotes sintéticos do corpus (`f02`, intervalado; `f01`, leve; `tp02`, período); sem Groq, sem texto de modelo, sem dado real.
"""

import json
from pathlib import Path

import pytest
from app.explicacao import checagens as fb
from app.explicacao import checagens_periodo as cp
from app.explicacao import forma_campos as ff

PACOTES = json.loads((Path(__file__).parent / "fixtures" / "forma" / "pacotes.json").read_text(encoding="utf-8"))
RESTO = "\nA FC média foi 158 bpm, dentro do seu normal.\nForam 9,50 km em 52 min."
CAMPO = "forma_campo_nao_sustentado"


def treino(linha, pacote="f02"):
    if pacote != "f02":  # f01 é só para a linha: o leitor de campos, sem as regras de tamanho do texto
        return ff.ler_linha(PACOTES[pacote], linha).motivos
    return fb.checar_texto(PACOTES[pacote], linha + RESTO).motivos


def test_o_texto_da_issue_passa():
    texto = "O melhor pace foi 4:22/km, fora do seu normal, 19 s/km mais lento que a mediana de 4:03/km." + RESTO
    assert fb.checar_texto(PACOTES["f02"], texto).motivos == ()
    assert treino("O melhor pace foi 4:22/km.") == ()


@pytest.mark.parametrize("rotulo", ["O melhor pace", "O pace do melhor tiro", "Seu melhor tiro", "Melhor pace"])
def test_variantes_do_rotulo_do_melhor_pace_valem_o_valor_do_pacote(rotulo):
    assert treino(f"{rotulo} foi 4:22/km.") == ()
    # a mediana não é o valor, o pace médio de outro treino não existe aqui, e o estado do pacote é "fora"
    assert treino(f"{rotulo} foi 4:03/km.") == (CAMPO,)
    assert CAMPO in treino(f"{rotulo} foi 5:44/km.")
    assert CAMPO in treino(f"{rotulo} foi 4:22/km, dentro do seu normal.")
    assert CAMPO in treino(f"{rotulo} foi 4:22/km, 20 s/km mais lento que a mediana de 4:03/km.")
    assert CAMPO in treino(f"{rotulo} foi 4:22/km, 19 s/km mais lento que a mediana de 4:22/km.")


@pytest.mark.parametrize("rotulo", ["A FC do melhor tiro", "A FC no melhor tiro"])
def test_fc_do_melhor_tiro_confere_com_a_propria_medida(rotulo):
    assert treino(f"{rotulo} foi 171 bpm, perto da mediana de 172 bpm.") == ()
    assert CAMPO in treino(f"{rotulo} foi 158 bpm.")  # a FC média, não a do melhor tiro
    assert CAMPO in treino(f"{rotulo} foi 172 bpm.")  # a mediana, não o valor
    assert CAMPO in treino(f"{rotulo} foi 171 bpm, fora do seu normal.")  # o estado é "dentro"


def test_linha_de_rotulo_sem_verbo_do_intervalado_passa_e_a_errada_reprova():
    assert treino("Pace do melhor tiro: 4:22/km, fora do seu normal.") == ()
    assert treino("FC do melhor tiro: 171 bpm, perto da mediana de 172 bpm.") == ()
    assert CAMPO in treino("Pace do melhor tiro: 4:22/km, perto da mediana de 4:03/km.")  # perto da mediana = dentro; o estado é fora
    assert treino("Melhor pace: 4:22/km, bem lento.") != ()  # sobra


def test_melhor_pace_num_treino_sem_essa_medida_reprova():
    # o leve (f01) só tem pace médio, FC média e carga por hora: "melhor pace" e "FC do melhor tiro" não existem
    assert CAMPO in treino("O melhor pace foi 5:44/km.", "f01")
    assert CAMPO in treino("A FC do melhor tiro foi 146 bpm.", "f01")
    assert treino("Seu pace médio foi 5:44/km.", "f01") == ()
    assert CAMPO in treino("Seu pace médio foi 4:22/km.")  # o intervalado não tem pace médio


PERIODO = "Foram 3 treinos de corrida na semana, com 155 min e 26,00 km.\n{linha}\nVocê registrou dor em 2 treinos."


@pytest.mark.parametrize("linha,ok", [
    ("Leves: previsto 1, feito 2.", True), ("Longos: previsto 1, feito 1.", True), ("Intervalados: previsto 1, feito 0.", True),
    ("Leves: previsto 1, feito 1.", False), ("Longos: previsto 1, feito 2.", False), ("Longos: previsto 1, feito 0.", False),
    ("Intervalados: previsto 1, feito 1.", False), ("Intervalados: previsto 2, feito 0.", False), ("Moderados: previsto 1, feito 1.", False),
])
def test_tipos_da_semana_padrao_conferem_o_par_do_proprio_tipo(linha, ok):
    motivos = cp.checar_texto(PACOTES["tp02"], PERIODO.format(linha=linha)).motivos
    assert (motivos == ()) == ok, motivos
    if not ok:
        assert CAMPO in motivos


def test_tipo_no_meio_da_frase_nao_e_rotulo():
    # "treino moderado: 3 de 8 treinos" (aprendendo) não vira o rótulo "Moderados:"
    r = ff.ler_linha(PACOTES["f03"], "Ainda aprendendo o seu normal em treino moderado: 3 de 8 treinos.")
    assert r.motivos == () and not any(c.medida == "tipo:moderado" for c in r.campos)


def test_versoes_da_952():
    assert (ff.VERSAO, fb.VERSAO, cp.VERSAO) == ("forma_campos@2", "checagens_feedback@11", "checagens_periodo@7")


def test_mais_rapido_no_lugar_de_mais_lento_reprova_no_melhor_pace_e_no_pace_medio():  # revisão da Duda (#954)
    assert treino("O melhor pace foi 4:22/km, 19 s/km mais rápido que a mediana de 4:03/km.") != ()
    assert treino("O melhor pace foi 4:22/km, 19 s/km mais lento que a mediana de 4:03/km.") == ()
    assert CAMPO in treino("O pace médio foi 4:22/km, 19 s/km mais rápido que a mediana de 4:03/km.")


def test_artigo_antes_do_rotulo_de_tipo_da_semana_padrao():
    for linha, ok in (("Os leves: previsto 1, feito 2.", True), ("Os leves: previsto 1, feito 1.", False), ("Os longos: previsto 1, feito 1.", True)):
        assert (cp.checar_texto(PACOTES["tp02"], PERIODO.format(linha=linha)).motivos == ()) == ok, linha
