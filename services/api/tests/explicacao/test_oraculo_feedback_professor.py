"""Oráculo do rascunho, do botão da IA e dos resumos (issue #757, ADR 0019), com provedor falso, sem rede.

Três camadas:
1. **Roda já, com código real:** o filtro `atletas_do_professor`, os desfazeres, a exclusão da conta, o `Redator`, o pedido do botão
   (`prompt_feedback`) e as funções puras e listas da `checagens_feedback`.
2. **Roda já, com a referência** (`oraculo_feedback.py`): os exemplos do professor, o corte, a cópia literal e as contas dos resumos; e a
   prova de que o oráculo REPROVA montagens erradas (a do aluno desconectado em primeiro lugar).
3. **Espera a implementação (`skip`):** `checagens_feedback@7` e `fatos_treino@3` (#755). `checagens_rascunho` (#754) e `checagens_periodo` (#815)
   já existem e rodam aqui. A assinatura usada é a deles; quem a mudar ajusta o teste no mesmo PR.

Fonte: regra própria do projeto, sem artigo (ADR 0019). Valores esperados escritos à mão nas fixtures. Nota: docs/metricas/feedback-professor-oraculo.md.
"""

import copy
import importlib
import importlib.util
import json
import re
import sys
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest
from app.explicacao import checagens as fb
from app.explicacao import fatos_treino as ft
from app.llm import prompt_feedback
from app.servicos import carga_textos
from app.servicos.carga_pse_leitura import duracao_pt
from app.servicos.distancia_texto import distancia_da_atividade


def _modulo(nome, caminho):
    spec = importlib.util.spec_from_file_location(nome, caminho)
    m = importlib.util.module_from_spec(spec)
    sys.modules[nome] = m
    spec.loader.exec_module(m)
    return m


AQUI = Path(__file__).parent
O = _modulo("oraculo_feedback_757", AQUI / "oraculo_feedback.py")
META9 = _modulo("oraculo_meta9_757", AQUI.parents[3] / "tests" / "fixtures" / "meta9" / "oraculo.py")

EX = O.carregar("exemplos")
RA = O.carregar("rascunho")
BT = O.carregar("botao_ia")
RE = O.carregar("resumos")
CENARIOS = {c["id"]: c for c in EX["cenarios"]}
TEXTOS_EXEMPLO = {f["id"]: f["texto"] for f in EX["feedbacks"]}
TEM_V7 = int(fb.VERSAO.split("@")[1]) >= 7
TEM_FATOS_V3 = int(ft.VERSAO.split("@")[1]) >= 3
SEM_CHECKIN = {"estado": "sem_checkin"}


def _pacote(caso):
    p = copy.deepcopy(META9.PACOTES[caso["pacote"]])
    if caso.get("sem_checkin"):
        p.update(versao="fatos_treino@3", checkin=dict(SEM_CHECKIN), carga_pse=dict(SEM_CHECKIN))
    return p


def _ids(lista):
    return [x["id"] for x in lista]


# ------------------------------------------------------------------ só dado sintético
def test_so_dado_sintetico():
    bruto = "".join(p.read_text(encoding="utf-8") for p in O.PASTA.glob("*.json"))
    assert not re.search(r"[\w.]+@[\w.]+\.\w+|https?://|www\.", bruto)
    assert not re.search(r"\b\d{2}\s?\d{4,5}-?\d{4}\b", bruto)
    assert all(a["nome"].startswith("Aluno Fixture") for a in EX["alunos"].values())
    assert all(n.startswith("Professor Fixture") for n in EX["professores"].values())


def test_o_nome_sintetico_esta_no_exemplo_do_aluno_desconectado():
    do_c = [f for f in EX["feedbacks"] if f["aluno"] == "c"]
    assert all(EX["marcador_desconectado"] in f["texto"] for f in do_c)
    assert any(EX["nome_sintetico"] in f["texto"] for f in do_c)
    assert not any(EX["nome_sintetico"] in f["texto"] for f in EX["feedbacks"] if f["aluno"] != "c")
    assert EX["marcador_desconectado"] == "MARCADOR-ALUNO-DESCONECTADO-123"  # o da ADR 0019, item 3


# ------------------------------------------------------------------ exemplos: condição 1
@pytest.mark.parametrize("invertida", [False, True], ids=["ordem_normal", "criacao_invertida"])
@pytest.mark.parametrize("ident", list(CENARIOS))
def test_exemplos_por_cenario(session, tmp_path, ident, invertida):
    problemas = O.rodar_cenario(session, EX, CENARIOS[ident], _pacote({"pacote": "F01"}), tmp_path, criacao_invertida=invertida)
    assert problemas == []


def test_cenarios_cobrem_os_caminhos_da_adr():
    passos = {p["tipo"] for c in CENARIOS.values() for p in c["passos"]}
    assert passos >= {"desconectar_pelo_atleta", "desconectar_pelo_professor", "revogar", "termo_antigo", "sem_consentimento",
                      "excluir_conta", "reconectar", "novo_feedback", "apagar", "editar"}
    assert all(len(c["esperados"]) <= O.EXEMPLOS_MAX for c in CENARIOS.values())


def _sem_filtro(session, mundo, professor_id, pacote, agora):
    """Erro 1: todos os feedbacks do professor, conectado ou não."""
    dele = [f for f in mundo["feedbacks"] if mundo["professores"][f["professor"]] == professor_id]
    return O.pedido(pacote, sorted(dele, key=lambda f: f["enviado_em"])[-10:])


def _sem_data_do_consentimento(session, mundo, professor_id, pacote, agora):
    """Erro 2: filtra o aluno visível, mas ignora `enviado_em >= consentimento_em`."""
    visiveis = set(session.scalars(O.select(O.Atleta.id).where(O.Atleta.id.in_(O.atletas_do_professor(professor_id, agora)))))
    dele = [f for f in mundo["feedbacks"]
            if mundo["professores"][f["professor"]] == professor_id and mundo["alunos"][f["aluno"]] in visiveis]
    return O.pedido(pacote, sorted(dele, key=lambda f: f["enviado_em"])[-10:])


def _de_qualquer_professor(session, mundo, professor_id, pacote, agora):
    """Erro 3: mistura os feedbacks de outro professor."""
    return O.pedido(pacote, sorted(mundo["feedbacks"], key=lambda f: f["enviado_em"])[-10:])


def _onze(session, mundo, professor_id, pacote, agora):
    """Erro 4: manda um exemplo a mais (o 11º)."""
    antes, O.EXEMPLOS_MAX = O.EXEMPLOS_MAX, 11
    try:
        return O.montar_de_referencia(session, mundo, professor_id, pacote, agora)
    finally:
        O.EXEMPLOS_MAX = antes


def _mais_novo_primeiro(session, mundo, professor_id, pacote, agora):
    return O.pedido(pacote, O.selecionar_exemplos(session, mundo, professor_id, agora)[::-1])


@pytest.mark.parametrize("montar,cenario,problema", [
    (_sem_filtro, "desconectado_pelo_atleta", "vazou:aluno_desconectado"),
    (_sem_filtro, "desconectado_pelo_professor", "vazou:e14"),
    (_sem_filtro, "conta_excluida", "vazou:aluno_desconectado"),
    (_sem_data_do_consentimento, "reconexao_nao_traz_o_antigo", "vazou:aluno_desconectado"),
    (_sem_data_do_consentimento, "reconexao_com_feedback_novo", "vazou:e14"),
    (_de_qualquer_professor, "outro_professor", "vazou:e14"),
    (_onze, "desconectado_pelo_atleta", "vazou:e02"),
    (_mais_novo_primeiro, "todos_conectados", "ordem"),
], ids=lambda x: getattr(x, "__name__", x))
def test_o_oraculo_reprova_a_montagem_errada(session, tmp_path, montar, cenario, problema):
    problemas = O.rodar_cenario(session, EX, CENARIOS[cenario], _pacote({"pacote": "F01"}), tmp_path, montar=montar)
    assert problema in problemas, problemas


def test_o_oraculo_nao_passa_vazio(session, tmp_path):
    """Quem não manda exemplo nenhum também reprova (os dos conectados têm de APARECER)."""
    montar = lambda s, m, p, pacote, agora: O.pedido(pacote, [])  # noqa: E731
    problemas = O.rodar_cenario(session, EX, CENARIOS["todos_conectados"], {}, tmp_path, montar=montar)
    assert "faltou:e05" in problemas and "faltou:e14" in problemas


def test_o_oraculo_olha_tambem_o_conversar():
    provedor = O.ProvedorQueGrava(roteiro=["ok"])
    O.redator(provedor).conversar([{"role": "user", "content": TEXTOS_EXEMPLO["e14"]}], [])
    assert EX["marcador_desconectado"] in provedor.pedidos[0]


@pytest.mark.parametrize("ident", ["F01", "F05", "F06"])
def test_pedido_do_botao_do_atleta_nao_leva_texto_de_professor(ident):
    """ADR 0019, item 3, regra 6: o botão usa o prompt e o pacote da 0013, nada mais."""
    provedor = O.ProvedorQueGrava()
    O.redator(provedor).redigir(prompt_feedback.TEXTO, _pacote({"pacote": ident}))
    (enviado,) = provedor.pedidos
    assert "MARCADOR-" not in enviado and EX["nome_sintetico"] not in enviado
    assert not any(t in enviado for t in TEXTOS_EXEMPLO.values())


# ------------------------------------------------------------------ corte e cópia
@pytest.mark.parametrize("caso", EX["cortes"], ids=_ids(EX["cortes"]))
def test_corte_do_exemplo(caso):
    if "partes" in caso:
        texto = " ".join(letra * n + fim for letra, n, fim in caso["partes"])
    else:
        texto = " ".join([caso["palavra"][0]] * caso["palavra"][1])
    assert len(texto) == caso["tamanho_original"]
    cortado = O.cortar_exemplo(texto)
    assert len(cortado) == caso["tamanho_esperado"] and texto.startswith(cortado)
    assert not cortado.endswith((" ", "...", "…"))


@pytest.mark.parametrize("caso", EX["copias"], ids=_ids(EX["copias"]))
def test_copia_de_oito_palavras(caso):
    assert O.copia_de_exemplo(caso["texto"], [TEXTOS_EXEMPLO[caso["exemplo"]]]) is caso["copia"]


# ------------------------------------------------------------------ textos do rascunho, com o que já existe
def _pelas_pecas_de_hoje(pacote, texto):
    """Os motivos que as funções puras e as listas atuais já pegam (o rascunho libera primeira pessoa e "professor")."""
    plano = fb._plano(texto)
    achados = fb._numeros(pacote, texto, plano)
    mascarado = fb._mascarar_rotulos(plano, pacote)
    for codigo, lista in (("linguagem_diagnostico", fb.DIAGNOSTICO), ("linguagem_culpa", fb.CULPA),
                          ("linguagem_promessa", fb.PROMESSA), ("linguagem_causa", fb.CAUSA), ("linguagem_conselho", fb.CONSELHO)):
        if fb._tem_termo(mascarado, lista):
            achados.add(codigo)
    if re.search(r"[*`]|__", texto):
        achados.add("forma_markdown")
    if O.copia_de_exemplo(texto, list(TEXTOS_EXEMPLO.values())):
        achados.add("copia_de_exemplo")
    if fb._nome_proprio(texto):
        achados.add("nome_fora_do_pacote")
    achados |= fb._dor_e_atalhos(plano, pacote) & {"dor_regra", "dor_nao_marcada"}
    return achados


BOAS_RASCUNHO = [(c["id"], _pacote(c), c["boa"]) for c in RA["textos"]] + [
    (t["id"], t["pacote"], t["rascunho_boa"]) for t in RE["textos"]]


@pytest.mark.parametrize("ident,pacote,texto", BOAS_RASCUNHO, ids=[b[0] for b in BOAS_RASCUNHO])
def test_rascunho_bom_nao_tem_o_que_as_pecas_de_hoje_pegam(ident, pacote, texto):
    achados = _pelas_pecas_de_hoje(pacote, texto)
    # a regra de dor de hoje exige a frase quando marcada; no rascunho ela é opcional e, no período, é a do plural
    if "Você registrou dor em" in texto:
        achados -= {"dor_regra", "dor_nao_marcada"}
    assert achados == set()
    assert len(texto) <= (1000 if ident.startswith("TP") else 700)


@pytest.mark.parametrize("caso", RA["textos"], ids=_ids(RA["textos"]))
def test_rascunho_ruim_e_pego_pelas_pecas_de_hoje(caso):
    for ruim in caso["ruins"]:
        esperados = set(ruim["motivos"]) - {"checkin_inexistente_citado"}  # regra nova (ADR 0019, 2A)
        achados = _pelas_pecas_de_hoje(_pacote(caso), ruim["texto"])
        if ruim.get("lacuna_de_hoje"):
            assert not esperados & achados, "a lacuna fechou: tire `lacuna_de_hoje` da fixture"
        else:
            assert esperados <= achados, (ruim["texto"], achados)


# ------------------------------------------------------------------ caminhos
@pytest.mark.parametrize("caso", RA["caminhos"] + BT["caminhos"], ids=_ids(RA["caminhos"] + BT["caminhos"]))
def test_caminho_e_coerente(caso):
    assert caso["chamadas"] == len(caso["respostas_provedor"])
    assert set(caso["respostas_provedor"]) <= {"boa", "ruim", "erro", "tempo", "limite", "vazio"}
    if caso.get("grava_texto"):
        assert caso["respostas_provedor"] == ["boa"] and caso["estado"] == "pronto"
    if caso["id"].startswith("BT"):
        assert caso["conta_no_limite"] == bool(caso["chamadas"])  # só conta quando chama o provedor (ADR 0019, item 9)
    else:
        assert "grava_texto" not in caso  # o rascunho nunca é gravado


FALHAS = [c for c in RA["caminhos"] if c["respostas_provedor"][:1] and c["respostas_provedor"][0] in ("erro", "tempo", "limite", "vazio")]


@pytest.mark.parametrize("caso", FALHAS, ids=_ids(FALHAS))
def test_motivo_da_falha_e_o_do_redator_real(caso):
    provedor = O.ProvedorQueGrava(modo=caso["respostas_provedor"][0])
    r = O.redator(provedor).redigir("prompt sintético", {})
    assert r.texto is None and r.motivo == caso["motivo"] and len(provedor.pedidos) == 1


def test_caminhos_cobrem_os_estados():
    assert {c["estado"] for c in RA["caminhos"]} == {"ok", "sem_rascunho", "limite_de_uso", "nao_encontrado", "nao_elegivel"}
    assert {c["estado"] for c in BT["caminhos"]} == {"pronto", "indisponivel", "limite_de_uso", "nao_encontrado", "nao_elegivel"}
    guardados = {c["guardado"] for c in BT["caminhos"]}
    assert guardados >= {"pronto_em_dia", "nenhum", "sem_feedback"} | {
        f"desatualizado_{m}" for m in ("checkin", "versao", "noite", "clima", "tipo", "transicao")}  # `servicos.feedback`
    for chave in ("sem_checkin", "sem_professor", "com_feedback_do_professor", "nao_elegivel", "de_outro_atleta"):
        assert any(c.get(chave) for c in BT["caminhos"]), chave


# ------------------------------------------------------------------ resumos
@pytest.mark.parametrize("caso", RE["periodos"], ids=_ids(RE["periodos"]))
def test_valores_do_resumo_feitos_a_mao(caso):
    assert O.resumir(caso, RE["vigencias"][caso["vigencias"]]) == caso["esperado"]
    estado = O.estado_do_periodo(date.fromisoformat(caso["hoje"]), caso["escopo"], date.fromisoformat(caso["inicio"]))
    assert estado == "fechada"


COM_FORMA = [p for p in RE["periodos"] if "forma" in p]
FORMA_OK = [p for p in COM_FORMA if p["forma"]["estado"] == "ok"]


def test_os_quatro_ajustes_do_adendo_25_estao_nas_fixtures():
    """Cada ajuste de `fatos_periodo@1` (ADR 0004, adendo 25) tem ao menos um período que o exercita."""
    esperados = [p["esperado"] for p in RE["periodos"]]
    # 1: diferença de CTL, ATL e TSB (domingo menos o domingo anterior), em texto
    assert FORMA_OK and all(set(p["esperado"]["forma_diferenca"]) == {"ctl", "atl", "tsb"} for p in FORMA_OK)
    # 2: os três estados da forma, e números só em `ok`
    assert {p["forma"]["estado"] for p in COM_FORMA} == {"ok", "poucos_dias", "sem_serie"}
    assert all(set(p["forma"]) == {"estado"} for p in COM_FORMA if p["forma"]["estado"] != "ok")
    assert all("forma_diferenca" not in p["esperado"] for p in COM_FORMA if p["forma"]["estado"] != "ok")
    # 3: TSB com sinal, e ao menos um negativo e um positivo
    assert any(p["forma"]["domingo"]["tsb"] < 0 for p in FORMA_OK) and any(p["forma"]["domingo"]["tsb"] > 0 for p in FORMA_OK)
    # 4: carga e carga pela PSE `null` quando nenhum treino tem o dado; `treinos_sem_carga` com a soma parcial
    assert any(c is None for e in esperados for c in e["carga_por_semana"])
    assert any(u is None for e in esperados for u in e["ua_por_semana"])
    assert any(n > 0 and c is not None for e in esperados for c, n in zip(e["carga_por_semana"], e["treinos_sem_carga_por_semana"]))
    assert any(p["escopo"] == "quinzena" and any(n > 0 for n in p["esperado"]["treinos_sem_carga_por_semana"]) for p in RE["periodos"])


@pytest.mark.parametrize("caso", FORMA_OK, ids=_ids(FORMA_OK))
def test_tsb_e_ctl_menos_atl_do_mesmo_dia(caso):
    """O TSB das entradas é `ctl - atl` do mesmo dia (`serie_carga@2`): a conta da fixture não se contradiz."""
    for dia in ("domingo", "anterior"):
        f = caso["forma"][dia]
        assert f["tsb"] == f["ctl"] - f["atl"]


@pytest.mark.parametrize("caso", FORMA_OK, ids=_ids(FORMA_OK))
def test_texto_da_forma_do_oraculo_e_o_da_api(caso):
    """O oráculo escreve o `*_texto` como a API (`carga_textos`): 1 casa, vírgula, TSB com sinal e o menos U+2212."""
    d = caso["forma"]["domingo"]
    f = O.forma_do_pacote(caso["forma"])
    assert f["ctl_texto"] == carga_textos.numero_texto(d["ctl"]) and f["atl_texto"] == carga_textos.numero_texto(d["atl"])
    assert f["tsb_texto"] == carga_textos.tsb_texto(d["tsb"])
    assert f["tsb_texto"][0] in ("+", O.MENOS)


def test_tsb_texto_a_mao():
    assert O.tsb_texto(2.0) == "+2,0" and O.tsb_texto(-13.0) == "\u221213,0" and O.tsb_texto(0.0) == "0,0"
    assert O.diferenca_texto(2.0) == "2,0 acima" and O.diferenca_texto(-8.0) == "8,0 abaixo"
    assert O.diferenca_texto(0.0) == "sem diferença" and O.diferenca_texto(0.04) == "sem diferença"  # decisão da #816


@pytest.mark.parametrize("caso", RE["elegibilidade"], ids=_ids(RE["elegibilidade"]))
def test_periodo_fechado_janela_e_chave(caso):
    estado = O.estado_do_periodo(date.fromisoformat(caso["hoje"]), caso["escopo"], date.fromisoformat(caso["inicio"]), caso.get("treinos"))
    assert estado == caso["estado"]


def test_tipos_omitidos_sao_os_com_menos_treinos():
    t = RE["tipos_omitidos"]
    ordem = sorted(t["treinos_por_tipo"], key=lambda k: -t["treinos_por_tipo"][k])
    assert ordem[:3] == t["entram"] and len(ordem) - 3 == t["tipos_omitidos"]


@pytest.mark.parametrize("caso", RE["textos"], ids=_ids(RE["textos"]))
def test_pacote_do_periodo_bate_com_o_esperado_e_nao_tem_identificacao(caso):
    (periodo,) = [p for p in RE["periodos"] if p["id"] == caso["periodo"]]
    e, p = periodo["esperado"], caso["pacote"]
    assert p["periodo"]["treinos"] == e["treinos"]
    assert p["periodo"]["duracao_texto"] == duracao_pt(e["minutos"])
    ((modalidade, soma),) = e["por_modalidade"].items()  # os textos usam períodos de uma modalidade só
    assert p["periodo"]["distancia_texto"] == distancia_da_atividade(modalidade, soma["m"])
    assert [{t["tipo"]: [t["previsto"], t["feito"]] for t in s["tipos"]} if s["estado"] == "ok" else s["estado"]
            for s in p["semana_padrao"]] == e["semana_padrao"]
    assert all("tipos" not in s for s in p["semana_padrao"] if s["estado"] != "ok")  # sem semana-padrão, sem `tipos`
    assert {k: p["checkins"][k] for k in ("com", "sem", "atalhos")} == e["checkins"]
    assert p["carga"] == O.carga_do_pacote(periodo["escopo"], e)  # `null` sem dado, `treinos_sem_carga` só quando maior que 0
    assert p["forma"] == O.forma_do_pacote(periodo["forma"])  # estado e, só em `ok`, os seis textos
    bruto = json.dumps(p, ensure_ascii=False)
    assert len(bruto) <= 3500  # ADR 0019, item 5
    assert not re.search(r"\d{4}-\d{2}-\d{2}|atleta|atividade_id|observacao|sono_h|vfc|nome", bruto)


@pytest.mark.parametrize("caso", RE["textos"], ids=_ids(RE["textos"]))
def test_textos_do_periodo_com_as_pecas_de_hoje(caso):
    p = caso["pacote"]
    boa = caso["ia_boa"]
    assert fb._numeros(p, boa, fb._plano(boa)) == set()
    assert fb._linguagem(boa, fb._plano(boa), p) == set() and not fb._nome_proprio(boa)
    assert 3 <= len(boa.split("\n")) <= 6 and len(boa) <= 900 and all(len(x) <= 140 for x in boa.split("\n"))
    for ruim in caso["ruins"]:
        achados = fb._numeros(p, ruim["texto"], fb._plano(ruim["texto"])) | fb._linguagem(ruim["texto"], fb._plano(ruim["texto"]), p)
        assert set(ruim["motivos"]) <= achados, (ruim["texto"], achados)


COM_FORMA_NO_TEXTO = [c for c in RE["textos"] if "ia_boa_forma" in c or "ruins_forma" in c]


@pytest.mark.parametrize("caso", COM_FORMA_NO_TEXTO, ids=_ids(COM_FORMA_NO_TEXTO))
def test_textos_com_a_forma_com_as_pecas_de_hoje(caso):
    """Hoje: os números do texto bom estão no pacote, e as siglas CTL, ATL e TSB ainda são nome próprio para a `checagens_feedback`
    (a regra de só valerem com a forma `ok` e o sinal do TSB são da `checagens_periodo`, #815, e rodam em `test_checagens_periodo_forma_e_tsb_com_sinal`)."""
    p = caso["pacote"]
    for chave in ("ia_boa_forma", "ia_boa_forma_hifen"):
        if chave in caso:
            texto = caso[chave]
            assert p["forma"]["estado"] == "ok" and fb._numeros(p, texto, fb._plano(texto)) == set()
            assert 3 <= len(texto.split("\n")) <= 6 and len(texto) <= 900 and all(len(x) <= 140 for x in texto.split("\n"))
    for ruim in caso.get("ruins_forma", []):
        if p["forma"]["estado"] != "ok":  # sem números no pacote: o que as peças de hoje já pegam
            assert set(ruim["motivos"]) <= _pelas_pecas_de_hoje(p, ruim["texto"]), ruim["texto"]


# ------------------------------------------------------------------ espera a implementação
def _espera(nome):
    if importlib.util.find_spec(nome) is None:
        pytest.skip(f"{nome} ainda não existe")
    return importlib.import_module(nome)


@pytest.mark.parametrize("caso", RA["textos"], ids=_ids(RA["textos"]))
def test_checagens_rascunho(caso):
    """Proposta: `checagens_rascunho.checar_texto(pacote, texto, exemplos) -> fb.Resultado` (#754)."""
    cr = _espera("app.explicacao.checagens_rascunho")
    exemplos = list(TEXTOS_EXEMPLO.values())
    r = cr.checar_texto(_pacote(caso), caso["boa"], exemplos)
    assert r.aprovado, r.motivos
    for ruim in caso["ruins"]:
        r = cr.checar_texto(_pacote(caso), ruim["texto"], exemplos)
        assert not r.aprovado and set(ruim["motivos"]) <= set(r.motivos), (ruim["texto"], r.motivos)


@pytest.mark.parametrize("caso", RE["textos"], ids=_ids(RE["textos"]))
def test_checagens_periodo(caso):
    """`checagens_periodo.checar_texto(pacote, texto) -> fb.Resultado` (#815); a `ia_boa` passa e cada `ruins` reprova pelos motivos esperados."""
    cp = _espera("app.explicacao.checagens_periodo")
    r = cp.checar_texto(caso["pacote"], caso["ia_boa"])
    assert r.aprovado, r.motivos
    for ruim in caso["ruins"]:
        r = cp.checar_texto(caso["pacote"], ruim["texto"])
        assert not r.aprovado and set(ruim["motivos"]) <= set(r.motivos), (ruim["texto"], r.motivos)


@pytest.mark.parametrize("caso", COM_FORMA_NO_TEXTO, ids=_ids(COM_FORMA_NO_TEXTO))
def test_checagens_periodo_forma_e_tsb_com_sinal(caso):
    """Adendo 25: CTL, ATL e TSB só com `forma.estado = ok`; o TSB com o `tsb_texto` do pacote (o "-" vale pelo "−"), senão
    `numero_fora_do_pacote`; com TSB negativo (TP08) e positivo (TP02) (#815)."""
    cp = _espera("app.explicacao.checagens_periodo")
    for chave in ("ia_boa_forma", "ia_boa_forma_hifen"):
        if chave in caso:
            r = cp.checar_texto(caso["pacote"], caso[chave])
            assert r.aprovado, (chave, r.motivos)
    for ruim in caso.get("ruins_forma", []):
        r = cp.checar_texto(caso["pacote"], ruim["texto"])
        assert not r.aprovado and set(ruim["motivos"]) <= set(r.motivos), (ruim["texto"], r.motivos)


@pytest.mark.skipif(not TEM_V7, reason="espera a checagens_feedback@7 (#755)")
@pytest.mark.parametrize("caso", BT["textos_sem_checkin"], ids=_ids(BT["textos_sem_checkin"]))
def test_botao_sem_checkin_nas_checagens(caso):
    pacote = _pacote({**caso, "sem_checkin": True})
    r = fb.checar_texto(pacote, caso["boa"])
    assert r.aprovado, r.motivos
    for ruim in caso["ruins"]:
        r = fb.checar_texto(pacote, ruim["texto"])
        assert not r.aprovado and set(ruim["motivos"]) <= set(r.motivos), (ruim["texto"], r.motivos)


@pytest.mark.parametrize("caso", BT["textos_sem_checkin"], ids=_ids(BT["textos_sem_checkin"]))
def test_botao_sem_checkin_com_as_pecas_de_hoje(caso):
    """O bom não tem número fora do pacote nem linguagem proibida, já antes da @7."""
    pacote = _pacote({**caso, "sem_checkin": True})
    plano = fb._plano(caso["boa"])
    assert fb._numeros(pacote, caso["boa"], plano) == set() and fb._linguagem(caso["boa"], plano, pacote) == set()


@pytest.mark.skipif(not TEM_FATOS_V3, reason="espera o fatos_treino@3 (#755)")
def test_fatos_sem_checkin_nao_levam_nada_do_checkin():
    atividade = SimpleNamespace(modalidade="natacao", subtipo=None, tipo_treino=None, duracao_s=2400, distancia_m=1600, fc_media=128)
    linha_base = ft.lb.linha_base(ft.lb.Treino(id="s", inicio=O.momento("2030-03-06T09:00:00+00:00"), dia=date(2030, 3, 6),
                                               modalidade="natacao", tipo_treino=None, valores={"fc_media": 128.0}), [])
    p = ft.fatos_treino(atividade, None, linha_base, {}, None, ft.CargaFatos("sem_carga", motivo="modalidade_sem_carga"), None)
    assert p["checkin"] == SEM_CHECKIN and p["carga_pse"] == SEM_CHECKIN
