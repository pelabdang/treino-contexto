"""P6 (#933, Meta 21, ADR 0013 adendo 7): a forma lida por campos ligada a `checagens_feedback@10` e `checagens_periodo@6`; fecha a #873 (F05).

Textos escritos à mão sobre pacotes sintéticos, em memória; sem Groq. O F05 é o caso de dor do botão da IA de treino (`feedback_prompt@10`, sem mudança):
a causa da #873 era a linha que abre por rótulo (sem verbo) reprovar por `forma_sem_verbo`; a decisão é da checagem, não do prompt.
Fonte: regra própria do projeto, sem artigo.
"""

import json
import re
from pathlib import Path

import pytest
from app.explicacao import checagens as fb
from app.explicacao import checagens_periodo as cp
from app.explicacao import checagens_rascunho as cr

PASTA = Path(__file__).parent / "fixtures" / "forma"
PACOTES = json.loads((PASTA / "pacotes.json").read_text(encoding="utf-8"))
CASOS = {c["id"]: c for arq in sorted(PASTA.glob("[0-9]*.json")) for c in json.loads(arq.read_text(encoding="utf-8"))["casos"]}
DOR = "Você registrou dor neste treino."
NOVOS = {"forma_sobra_fora_dos_campos", "forma_campo_nao_sustentado"}


def treino(texto, pacote="f05"):
    return fb.checar_texto(PACOTES[pacote], texto).motivos


def periodo(texto, pacote):
    return cp.checar_texto(PACOTES[pacote], texto).motivos


F05 = ("Seu pace médio foi 6:00/km, perto da mediana de 5:56/km nos 10 treinos leves das últimas 12 semanas.\n"
       "FC média: 139 bpm, dentro do seu normal.\n" + DOR + "\n"
       "Carga: 90 UA pela PSE, em 30 min a 21 °C.")


def test_versoes_da_p6_e_o_que_nao_sobe():
    assert (fb.VERSAO, cp.VERSAO) == ("checagens_feedback@11", "checagens_periodo@7")
    assert cr.VERSAO == "checagens_rascunho@4"  # o rascunho tem forma própria (P7); o chat não usa `_tem_verbo`
    assert set(fb.MOTIVOS[-2:]) == NOVOS and set(cp.MOTIVOS) >= NOVOS


def test_f05_linha_de_rotulo_com_dor_carga_e_fc_passa():
    assert treino(F05) == ()
    com_esforco = F05.replace("Carga: 90 UA pela PSE, em 30 min a 21 °C.", "Esforço: 3 (moderado); sensação: 3 (normal).\nCarga: 90 UA pela PSE.")
    assert treino(com_esforco) == ()


@pytest.mark.parametrize("de,para", [("139 bpm", "141 bpm"), ("dentro do seu normal", "fora do seu normal"), ("90 UA", "91 UA"), ("30 min", "31 min"),
                                     ("FC média:", "FC média 2:"), ("Carga: 90 UA", "Carga: 90 pontos"), ("perto da mediana de 5:56/km", "perto da mediana de 5:57/km")])
def test_f05_mutacoes_de_campo_reprovam(de, para):
    assert treino(F05.replace(de, para))


@pytest.mark.parametrize("cauda", [", bem lento", "; ótimo", ", o que mostra evolução", " com o João", " por causa do calor"])
def test_f05_sobra_depois_do_campo_reprova(cauda):
    assert treino(F05.replace("FC média: 139 bpm, dentro do seu normal.", "FC média: 139 bpm, dentro do seu normal" + cauda + "."))


@pytest.mark.parametrize("prefixo", ["Resumo: ", "Destaque: ", "Ontem, ", "Para você: "])
def test_f05_prefixo_de_rotulo_desconhecido_reprova(prefixo):
    assert treino(F05.replace("FC média: 139", prefixo + "FC média: 139"))


def test_f05_a_frase_da_dor_segue_obrigatoria():
    assert "dor_regra" in treino(F05.replace(DOR, "Dor: 1 treino."))


# --- pendências da revisão do #945 (Duda), com teste de mutação no nível das checagens ----------------------------------------------------------
SEMANAS = "Foram 6 treinos nas 2 semanas, com 365 min e 63,00 km.\nA carga foi {a}.\nVocê marcou cansaço em 1 treino."


def test_semana_repetida_ou_trocada_reprova_nas_checagens():
    ok = SEMANAS.format(a="210,0 pontos na semana 1 e 135,0 pontos na semana 2")
    assert periodo(ok, "tp04") == ()
    for a in ("210,0 pontos na semana 2 e 135,0 pontos na semana 2", "210,0 pontos na semana 1 e 135,0 pontos na semana 1",
              "135,0 pontos na semana 1 e 210,0 pontos na semana 2"):
        assert "forma_campo_nao_sustentado" in periodo(SEMANAS.format(a=a), "tp04"), a


@pytest.mark.parametrize("complemento", [" de treino", " de corrida", " do atleta", " de sono"])
def test_noites_de_treino_com_dado_reprova_nas_checagens(complemento):
    base = CASOS["F2-01"]["texto"]
    assert periodo(base, "tp02_sono_poucas") == ()
    assert periodo(base.replace("noites com dado", f"noites{complemento} com dado"), "tp02_sono_poucas")


@pytest.mark.parametrize("cauda", [", bem lento", ", por causa do calor", " com o João", " e ótimo"])
def test_ha_poucos_dias_de_historico_com_sobra_reprova_nas_checagens(cauda):
    base = CASOS["F6-12"]["texto"]
    assert periodo(base, "tp04") == ()
    assert periodo(base.replace("para calcular a forma.", "para calcular a forma" + cauda + "."), "tp04")
    assert periodo(base.replace("histórico para calcular a forma.", "histórico" + cauda + "."), "tp04")


def test_ha_poucos_dias_com_resumo_reprova():
    base = CASOS["F6-12"]["texto"]
    assert periodo(base.replace("Há poucos", "Resumo: há poucos"), "tp04")


# --- nenhum falso aprovado novo: mutações sobre as linhas sem verbo de todos os textos aprovados do corpus ------------------------------------------------
def _sem_verbo():
    for caso in CASOS.values():
        if caso["esperado"] != "aprovado" or caso["alvo"] == "rascunho":
            continue
        for i, linha in enumerate(caso["texto"].split("\n")):
            if linha.strip() and not fb._tem_verbo(linha):
                yield caso, i, linha


MUTACOES = [lambda x: x.rstrip(".") + ", bem lento.", lambda x: "Resumo: " + x, lambda x: x.rstrip(".") + " por causa do relógio.",
            lambda x: x.rstrip(".") + " com a Maria.", lambda x: re.sub(r"(\d+)(?=[ ,.:/])", lambda m: str(int(m.group(1)) + 1), x, count=1)]


@pytest.mark.parametrize("caso,i,linha", [pytest.param(c, i, linha, id=f"{c['id']}-{i}") for c, i, linha in _sem_verbo()])
def test_mutacoes_das_linhas_sem_verbo_dos_aprovados_nao_passam(caso, i, linha):
    alvo = fb if caso["alvo"] == "feedback" else cp
    pacote = PACOTES[caso["pacote"]]
    assert alvo.checar_texto(pacote, caso["texto"]).aprovado  # o original passa (os 13 falsos reprovados já foram resolvidos)
    for mutar in MUTACOES:
        mutada = mutar(linha)
        if mutada == linha:  # a mutação numérica não muda a linha sem número
            continue
        linhas = caso["texto"].split("\n")
        linhas[i] = mutada
        assert not alvo.checar_texto(pacote, "\n".join(linhas)).aprovado, mutada
