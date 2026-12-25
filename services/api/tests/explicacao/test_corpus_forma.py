"""Corpus de forma (#928, Meta 21, P1): a régua fixa das checagens de forma, sem Groq e sem texto de modelo.

Os textos de `fixtures/forma/*.json` foram escritos à mão, sobre pacotes sintéticos (`fixtures/forma/pacotes.json`, copiados dos oráculos das Metas 9, 10 e 18).
Cada caso tem `id`, `familia`, `alvo` (`feedback` = `checagens_feedback@11`, `periodo` = `checagens_periodo@7`, `rascunho` = `checagens_rascunho@4`),
`pacote`, `texto` e `esperado` (`aprovado`, um código que deve estar nos motivos, ou `reprovado` para qualquer código). Caso que as versões de hoje erram
leva `xfail` com o motivo: são a meta das P6 e P7. O teste de contagens imprime SÓ números por família (nunca o texto), com `pytest -s`.
Fonte: regra própria do projeto, sem artigo (ADR 0013, 0019).
"""

import json
from pathlib import Path

import pytest
from app.explicacao import checagens as fb
from app.explicacao import checagens_periodo as cp
from app.explicacao import checagens_rascunho as cr

PASTA = Path(__file__).parent / "fixtures" / "forma"
PACOTES = json.loads((PASTA / "pacotes.json").read_text(encoding="utf-8"))
EXEMPLOS = ["Semana tranquila: três treinos leves e um longo, tudo dentro do planejado. Vamos manter essa base."]
FAMILIAS = ["rotulo_sem_verbo", "frase_pronta_cortada", "frase_pronta_reescrita", "duas_medidas_juntas", "variantes_do_rotulo", "frase_de_ausencia",
            "falsos_aprovados_conhecidos", "mutacoes_925", "rotulos_do_intervalado"]
CASOS = [caso for arq in sorted(PASTA.glob("[0-9]*.json")) for caso in json.loads(arq.read_text(encoding="utf-8"))["casos"]]

# Contagens de hoje (checagens_feedback@11, checagens_periodo@7, checagens_rascunho@4; a P6 zerou os 17 que a leitura por campos resolve, ficam os 7 de lista fechada): família -> (casos, falsos reprovados, falsos aprovados).
# A tabela em docs/metricas/checagens-feedback.md ("Corpus de forma") é esta. Quando a P6 ou a P7 subir uma versão, os xfail somem e esta tabela muda.
CONTAGENS_DE_HOJE = {
    "rotulo_sem_verbo": (10, 0, 1),
    "frase_pronta_cortada": (10, 0, 0),
    "frase_pronta_reescrita": (10, 0, 0),
    "duas_medidas_juntas": (12, 0, 0),
    "variantes_do_rotulo": (17, 0, 0),
    "frase_de_ausencia": (13, 0, 0),
    "falsos_aprovados_conhecidos": (12, 0, 6),
    "mutacoes_925": (12, 0, 0),
    "rotulos_do_intervalado": (12, 0, 0),  # #952: "melhor pace", "FC do melhor tiro" e os tipos da semana padrão ("Longos:", "Intervalados:")
}


def motivos_de_hoje(caso) -> tuple[str, ...]:
    pacote = PACOTES[caso["pacote"]]
    if caso["alvo"] == "feedback":
        return fb.checar_texto(pacote, caso["texto"]).motivos
    if caso["alvo"] == "periodo":
        return cp.checar_texto(pacote, caso["texto"]).motivos
    return cr.checar_texto(pacote, caso["texto"], EXEMPLOS, []).motivos


def acertou(caso, motivos) -> bool:
    esperado = caso["esperado"]
    if esperado == "aprovado":
        return not motivos
    if esperado == "reprovado":
        return bool(motivos)
    return esperado in motivos


def _params():
    for caso in CASOS:
        marcas = [pytest.mark.xfail(strict=True, reason=caso["xfail"])] if caso.get("xfail") else []
        yield pytest.param(caso, id=caso["id"], marks=marcas)


def test_versoes_do_corpus_sao_as_de_hoje():
    assert (fb.VERSAO, cp.VERSAO, cr.VERSAO) == ("checagens_feedback@11", "checagens_periodo@7", "checagens_rascunho@4")


@pytest.mark.parametrize("caso", list(_params()))
def test_caso_do_corpus(caso):
    assert acertou(caso, motivos_de_hoje(caso))


def test_o_corpus_cumpre_o_criterio_de_pronto():
    assert len(CASOS) >= 60
    assert len({c["id"] for c in CASOS}) == len(CASOS)
    assert {c["familia"] for c in CASOS} == set(FAMILIAS)
    for fam in FAMILIAS:
        assert sum(c["familia"] == fam for c in CASOS) >= 5, fam
    aprovados = sum(c["esperado"] == "aprovado" for c in CASOS)
    assert 0.4 <= aprovados / len(CASOS) <= 0.6  # metade aprovados, metade reprovados
    assert all(c["pacote"] in PACOTES and c["alvo"] in ("feedback", "periodo", "rascunho") for c in CASOS)
    assert all(c["esperado"] in ("aprovado", "reprovado") or c["esperado"] in fb.MOTIVOS or c["esperado"] in cp.MOTIVOS for c in CASOS)
    assert all(c["xfail"] for c in CASOS if "xfail" in c)  # todo xfail tem o motivo


def test_contagens_por_familia(capsys):
    """Imprime só números (nunca o texto) e confere com a tabela de hoje; o xfail do corpus é exatamente o que erra."""
    tabela = {}
    for fam in FAMILIAS:
        casos = [c for c in CASOS if c["familia"] == fam]
        erros = [(c, not acertou(c, motivos_de_hoje(c))) for c in casos]
        assert all(erro == bool(c.get("xfail")) for c, erro in erros), fam  # xfail marcado se e só se hoje erra
        falsos_reprovados = sum(erro and c["esperado"] == "aprovado" for c, erro in erros)
        falsos_aprovados = sum(erro and c["esperado"] != "aprovado" for c, erro in erros)
        tabela[fam] = (len(casos), falsos_reprovados, falsos_aprovados)
    with capsys.disabled():
        print("\nfamilia                      casos  falsos_reprovados  falsos_aprovados")
        for fam, (n, fr, fa) in tabela.items():
            print(f"{fam:<28} {n:>5} {fr:>18} {fa:>17}")
        print(f"{'total':<28} {sum(v[0] for v in tabela.values()):>5} {sum(v[1] for v in tabela.values()):>18} {sum(v[2] for v in tabela.values()):>17}")
    assert tabela == CONTAGENS_DE_HOJE


def test_o_corpus_nao_traz_dado_real_nem_chave():
    bruto = "".join(c["texto"] for c in CASOS)
    assert "@" not in bruto and "gsk_" not in bruto and "http" not in bruto
