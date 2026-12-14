"""Prompt `feedback_prompt@10` e seus 6 exemplos (issue #327, revisão do Caio no PR #348): fonte única conferida contra as fixtures da meta 9."""

import importlib.util
import sys
from pathlib import Path

import pytest
from app.explicacao import checagens
from app.llm import prompt_feedback
from app.llm.exemplos_feedback import EXEMPLOS

PASTA = Path(__file__).parents[4] / "tests" / "fixtures" / "meta9"


def _carrega(nome, arquivo):
    spec = importlib.util.spec_from_file_location(nome, PASTA / arquivo)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[nome] = mod
    spec.loader.exec_module(mod)
    return mod


O = _carrega("oraculo_meta9_prompt", "oraculo.py")
T = _carrega("textos_meta9_prompt", "textos.py")


def _contido(parte, todo) -> bool:
    """`parte` esta em `todo`: mesmos valores nas chaves que `parte` tem (listas elemento a elemento)."""
    if isinstance(parte, dict):
        return isinstance(todo, dict) and all(k in todo and _contido(v, todo[k]) for k, v in parte.items())
    if isinstance(parte, list):
        return isinstance(todo, list) and len(parte) == len(todo) and all(_contido(a, b) for a, b in zip(parte, todo))
    return parte == todo


def test_sao_os_6_exemplos_da_adr_g01_a_g06():
    assert [e["id"] for e in EXEMPLOS] == ["G01", "G02", "G03", "G04", "G05", "G06"]


@pytest.mark.parametrize("e", EXEMPLOS, ids=[e["id"] for e in EXEMPLOS])
def test_texto_do_exemplo_e_identico_ao_das_fixtures(e):
    caso, texto = T.BONS[e["id"]]
    assert (e["caso"], e["texto"]) == (caso, texto)


@pytest.mark.parametrize("e", EXEMPLOS, ids=[e["id"] for e in EXEMPLOS])
def test_pacote_reduzido_esta_contido_no_do_oraculo(e):
    assert _contido(e["pacote"], O.PACOTES[e["caso"]])


@pytest.mark.parametrize("e", EXEMPLOS, ids=[e["id"] for e in EXEMPLOS])
def test_o_exemplo_passa_nas_checagens_contra_o_pacote_completo(e):
    assert checagens.checar(O.PACOTES[e["caso"]], e["texto"]) is None


def test_os_seis_exemplos_estao_no_prompt_e_o_prompt_nao_tem_dado():
    for e in EXEMPLOS:
        assert e["texto"] in prompt_feedback.TEXTO
    assert O.MARCADOR_TEXTO_LIVRE not in prompt_feedback.TEXTO
    assert prompt_feedback.VERSAO == "feedback_prompt@10"


def test_o_bloco_sem_checkin_so_entra_no_pacote_sem_checkin():
    assert prompt_feedback.para(O.PACOTES["F01"]) == prompt_feedback.TEXTO
    sem = prompt_feedback.para({**O.PACOTES["F01"], "checkin": {"estado": "sem_checkin"}})
    assert sem == prompt_feedback.TEXTO + "\n\n" + prompt_feedback.SEM_CHECKIN
    assert checagens.FRASE_SEM_CHECKIN in sem and "2 a 5 linhas" in sem


def test_prompt_com_acentos_e_sem_a_ortografia_sem_acento():
    t = prompt_feedback._REGRAS  # as chaves do pacote nos exemplos (`cansaco`) ficam sem acento por definicao
    for com in ("Você", "português", "número", "cansaço", "observação"):
        assert com in t
    for sem in ("Voce ", "numero ", "cansaco", "observacao"):
        assert sem not in t


@pytest.mark.parametrize("trecho", [
    '"ruim"', "sono ruim", "ótimo", "parabéns", "excelente",  # elogio sem fato
    "por extenso", "dobro", "metade",  # numero por extenso
    "unidade", '"5:44/km" não vira "5:44 bpm"',  # unidade do *_texto
    "aprendendo", "sem_linha_base", "sem_carga", "pendente", "indoor",  # estados sem valor
    "sozinha na linha", "Você registrou dor neste treino.",  # dor
    "nós", "eu, meu",  # primeira pessoa
    "verbo conjugado", "valor_texto", "mediana_texto", "Não repita a mesma conclusão sobre a mesma coisa", 'Nunca escreva "dentro da mediana"', "Escolha o essencial", "sem \"pois\"", 'nunca "seu FC médio"', 'NUNCA "esforço 6 (6)"',  # forma (@2, #355)
])
def test_prompt_traz_os_avisos_pedidos(trecho):
    assert trecho in prompt_feedback.TEXTO


def test_tamanho_do_prompt_cabe_no_limite_por_minuto_do_provedor():
    """Conta fiel (#395): ~3,3 caracteres por token em portugues (a rodada da #376 mediu ~4.300 tokens para este prompt;
    `len/4` dava menos de 3.500 e escondeu o problema). O provedor soma o teto de saida ao pedido contra os 8.000
    tokens por minuto do plano gratuito: prompt + pacote (pior caso, com a recuperacao) + teto de saida < 8.000.
    """
    from app.config import Settings

    teto_saida = Settings(_env_file=None).llm_max_tokens  # padrao do .env.example: 1200
    tokens_prompt = len(prompt_feedback.TEXTO) / 3.3
    tokens_pacote_max = 1500  # pacote com recuperacao: ~800 medidos na rodada, com folga
    assert tokens_prompt + tokens_pacote_max + teto_saida < 8000, (tokens_prompt, teto_saida)
    # o prompt sozinho + o teto de saida tambem fica abaixo (o limite pedido na #395)
    assert tokens_prompt + teto_saida < 8000


def test_prompt_traz_as_regras_da_recuperacao_da_adr_0014():
    """Regras do item 6 no prompt (#375): a frase pronta do `sem_dado`, a forma permitida e o que nunca dizer."""
    from app.explicacao.checagens import FRASE_SEM_DADO

    t = prompt_feedback.TEXTO
    assert FRASE_SEM_DADO in t
    for trecho in ("noite anterior", "abaixo", "acima", "dentro do seu normal", "aprendendo", "treino_de_madrugada", "fora_do_periodo",
                   "linhas próprias", "nunca ligada", "ontem"):
        assert trecho in t, trecho


def test_prompt_6_traz_a_recuperacao_em_duas_linhas_e_o_aprendendo_com_a_noite_antes():
    t = prompt_feedback.TEXTO
    for trecho in ("DUAS linhas próprias", "Linha 1, sono:", "Linha 2, FC de repouso e VFC:", "Com uma medida só, uma linha",
                   'depois de "Na noite anterior você dormiu 6 h 20 min."', "O máximo continua 5 linhas"):
        assert trecho in t, trecho
    assert "numa linha só" not in t and "junte as medidas" not in t  # a regra da @5 que estourava os 140 caracteres


def test_exemplos_do_prompt_sao_os_mesmos_sem_os_campos_redundantes():
    import json
    from app.llm.exemplos_feedback import EXEMPLOS

    for e in EXEMPLOS:
        enxuto = json.dumps(prompt_feedback._enxuto(e["pacote"]), ensure_ascii=False, separators=(",", ":"))
        assert enxuto in prompt_feedback.TEXTO and e["texto"] in prompt_feedback.TEXTO
        for k in prompt_feedback._REDUNDANTES:
            assert f'"{k}"' not in enxuto


def test_prompt_7_traz_a_frase_obrigatoria_do_aprendendo_e_a_concordancia_das_siglas():
    t = prompt_feedback.TEXTO
    for trecho in ("é OBRIGATÓRIA", "sem saber por que não há comparação", "FC, VFC e PSE são femininas", '"sua FC média"', 'nunca "o FC"'):
        assert trecho in t, trecho
