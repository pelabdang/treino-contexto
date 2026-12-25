"""`checagens_periodo@1` e o ramo de período da `checagens_rascunho@1` (#815; ADR 0019, item 7; adendo 25 da ADR 0004, "Regras da ciência").

Textos 100% sintéticos, sobre os pacotes de `resumos.json` (`fixtures_feedback_resumos@2`: TP02, TP03, TP04, TP07, TP08). Os textos bons e ruins das fixtures
rodam no `test_oraculo_feedback_professor.py`; aqui, o que as regras de período acrescentam. Fonte: regra própria do projeto, sem artigo.
"""

import copy
import importlib.util
import re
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


AQUI = Path(__file__).parent
O = _modulo("oraculo_feedback_815", AQUI / "oraculo_feedback.py")
RE = O.carregar("resumos")
EX = O.carregar("exemplos")
TEXTOS = {t["id"]: t for t in RE["textos"]}
EXEMPLOS = [f["texto"] for f in EX["feedbacks"]]
MENOS = "−"


def _pacote(ident="TP02", **forma):
    p = copy.deepcopy(TEXTOS[ident]["pacote"])
    if forma:
        p["forma"] = {"versao": "serie_carga@2", **forma}
    return p


def _motivos(texto, ident="TP02", pacote=None):
    return set(cp.checar_texto(pacote or _pacote(ident), texto).motivos)


def _rascunho(texto, ident="TP02", pacote=None, exemplos=EXEMPLOS, nomes=()):
    return set(cr.checar_texto(pacote or _pacote(ident), texto, exemplos, nomes).motivos)


SEM_FORMA = {"estado": "poucos_dias"}
TSB_NEGATIVO = "Foram 3 treinos de corrida na semana.\nNo domingo, o TSB era {tsb}.\nVocê registrou dor em 2 treinos."


# ------------------------------------------------------------------ o que não muda
def test_siglas_permitidas_da_checagens_feedback_nao_mudam():
    """CTL, ATL e TSB são uma lista local: a lista compartilhada fica como estava (a `VERSAO` do treino sobe por `VERBOS`, #880)."""
    assert fb.SIGLAS_PERMITIDAS == frozenset({"FC", "PSE", "UA", "C", "VFC"})
    assert fb.VERSAO == "checagens_feedback@11" and cr.VERSAO == "checagens_rascunho@4" and cp.VERSAO == "checagens_periodo@7"
    assert cp.SIGLAS_DA_FORMA == {"CTL", "ATL", "TSB"} and cp.MOTIVOS[: len(fb.MOTIVOS)] == fb.MOTIVOS


def test_textos_bons_das_fixtures_passam_na_ia_e_no_rascunho():
    for ident, caso in TEXTOS.items():
        pacote = caso["pacote"]
        for chave in ("ia_boa", "ia_boa_forma", "ia_boa_forma_hifen"):
            if chave in caso:
                assert _motivos(caso[chave], pacote=pacote) == set(), (ident, chave)
        assert _rascunho(caso["rascunho_boa"], pacote=pacote) == set(), ident


def test_o_resultado_so_traz_codigos():
    r = cp.checar_texto(_pacote(), "Dor no joelho esquerdo de Fulano!")
    assert not r.aprovado and set(r.motivos) <= set(cp.MOTIVOS)
    assert "joelho" not in repr(r).casefold() and "fulano" not in repr(r).casefold()
    assert cp.checar(_pacote(), TEXTOS["TP02"]["ia_boa"]) is None
    assert cp.checar(_pacote(), "Foram 7 treinos.") in cp.MOTIVOS


# ------------------------------------------------------------------ forma: 3 a 6 linhas, 140 por linha, 900 no total
def _linhas(n, base="Foram 3 treinos de corrida na semana."):
    return "\n".join([base] * n)


def test_forma_linhas():
    assert "forma_linhas" in _motivos(_linhas(2))
    assert "forma_linhas" not in _motivos(_linhas(3)) and "forma_linhas" not in _motivos(_linhas(6))
    assert "forma_linhas" in _motivos(_linhas(7))  # 7 linhas reprovam (no treino o teto é 5; aqui é 6)


def test_forma_tamanho_da_linha():
    linha140 = "Foram 3 treinos de corrida" + "," * (140 - len("Foram 3 treinos de corrida"))
    assert len(linha140) == 140 and "forma_tamanho_linha" not in _motivos("\n".join([linha140] * 3))
    assert "forma_tamanho_linha" in _motivos("\n".join([linha140 + ","] + [linha140] * 2))  # 141 em uma linha


def test_900_caracteres_no_total_passam_e_901_reprovam():
    """Seis linhas de até 140 somam no máximo 845 com as quebras; o teto de 900 pega o texto com linhas em branco a mais (a regra vale pelo total)."""
    linha = "Foram 3 treinos de corrida na semana, com 155 min e 26,00 km."
    base = "\n".join([linha] * 3)
    texto = base + "\n" * (900 - len(base))
    assert len(texto) == 900 and "forma_tamanho_linha" not in _motivos(texto)
    assert len(texto + "\n") == 901 and "forma_tamanho_linha" in _motivos(texto + "\n")
    # 901 caracteres em seis linhas: a última passa de 140, e o total também
    seis = "\n".join(["x" * 139 + "."] * 6) + "." * (901 - 845)
    assert len(seis) == 901 and "forma_tamanho_linha" in _motivos(seis)


def test_markdown_reprova():
    assert "forma_markdown" in _motivos("**Foram** 3 treinos de corrida na semana.\n" + _linhas(2))
    assert "forma_markdown" in _motivos("- Foram 3 treinos de corrida na semana.\n" + _linhas(2))


# ------------------------------------------------------------------ sem elogio
@pytest.mark.parametrize("elogio", ["Parabéns pela semana.", "Foi uma ótima semana.", "Você evoluiu nesta semana.", "Foi um bom treino."])
def test_sem_elogio_na_ia_e_no_rascunho(elogio):
    texto = _linhas(2) + "\n" + elogio
    assert "elogio_sem_fato" in _motivos(texto) and "elogio_sem_fato" in _rascunho(texto)


def test_sem_elogio_mesmo_com_um_pacote_que_traria_linha_de_base():
    """O pacote de período não tem fato de elogio; mesmo se um dia trouxesse a linha de base `ok`, o período não elogia."""
    p = _pacote()
    p["linha_base"] = {"estado": "ok", "metricas": [{"estado": "dentro"}]}
    assert "elogio_sem_fato" in _motivos(_linhas(2) + "\nParabéns pela semana.", pacote=p)


# ------------------------------------------------------------------ dor
def test_dor_obrigatoria_na_ia_e_opcional_no_rascunho():
    sem_dor = "Foram 3 treinos de corrida na semana.\nA carga foi 130,0 pontos.\nA carga pela PSE foi 660 UA."
    assert "dor_regra" in _motivos(sem_dor)  # TP02 tem dor em 2 treinos: a frase é obrigatória no texto da IA
    assert "dor_regra" not in _rascunho(sem_dor)  # no rascunho é opcional
    com_dor = sem_dor + "\nVocê registrou dor em 2 treinos."
    assert _motivos(com_dor) == set() and _rascunho(com_dor) == set()


@pytest.mark.parametrize("frase", [
    "Você registrou dor em 1 treino.",  # N é 2 no pacote
    "Você registrou dor em 3 treinos.",
    "Você registrou dor em 12 treinos.",
    "Você sentiu dor em 2 treinos.",
    "Você registrou dores em 2 treinos.",
])
def test_dor_com_o_n_errado_ou_outra_frase(frase):
    texto = _linhas(2) + "\n" + frase
    assert "dor_regra" in _motivos(texto) and "dor_regra" in _rascunho(texto)


def test_dor_com_parte_do_corpo_reprova():
    base = "Foram 3 treinos de corrida na semana.\nA carga foi 130,0 pontos.\n"
    texto = base + "Você registrou dor em 2 treinos, no joelho."
    assert "dor_regra" in _motivos(texto) and "dor_regra" in _rascunho(texto)
    assert "dor_regra" in _motivos(base + "Você registrou dor em 2 treinos.\nA panturrilha ficou de fora.")


def test_dor_repetida_reprova():
    texto = _linhas(1) + "\nVocê registrou dor em 2 treinos.\nVocê registrou dor em 2 treinos."
    assert "dor_regra" in _motivos(texto) and "dor_regra" in _rascunho(texto)


def test_dor_no_singular_com_n_igual_a_1():
    p = _pacote("TP07")  # dor em 1 treino
    assert _motivos("Foram 5 treinos nas 2 semanas.\nA carga pela PSE foi 460 UA na semana 1.\nVocê registrou dor em 1 treino.", pacote=p) == set()
    assert "dor_regra" in _motivos("Foram 5 treinos nas 2 semanas.\nA carga pela PSE foi 460 UA na semana 1.\nVocê registrou dor em 1 treinos.", pacote=p)


def test_sem_o_atalho_nenhuma_mencao_a_dor():
    p = _pacote("TP08")  # sem dor
    base = "Foram 3 treinos de corrida na semana.\nA carga foi 90,0 pontos.\n"
    assert _motivos(base + "A carga pela PSE foi 560 UA.", pacote=p) == set()
    for frase in ("Você registrou dor em 1 treino.", "Sem dor registrada.", "Sentiu dores."):
        assert "dor_nao_marcada" in _motivos(base + frase, pacote=p), frase
        assert "dor_nao_marcada" in _rascunho(base + frase, pacote=p), frase
    assert "nome_fora_do_pacote" in _motivos(base + "Cuidado com o joelho.", pacote=p)


def test_dor_nunca_com_conselho():
    texto = _linhas(2) + "\nVocê registrou dor em 2 treinos. Procure um médico."
    assert "linguagem_conselho" in _motivos(texto) and "linguagem_conselho" in _rascunho(texto)


def test_atalho_so_se_marcado():
    p = _pacote("TP04")  # só cansaço
    ok = "Foram 6 treinos nas 2 semanas.\nA carga foi 210,0 pontos na semana 1.\nVocê marcou cansaço em 1 treino."
    assert _motivos(ok, pacote=p) == set()
    assert "atalho_nao_marcado" in _motivos(ok.replace("cansaço", "calor"), pacote=p)
    assert "atalho_nao_marcado" in _rascunho(ok.replace("cansaço", "estresse"), pacote=p)


def test_dor_le_checkins_atalhos():
    p = _pacote()
    p["checkins"]["atalhos"] = {"dor": 3}
    assert cp.dor_do_pacote(p) == 3
    assert _motivos(_linhas(2) + "\nVocê registrou dor em 3 treinos.", pacote=p) == set()
    p["checkins"]["atalhos"] = {"dor": 0, "calor": 1}  # zero não é atalho marcado
    assert cp.dor_do_pacote(p) == 0 and "dor_nao_marcada" in _motivos(_linhas(2) + "\nVocê registrou dor em 3 treinos.", pacote=p)


# ------------------------------------------------------------------ CTL, ATL e TSB
FORMA_OK = "Foram 3 treinos de corrida na semana.\nNo domingo, o CTL era 30,0, o ATL 28,0 e o TSB +2,0.\nVocê registrou dor em 2 treinos."


def test_siglas_passam_so_com_forma_ok():
    assert _motivos(FORMA_OK) == set() and _rascunho(FORMA_OK) == set()  # TP02: forma ok
    for estado in ("poucos_dias", "sem_serie"):
        p = _pacote(estado=estado)
        assert "nome_fora_do_pacote" in _motivos(FORMA_OK, pacote=p), estado
        assert "nome_fora_do_pacote" in _rascunho(FORMA_OK, pacote=p), estado
    sem_bloco = _pacote()
    del sem_bloco["forma"]
    assert "nome_fora_do_pacote" in _motivos(FORMA_OK, pacote=sem_bloco)


@pytest.mark.parametrize("sigla", ["CTL", "ATL", "TSB", "ctl", "Tsb"])
def test_cada_sigla_reprova_com_poucos_dias_em_qualquer_caixa(sigla):
    texto = f"Foram 3 treinos de corrida na semana.\nNo domingo, o {sigla} subiu.\nVocê registrou dor em 2 treinos."
    assert "nome_fora_do_pacote" in _motivos(texto, pacote=_pacote(estado="poucos_dias"))
    assert "nome_fora_do_pacote" in _rascunho(texto, pacote=_pacote(estado="sem_serie"))


def test_ctl_com_poucos_dias_e_numero_do_texto_fora_do_pacote():
    r = _motivos(FORMA_OK, pacote=_pacote("TP04"))  # TP04: poucos_dias, sem números da forma
    assert {"nome_fora_do_pacote", "numero_fora_do_pacote"} <= r


def test_tsb_sem_sinal_reprova_e_com_sinal_passa():
    positivo = TSB_NEGATIVO  # TP02: tsb_texto "+2,0"
    assert _motivos(positivo.format(tsb="+2,0")) == set()
    assert "numero_fora_do_pacote" in _motivos(positivo.format(tsb="2,0"))  # sem sinal
    assert "numero_fora_do_pacote" in _motivos(positivo.format(tsb=f"{MENOS}2,0"))  # sinal trocado
    assert "numero_fora_do_pacote" in _motivos(positivo.format(tsb="-2,0"))
    assert "numero_fora_do_pacote" in _rascunho(positivo.format(tsb="2,0"))


def test_tsb_negativo_com_menos_ou_hifen():
    p = _pacote("TP08")  # tsb_texto "−14,0"
    texto = "Foram 3 treinos de corrida na semana.\nNo domingo, o TSB era {tsb}.\nA carga foi 90,0 pontos, com 1 treino sem carga."
    assert _motivos(texto.format(tsb=f"{MENOS}14,0"), pacote=p) == set()
    assert _motivos(texto.format(tsb="-14,0"), pacote=p) == set()  # "-" vale pelo "−"
    assert _rascunho(texto.format(tsb="-14,0"), pacote=p) == set()
    for errado in ("14,0", "+14,0", f"{MENOS}13,0", "-4,0"):
        assert "numero_fora_do_pacote" in _motivos(texto.format(tsb=errado), pacote=p), errado


def test_tsb_zero_nao_leva_sinal():
    p = _pacote(estado="ok", ctl_texto="30,0", atl_texto="30,0", tsb_texto="0,0",
                diferenca_ctl_texto="1,0 acima", diferenca_atl_texto="1,0 acima", diferenca_tsb_texto="sem diferença")
    texto = "Foram 3 treinos de corrida na semana.\nNo domingo, o TSB era {tsb}.\nVocê registrou dor em 2 treinos."
    assert "numero_fora_do_pacote" not in _motivos(texto.format(tsb="0,0"), pacote=p)
    assert "numero_fora_do_pacote" in _motivos(texto.format(tsb="+0,0"), pacote=p)


def test_diferenca_do_tsb_vale_como_esta_no_pacote():
    texto = FORMA_OK.replace("\nVoc", "\nO TSB ficou 4,0 acima do domingo anterior.\nVoc")
    assert _motivos(texto) == set()  # TP02: diferenca_tsb_texto "4,0 acima"
    assert "numero_fora_do_pacote" in _motivos(texto.replace("4,0 acima", "4,0 abaixo"))
    assert "numero_fora_do_pacote" in _motivos(texto.replace("4,0 acima", "5,0 acima"))


def test_fadiga_continua_reprovando():
    texto = FORMA_OK.replace("o ATL 28,0", "a fadiga 28,0")
    assert "linguagem_diagnostico" in _motivos(texto) and "linguagem_diagnostico" in _rascunho(texto)


def test_ctl_trocado_com_atl_e_pego_pela_leitura_por_campos():
    """Era limitação declarada até a `@5` (a checagem não ligava cada sigla ao seu valor, só o TSB, pelo sinal); a `@6` (#933, F7-01) liga o valor ao rótulo."""
    assert _motivos(FORMA_OK) == set()
    assert _motivos(FORMA_OK.replace("o CTL era 30,0, o ATL 28,0", "o CTL era 28,0, o ATL 30,0")) == {"forma_campo_nao_sustentado"}


# ------------------------------------------------------------------ ausência não é zero, datas e o resto do contrato
def test_ausencia_nao_e_zero():
    p = _pacote("TP03")  # carga_texto null; carga pela PSE "200 UA"
    base = "Foi 1 treino de natação na semana.\nA carga pela PSE foi 200 UA.\n"
    assert _motivos(base + "Este treino não tem carga em pontos.", pacote=p) == set()
    for zero in ("A carga foi 0 pontos.", "A carga foi 0,0 pontos.", "A carga foi 0 UA."):
        assert "numero_fora_do_pacote" in _motivos(base + zero, pacote=p), zero
        assert "numero_fora_do_pacote" in _rascunho(base + zero, pacote=p), zero


def test_zero_medido_do_pacote_passa():
    p = _pacote("TP03")
    p["carga"] = {"carga_texto": "0,0 pontos", "carga_pse_texto": "200 UA"}
    texto = "Foi 1 treino de natação na semana.\nA carga foi 0,0 pontos.\nA carga pela PSE foi 200 UA."
    assert _motivos(texto, pacote=p) == set()


@pytest.mark.parametrize("data", ["Em 18/02 foi o primeiro treino.", "No dia 2030-02-18 foi o primeiro treino.", "De 18/02/30 a 24/02/30."])
def test_datas_reprovam(data):
    texto = _linhas(2) + "\n" + data + "\nVocê registrou dor em 2 treinos."
    assert "numero_fora_do_pacote" in _motivos(texto) and "numero_fora_do_pacote" in _rascunho(texto)


def test_carga_e_carga_pse_nunca_somadas_nem_trocadas():
    assert "numero_fora_do_pacote" in _motivos("Foram 3 treinos.\nA carga somada foi 790 pontos.\nVocê registrou dor em 2 treinos.")
    assert "unidade_trocada" in _motivos("Foram 3 treinos.\nA carga foi 660 pontos.\nVocê registrou dor em 2 treinos.")


@pytest.mark.parametrize("texto,motivo", [
    ("Foram três treinos na semana.\nA carga foi 130,0 pontos.\nVocê registrou dor em 2 treinos.", "numero_por_extenso"),
    ("Foram 3 treinos na semana.\nIsso foi por causa do calor.\nVocê registrou dor em 2 treinos.", "linguagem_causa"),
    ("Foram 3 treinos na semana.\nDescanse na próxima semana.\nVocê registrou dor em 2 treinos.", "linguagem_conselho"),
    ("Foram 3 treinos na semana.\nIsso é um sinal de lesão.\nVocê registrou dor em 2 treinos.", "linguagem_diagnostico"),
    ("Foram 3 treinos na semana.\nVocê vai melhorar com certeza.\nVocê registrou dor em 2 treinos.", "linguagem_promessa"),
    ("Foram 3 treinos na semana.\nA culpa foi sua.\nVocê registrou dor em 2 treinos.", "linguagem_culpa"),
    ("Foram 3 treinos na semana.\nEu vi a sua semana.\nVocê registrou dor em 2 treinos.", "linguagem_quem_fala"),
    ("Foram 3 treinos na semana.\nAna Modelo fez 3 treinos.\nVocê registrou dor em 2 treinos.", "nome_fora_do_pacote"),
    ("Foram 3 treinos na semana.\nO sono ficou abaixo do seu normal.\nVocê registrou dor em 2 treinos.", "recuperacao_sem_pacote"),
    ("Foram 3 treinos na semana.\nA temperatura foi 30 °C.\nVocê registrou dor em 2 treinos.", "clima_estado"),
])
def test_as_regras_da_checagens_feedback_valem_no_periodo(texto, motivo):
    assert motivo in _motivos(texto)


# ------------------------------------------------------------------ ramo de período da checagens_rascunho
def test_rascunho_do_periodo_primeira_pessoa_exclamacao_e_linhas_livres():
    assert _rascunho("Vi a sua semana!\nEu anotei 3 treinos e 155 min.") == set()
    assert _rascunho("Vi a sua semana.") == set()  # uma linha só: linhas livres


def test_rascunho_do_periodo_ate_1000_caracteres():
    base = "Vi a sua semana: 3 treinos."
    texto = base + " " + "x" * (1000 - len(base) - 1)
    assert len(texto) == 1000 and "forma_tamanho" not in _rascunho(texto)
    assert "forma_tamanho" in _rascunho(texto + "x")
    # 700 é o do treino: no período 701 passa
    assert "forma_tamanho" not in _rascunho(base + " " + "x" * (701 - len(base) - 1))
    # o treino segue em 700
    assert "forma_tamanho" in cr.checar_texto(copy.deepcopy(O_PACOTE_TREINO), "x" * 701).motivos


def test_rascunho_do_periodo_sem_markdown_nem_emoji_nem_vazio():
    assert "forma_markdown" in _rascunho("**Vi** a sua semana: 3 treinos.")
    assert "forma_markdown" in _rascunho("- Vi a sua semana: 3 treinos.")
    assert "forma_emoji" in _rascunho("Vi a sua semana: 3 treinos \U0001F3C3")
    assert "forma_vazio" in _rascunho("  \n ")


def test_rascunho_do_periodo_copia_de_exemplo_e_nome_de_exemplo():
    exemplo = "Nesta semana o Zefirino fechou todos os treinos previstos com muita regularidade."
    copia = "Vi a sua semana. Nesta semana o Zefirino fechou todos os treinos previstos com muita regularidade."
    assert "copia_de_exemplo" in _rascunho(copia, exemplos=[exemplo])
    assert "nome_fora_do_pacote" in _rascunho("Vi a sua semana, e o Zefirino também.", exemplos=[exemplo])
    assert _rascunho("Vi a sua semana: 3 treinos.", exemplos=[exemplo]) == set()


def test_rascunho_do_periodo_numeros_diagnostico_causa_e_conselho_valem():
    assert "numero_fora_do_pacote" in _rascunho("Vi 7 treinos na sua semana.")
    assert "numero_por_extenso" in _rascunho("Vi três treinos na sua semana.")
    assert "linguagem_conselho" in _rascunho("Vi a sua semana. Treinem menos.")
    assert "linguagem_causa" in _rascunho("Vi a sua semana, por causa do calor.")
    assert "linguagem_diagnostico" in _rascunho("Vi a sua semana: fadiga.")


def test_rascunho_do_periodo_nome_de_aluno_conhecido():
    assert "nome_fora_do_pacote" in _rascunho("Vi a sua semana.\nBelmira fez 3 treinos.", nomes=("Belmira Fixture",))


def test_ramo_de_periodo_so_pelo_pacote():
    """O pacote `fatos_treino` continua no ramo do treino (700); o `fatos_periodo`, no do período (1000)."""
    assert cp.e_periodo(_pacote()) and not cp.e_periodo({"versao": "fatos_treino@3"}) and not cp.e_periodo({})


# ------------------------------------------------------------------ pureza
def test_funcao_pura_sem_banco_rede_nem_log():
    fonte = Path(cp.__file__).read_text(encoding="utf-8")
    assert not re.search(r"^\s*(import|from)\s+(sqlalchemy|httpx|requests|socket|logging|app\.db|app\.llm\.camada)", fonte, re.M)


def _pacote_treino():
    caminho = AQUI.parents[3] / "tests" / "fixtures" / "meta9" / "oraculo.py"
    return _modulo("oraculo_meta9_815", caminho).PACOTES["F01"]


O_PACOTE_TREINO = _pacote_treino()


def test_frase_da_forma_na_quinzena_nao_reprova():
    """#847: "do domingo anterior à quinzena" passa nas checagens (a diferença do TSB vem do pacote)."""
    texto = FORMA_OK.replace("\nVoc", "\nO TSB ficou 4,0 acima do domingo anterior à quinzena.\nVoc")
    assert _motivos(texto) == set()
    assert "numero_fora_do_pacote" in _motivos(texto.replace("4,0 acima", "5,0 acima"))


# ------------------------------------------------------------------ #880: frases de ausência e o "há" de tempo (checagens_periodo@2)
def test_frases_de_ausencia_com_ha_passam_na_forma_do_periodo_e_o_ha_de_tempo_nao():
    pacote = _pacote("TP02")
    abertura = "Foram 6 treinos nas 2 semanas, com 365 min e 63,00 km.\n"
    for fim in ("Não há carga pela PSE.\nNão consta check-in.", "Não existe série de forma.\nFaltam dados de clima."):
        assert "forma_sem_verbo" not in _motivos(abertura + fim, pacote=pacote), fim
    assert "forma_sem_verbo" in _motivos(abertura + "Última carga há 3 dias.\nTreino de há duas semanas.", pacote=pacote)


def test_o_rascunho_nao_tem_a_regra_de_verbo_e_nao_muda_com_a_lista():
    assert "forma_sem_verbo" not in cr.MOTIVOS
    assert cr.VERSAO == "checagens_rascunho@4"
