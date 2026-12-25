"""Regressão da forma por campos (#935, Meta 21, P8): congela `checagens_feedback@10` e `checagens_periodo@6`, sem Groq, sem dado real, sem texto de IA.

1. Nenhum aprovado do corpus (#928) reprova; os 17 casos que a leitura por campos resolveu seguem aprovados/reprovados como esperado; os 7 de lista fechada seguem `xfail` estrito.
2. Mutações determinísticas (`mutacoes_forma.py`: número, direção, unidade, rótulo, sufixo, prefixo) sobre cada aprovado: o conjunto de mutantes que ainda passa é
   EXATAMENTE o de `fixtures/forma/mutacoes_aprovadas_conhecidas.json` (limitações de hoje). Mutante aprovado fora dele = falso aprovado novo = teste vermelho;
   mutante que passou a reprovar também falha, para a lista encolher de propósito (como o xfail estrito). Para regerar depois de uma melhora, veja docs/metricas/regressao-forma.md.
Fonte: regra própria do projeto, sem artigo (ADR 0013, adendo 7).
"""

import importlib.util
import json
from pathlib import Path

import pytest

AQUI = Path(__file__).parent
_spec = importlib.util.spec_from_file_location("mutacoes_forma_935", AQUI / "mutacoes_forma.py")
mf = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mf)
_spec2 = importlib.util.spec_from_file_location("corpus_forma_935", AQUI / "test_corpus_forma.py")
cf = importlib.util.module_from_spec(_spec2)
_spec2.loader.exec_module(cf)

CONHECIDAS = json.loads((AQUI / "fixtures" / "forma" / "mutacoes_aprovadas_conhecidas.json").read_text(encoding="utf-8"))
LISTA_FECHADA = {"F1-10", "F7-03", "F7-04", "F7-05", "F7-08", "F7-09", "F7-10"}
POR_CAMPOS = {"F1-01", "F1-02", "F1-03", "F1-04", "F1-05", "F1-06", "F3-03", "F3-04", "F4-11", "F5-15", "F5-17", "F6-10", "F6-12", "F7-01", "F7-02", "F7-06", "F7-07"}
APROVADOS = [c for c in cf.CASOS if c["esperado"] == "aprovado" and not c.get("xfail")]
TIPOS = {"numero", "direcao", "unidade", "rotulo", "sufixo", "prefixo"}


def test_versoes_congeladas():
    assert (cf.fb.VERSAO, cf.cp.VERSAO) == ("checagens_feedback@11", "checagens_periodo@7")


@pytest.mark.parametrize("caso", APROVADOS, ids=lambda c: c["id"])
def test_nenhum_aprovado_do_corpus_reprova(caso):
    assert cf.motivos_de_hoje(caso) == ()


def test_os_17_por_campos_passam_e_os_7_de_lista_fechada_seguem_xfail_estrito():
    por_id = {c["id"]: c for c in cf.CASOS}
    assert {i for i, c in por_id.items() if c.get("xfail")} == LISTA_FECHADA
    for i in POR_CAMPOS:
        assert "xfail" not in por_id[i] and cf.acertou(por_id[i], cf.motivos_de_hoje(por_id[i])), i
    for i in LISTA_FECHADA:  # cada um segue errando hoje: se passar, o xfail estrito do corpus já avisa
        assert not cf.acertou(por_id[i], cf.motivos_de_hoje(por_id[i])), i
    assert len(POR_CAMPOS) == 17 and len(LISTA_FECHADA) == 7


def test_gerador_e_deterministico_e_cobre_os_seis_tipos():
    texto = APROVADOS[0]["texto"]
    assert list(mf.mutacoes(texto)) == list(mf.mutacoes(texto))
    assert {n for c in APROVADOS for n, _, _ in mf.mutacoes(c["texto"])} == TIPOS
    assert sum(1 for c in APROVADOS for _ in mf.mutacoes(c["texto"])) >= 1500


def test_zero_falsos_aprovados_novos_nas_mutacoes(capsys):
    aprovadas, total, por_tipo = {}, 0, {t: [0, 0] for t in sorted(TIPOS)}
    for caso in APROVADOS:
        for nome, pos, mutado in mf.mutacoes(caso["texto"]):
            total += 1
            por_tipo[nome][0] += 1
            if not cf.motivos_de_hoje(dict(caso, texto=mutado)):
                aprovadas.setdefault(caso["id"], []).append(f"{nome}:{pos}")
                por_tipo[nome][1] += 1
    novos = {i: sorted(set(v) - set(CONHECIDAS.get(i, []))) for i, v in aprovadas.items() if set(v) - set(CONHECIDAS.get(i, []))}
    assert not novos, f"falsos aprovados NOVOS (id -> mutacao:posicao): {novos}"
    assert aprovadas == CONHECIDAS  # nenhuma limitação sumiu sem a lista encolher
    with capsys.disabled():
        print(f"\ntipo      mutantes  ainda_aprovados\n" + "\n".join(f"{t:<9} {a:>8} {b:>16}" for t, (a, b) in por_tipo.items()))
        print(f"total     {total:>8} {sum(b for _, b in por_tipo.values()):>16}")
