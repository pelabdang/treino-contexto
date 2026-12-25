"""Revisão do PR #954 (Duda): textos sintéticos sobre melhor pace, FC do melhor tiro e tipos da semana padrão (certos, errados, trocados entre tipos).

Pacotes de `fixtures/forma/pacotes.json`: f02 (intervalado: melhor pace 4:22 fora, mediana 4:03, 19 s/km mais lento; FC do melhor tiro 171, mediana 172, dentro; FC média 158)
e tp02 (semana padrão: leve 1/2, intervalado 1/0, longo 1/1). `xfail` estrito = lacuna conhecida: se alguém corrigir, o teste avisa para tirar a marca.
Sem dado real, sem Groq.
"""

import json
from pathlib import Path

import pytest
from app.explicacao import checagens as fb
from app.explicacao import checagens_periodo as cp

PACOTES = json.loads((Path(__file__).parent / "fixtures" / "forma" / "pacotes.json").read_text(encoding="utf-8"))
FIM_TREINO = "A FC média foi 158 bpm, dentro do seu normal.\nForam 9,50 km em 52 min."
SEMANA = "Foram 3 treinos de corrida na semana, com 155 min e 26,00 km.\n{}\nVocê registrou dor em 2 treinos."
MEDIANA = ", 19 s/km mais lento que a mediana de 4:03/km."

XFAIL = {
    "a07": "#954: 'mais rápido' no lugar de 'mais lento' no melhor pace não é conferido (a @10 reprovava por acidente; o pace médio já tinha a lacuna)",
    "c01": "#954: 'Os leves: previsto 1, feito 2.' aprovava na @10 e a âncora de início de linha da @11 reprova (falso reprovado)",
}

# (id, alvo, pacote, linha variável, aprova?). Treino: a linha vem antes de FIM_TREINO; semana: a linha entra no meio de SEMANA.
CASOS = [
    ("a01", "f", "f02", "O melhor pace foi 4:22/km, fora do seu normal" + MEDIANA, True),
    ("a02", "f", "f02", "Melhor tiro: 4:22/km, fora do seu normal.", True),
    ("a03", "f", "f02", "Melhor tiro: 4:03/km, fora do seu normal.", False),
    ("a04", "f", "f02", "O pace do melhor tiro foi 4:22/km.", True),
    ("a05", "f", "f02", "O pace do melhor tiro foi 4:30/km.", False),
    ("a06", "f", "f02", "O melhor pace foi 4:22/km, dentro do seu normal.", False),
    ("a07", "f", "f02", "O melhor pace foi 4:22/km, 19 s/km mais rápido que a mediana de 4:03/km.", False),
    ("a08", "f", "f02", "O melhor pace foi 4:22/km" + MEDIANA, True),
    ("a09", "f", "f02", "O melhor pace foi 4:22/km, 25 s/km mais lento que a mediana de 4:03/km.", False),
    ("a11", "f", "f02", "FC do melhor tiro: 171 bpm, fora do seu normal.", False),
    ("a12", "f", "f02", "FC do melhor tiro: 158 bpm, dentro do seu normal.", False),
    ("a13", "f", "f02", "A FC do melhor tiro foi 171 bpm, perto da mediana de 172 bpm.", True),
    ("a14", "f", "f02", "A FC do melhor tiro foi 171 bpm, perto da mediana de 157 bpm.", False),
    ("a15", "f", "f02", "FC do melhor tiro: 4:22/km.", False),
    ("a16", "f", "f02", "O melhor pace foi 171 bpm.", False),
    ("a20", "f", "f02", "Seu pace médio foi 4:22/km, fora do seu normal.", False),
    ("a21", "f", "f02", "Melhor pace: 4:22/km.", True),
    ("a22", "f", "f02", "Melhor pace: 4:21/km.", False),
    ("a23", "f", "f01", "O melhor pace foi 4:22/km, fora do seu normal.", False),
    ("b01", "p", "tp02", "Longos: previsto 1, feito 1.", True),
    ("b02", "p", "tp02", "Longos: previsto 1, feito 0.", False),
    ("b03", "p", "tp02", "Intervalados: previsto 1, feito 0.", True),
    ("b04", "p", "tp02", "Intervalados: previsto 1, feito 1.", False),
    ("b05", "p", "tp02", "Leves: previsto 1, feito 2.", True),
    ("b06", "p", "tp02", "Leves: previsto 1, feito 1.", False),
    ("b07", "p", "tp02", "Longos: previsto 1, feito 2.", False),
    ("b09", "p", "tp02", "Moderados: previsto 1, feito 1.", False),
    ("b10", "p", "tp02", "Fartleks: previsto 1, feito 1.", False),
    ("b14", "p", "tp02", "Intervalados: previsto 1, feito 2.", False),
    ("b18", "p", "tp04", "Longos: previsto 1, feito 0.", False),
    ("b19", "p", "tp03", "Longos: previsto 1, feito 1.", False),
    ("b20", "p", "tp07", "Intervalados: previsto 1, feito 0.", False),
    ("b21", "p", "tp02", "Longo: previsto 1, feito 1.", True),
    ("c01", "p", "tp02", "Os leves: previsto 1, feito 2.", True),
    ("c03", "p", "tp02", "Os longos: previsto 1, feito 0.", False),
]


def _texto(alvo, linha):
    return linha + "\n" + FIM_TREINO if alvo == "f" else SEMANA.format(linha)


def _params():
    for c in CASOS:
        marca = [pytest.mark.xfail(strict=True, reason=XFAIL[c[0]])] if c[0] in XFAIL else []
        yield pytest.param(*c, id=c[0], marks=marca)


@pytest.mark.parametrize("_id,alvo,pacote,linha,aprova", list(_params()))
def test_melhor_pace_fc_do_melhor_tiro_e_tipos_da_semana(_id, alvo, pacote, linha, aprova):
    motivos = (fb if alvo == "f" else cp).checar_texto(PACOTES[pacote], _texto(alvo, linha)).motivos
    assert (not motivos) == aprova, motivos


def test_sao_pelo_menos_20_textos_novos():
    assert len(CASOS) >= 20
