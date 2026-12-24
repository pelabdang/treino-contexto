"""O "Gerar feedback da IA" de semana e quinzena, o do atleta (issue #821, P1.8; ADR 0019, itens 4 a 8; adendo 25 da ADR 0004).

Tudo sintético, provedor falso que GRAVA os pedidos, sem rede. O oráculo é `fixtures/feedback_professor/resumos.json` (pacotes `TP02` a `TP08` e textos
bons e ruins calculados à mão, os mesmos da #815); o que sai do banco (o pacote de verdade) está nos testes de "nunca vai ao provedor". Nenhuma chamada
ao Groq: a rodada de verdade é a #836. Fonte: regra própria do projeto, sem artigo. Nota: docs/modulos/camada-llm.md.
"""

import copy
import importlib.util
import json
import logging
import re
import sys
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest
from app.db.models import (
    Assessoria,
    Atividade,
    Atleta,
    CheckinTreino,
    FeedbackIaPeriodo,
    FeedbackProfessor,
    Professor,
    RecuperacaoDia,
)
from app.explicacao import checagens_periodo, fatos_periodo
from app.llm import limites_feedback as lim
from app.llm import prompt_periodo
from app.llm.camada import ErroProvedor, ProvedorFalso, Redator, TempoLimite
from app.servicos import feedback_ia, feedback_ia_periodo
from app.servicos.feedback_ia import RODAPE_ATLETA, RODAPE_TESTE
from sqlalchemy import select

_spec = importlib.util.spec_from_file_location("oraculo_feedback_821", Path(__file__).parents[1] / "explicacao" / "oraculo_feedback.py")
O = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = O
_spec.loader.exec_module(O)

_spec2 = importlib.util.spec_from_file_location("test_fatos_periodo_878", Path(__file__).parents[1] / "explicacao" / "test_fatos_periodo.py")
_FP = importlib.util.module_from_spec(_spec2)
sys.modules[_spec2.name] = _FP
_spec2.loader.exec_module(_FP)
FP_ENTRADA, PERIODOS_R = _FP._entrada, _FP.PERIODOS

RE = O.carregar("resumos")
CASOS = {t["id"]: t for t in RE["textos"]}
IDS = sorted(CASOS)
INICIO = date(2030, 3, 4)
AGORA = datetime(2030, 3, 20, 12, 0, tzinfo=UTC)
M_TEXTO = "MARCADOR-TEXTO-REPROVADO-821"
M_ERRO = "MARCADOR-EXCECAO-821"
M_OBS = "MARCADOR-OBSERVACAO-821"
M_NOME = "MARCADOR-NOME-821"
M_PROF = "MARCADOR-PROFESSOR-821"
M_ARQUIVO = "MARCADOR-ARQUIVO-821"


class Roteiro(ProvedorFalso):
    """Responde na ordem do roteiro (texto ou exceção) e GRAVA cada pedido. `antes` roda no começo de cada chamada."""

    def __init__(self, *respostas):
        super().__init__()
        self.respostas, self.pedidos, self.antes = list(respostas), [], None

    def completar(self, sistema, usuario, timeout_s):
        self.pedidos.append((sistema, usuario))
        if self.antes:
            self.antes()
        r = self.respostas.pop(0)
        if isinstance(r, BaseException):
            raise r
        return r

    @property
    def tudo(self):
        return "\n".join(s + "\n" + u for s, u in self.pedidos)


def redator(prov):
    return Redator(prov, "falso", "falso-1")


@pytest.fixture
def atleta(session):
    a = Atleta(nome="Atleta Ficticio")
    session.add(a)
    session.commit()
    return a


@pytest.fixture
def pacote_de(monkeypatch):
    """Troca o pacote que o serviço lê do banco pelo do oráculo; devolve o dicionário vivo (o teste pode trocar `["p"]`)."""
    vivo = {"p": None}
    monkeypatch.setattr(feedback_ia_periodo, "_fatos_do_periodo", lambda *a, **k: copy.deepcopy(vivo["p"]))

    def usar(ident):
        vivo["p"] = copy.deepcopy(CASOS[ident]["pacote"])
        return vivo

    return usar


def pedir(session, atleta, prov, escopo="semana", ao_chamar=None, agora=AGORA):
    return feedback_ia_periodo.pedir(session, atleta.id, escopo, INICIO, redator(prov), lambda: agora, ao_chamar)


def linha(session, atleta):
    return session.scalars(select(FeedbackIaPeriodo).where(FeedbackIaPeriodo.atleta_id == atleta.id)).first()


def todas(session, atleta):
    return session.scalars(select(FeedbackIaPeriodo).where(FeedbackIaPeriodo.atleta_id == atleta.id)).all()


def colunas(fb):
    return " | ".join(str(getattr(fb, c.name)) for c in FeedbackIaPeriodo.__table__.columns)


def ruim_de(ident, n=0):
    return CASOS[ident]["ruins"][n]


# ------------------------------------------------------------------ o prompt
def test_prompt_dentro_do_teto_e_sem_nada_de_professor():
    assert len(prompt_periodo.TEXTO) <= lim.PROMPT_MAX_CARACTERES
    assert prompt_periodo.VERSAO == "feedback_periodo_prompt@4"
    baixo = prompt_periodo.TEXTO.casefold()
    for proibido in ("exemplo", "feedbacks antigos", "estilo do professor"):
        assert proibido not in baixo
    # o prompt não cita o que o pacote não traz: observação, data (sono, VFC e FC de repouso entram na `@3`, #897, só com o bloco `recuperacao`)
    for proibido in ("observação", "dd/mm", "aaaa"):
        assert proibido not in baixo
    assert 'só se "fatos.recuperacao" existir' in prompt_periodo.TEXTO


def test_prompt_e_pacote_maximo_cabem_no_limite_por_minuto_do_provedor():
    """O mesmo desenho da #395: 3,3 caracteres por token, prompt + pacote (3.500) + saída (1.200) abaixo dos 8.000 por minuto."""
    tokens = (len(prompt_periodo.TEXTO) + lim.PACOTE_MAX_CARACTERES) / 3.3 + 1200
    assert tokens < 8000


def test_o_prompt_diz_as_regras_do_atleta_de_periodo():
    t = prompt_periodo.TEXTO
    for trecho in ("NUNCA elogie", "segunda pessoa", "Você registrou dor em N treinos.", 'só se "forma.estado" for "ok"', 'nunca "0 pontos"',
                   "De 3 a 6 linhas", "até 140 caracteres", "até 900 no total", "o TSB sempre com o sinal"):
        assert trecho in t, trecho


def test_as_frases_prontas_do_prompt_passam_nas_checagens_de_periodo():
    """A frase de `poucos_dias` e a da dor que o prompt manda copiar são aprovadas pelas `checagens_periodo@1` (TP04: poucos dias; TP02: dor em 2)."""
    frase = "A forma ainda tem poucos dias de histórico."
    assert frase in prompt_periodo.TEXTO
    texto = "\n".join(["Foram 6 treinos nas 2 semanas, com 365 min e 63,00 km.", frase, "Você marcou cansaço em 1 treino."])
    assert checagens_periodo.checar_texto(CASOS["TP04"]["pacote"], texto).aprovado
    assert checagens_periodo.frase_dor(2) in CASOS["TP02"]["ia_boa"] and 'EXATAMENTE "Você registrou dor em N treinos."' in prompt_periodo.TEXTO


def test_prompt_v2_toda_linha_tem_verbo_e_as_frases_de_ausencia_passam_nas_checagens():
    """#878: a rodada da #836 reprovou 2 de 8 por `forma_sem_verbo` (R06, sem carga pela PSE e sem check-in). Medido em memória: "Não há ..." reprovava
    (o "há" não estava em `checagens.VERBOS`); "teve", "ficou" e "foi" passam. Desde a #880 (`checagens_feedback@8`, `checagens_periodo@2`) o "há" do haver
    também passa; o prompt `@3` (#897) já não proíbe o "há"."""
    t = prompt_periodo.TEXTO
    for frase in ("Nenhum treino teve carga pela PSE.", "Nenhum treino teve carga em pontos.", "Nenhum treino teve check-in.", "Os 2 treinos ficaram sem check-in."):
        assert frase in t, frase
    assert 'nunca "há"' not in t and "Não há série de forma." in t and len(t) <= lim.PROMPT_MAX_CARACTERES
    abertura = "Foram 2 treinos na semana, com 60 min e 10,00 km.\nA carga foi 40,0 pontos.\n"
    pacote = fatos_periodo.fatos_periodo(FP_ENTRADA(PERIODOS_R["R06"]))  # sem_serie, sem carga pela PSE, sem check-in
    for fim in ("Nenhum treino teve carga pela PSE.\nOs 2 treinos ficaram sem check-in.", "Nenhum treino teve carga pela PSE.\nNenhum treino teve check-in."):
        assert checagens_periodo.checar_texto(pacote, abertura + fim).aprovado, fim
    for fim in ("Não há carga pela PSE.\nNão há check-in.", "Não há série de forma."):
        assert "forma_sem_verbo" not in checagens_periodo.checar_texto(pacote, abertura + fim).motivos, fim  # #880: "há" passou a ser verbo


def test_o_pedido_e_so_o_prompt_e_o_pacote_e_a_nova_tentativa_so_os_codigos():
    p = {"versao": "fatos_periodo@1", "periodo": {"escopo": "semana"}}
    primeiro = feedback_ia_periodo.montar_pedido(p)
    assert primeiro.sistema == prompt_periodo.TEXTO and primeiro.usuario == {"fatos": p}
    segundo = feedback_ia_periodo.montar_pedido(p, ("elogio_sem_fato", "forma_linhas"))
    assert segundo.usuario == {"fatos": p, "reprovado_antes_por": ["elogio_sem_fato", "forma_linhas"]}


# ------------------------------------------------------------------ aprovado (oráculo)
@pytest.mark.parametrize("ident", IDS)
def test_texto_aprovado_do_oraculo_e_gravado_com_tudo(session, atleta, pacote_de, ident):
    pacote = pacote_de(ident)["p"]
    prov = Roteiro(CASOS[ident]["ia_boa"])
    r = pedir(session, atleta, prov, escopo=pacote["periodo"]["escopo"])
    assert (r.estado, r.texto, r.origem_texto, r.rodape_texto) == ("pronto", CASOS[ident]["ia_boa"], "ia", RODAPE_TESTE)  # provedor falso: frase de teste
    assert len(prov.pedidos) == 1
    fb = linha(session, atleta)
    assert (fb.estado, fb.motivo, fb.texto, fb.provedor, fb.modelo, fb.tentativas) == ("pronto", None, CASOS[ident]["ia_boa"], "falso", "falso-1", 1)
    assert (fb.versao_fatos, fb.versao_prompt, fb.versao_checagens) == ("fatos_periodo@2", "feedback_periodo_prompt@4", "checagens_periodo@5")
    assert fb.pacote_visto == feedback_ia.impressao_do_pacote(pacote) and len(fb.pacote_visto) == 64
    assert fb.exibido_em is not None and fb.tentado_em is not None and fb.exibido_em.replace(tzinfo=UTC) == AGORA
    assert (fb.escopo, fb.periodo_inicio) == (pacote["periodo"]["escopo"], INICIO)


@pytest.mark.parametrize("ident", ["TP02", "TP08"])
def test_texto_com_forma_ok_e_tsb_com_sinal_passa(session, atleta, pacote_de, ident):
    pacote_de(ident)
    r = pedir(session, atleta, Roteiro(CASOS[ident]["ia_boa_forma"]))
    assert r.estado == "pronto" and r.texto == CASOS[ident]["ia_boa_forma"]


def test_o_pedido_leva_o_prompt_de_periodo_e_o_pacote_e_nada_mais(session, atleta, pacote_de):
    pacote = pacote_de("TP02")["p"]
    prov = Roteiro(CASOS["TP02"]["ia_boa"])
    pedir(session, atleta, prov)
    sistema, usuario = prov.pedidos[0]
    assert sistema == prompt_periodo.TEXTO
    assert json.loads(usuario) == {"fatos": pacote}
    assert usuario == json.dumps({"fatos": pacote}, ensure_ascii=False, separators=(",", ":"))


def test_rodape_do_provedor_de_verdade_e_o_do_atleta(session, atleta, pacote_de):
    pacote_de("TP02")
    prov = Roteiro(CASOS["TP02"]["ia_boa"])
    r = feedback_ia_periodo.pedir(session, atleta.id, "semana", INICIO, Redator(prov, "groq", "modelo-x"), lambda: AGORA)
    assert (r.estado, r.rodape_texto) == ("pronto", RODAPE_ATLETA)
    assert (linha(session, atleta).provedor, linha(session, atleta).modelo) == ("groq", "modelo-x")


def test_o_texto_do_provedor_falso_passa_nas_checagens_de_periodo_sem_dor(session, atleta, pacote_de):
    """O guia sobe com `LLM_PROVIDER=falso`: o texto fixo de 3 linhas aprova com um pacote sem dor (TP03); com dor, reprova por `dor_regra`."""
    pacote_de("TP03")
    r = pedir(session, atleta, ProvedorFalso())  # sem Roteiro: usa o texto do provedor falso
    assert r.estado == "pronto" and r.texto == ProvedorFalso.TEXTO_BOM
    pacote_de("TP02")
    session.delete(linha(session, atleta))
    session.commit()
    assert pedir(session, atleta, ProvedorFalso()).estado == "indisponivel"


# ------------------------------------------------------------------ reprovado
def test_reprovou_uma_vez_nova_tentativa_so_com_os_codigos(session, atleta, pacote_de):
    pacote_de("TP03")
    ruim = ruim_de("TP03")
    prov = Roteiro(ruim["texto"], CASOS["TP03"]["ia_boa"])
    r = pedir(session, atleta, prov, escopo="semana")
    assert r.estado == "pronto" and r.texto == CASOS["TP03"]["ia_boa"]
    assert len(prov.pedidos) == 2
    primeiro, segundo = (json.loads(u) for _, u in prov.pedidos)
    assert "reprovado_antes_por" not in primeiro
    assert set(ruim["motivos"]) <= set(segundo["reprovado_antes_por"]) and segundo["fatos"] == primeiro["fatos"]
    assert ruim["texto"] not in prov.pedidos[1][1]  # o texto reprovado nunca volta ao provedor, só os códigos
    assert prov.pedidos[0][0] == prov.pedidos[1][0]
    assert linha(session, atleta).tentativas == 2


def test_reprovou_duas_vezes_nada_gravado_e_nada_devolvido(session, atleta, pacote_de):
    pacote_de("TP03")
    ruim = ruim_de("TP03")
    outro = ruim_de("TP03", 1)
    prov = Roteiro(ruim["texto"], outro["texto"], CASOS["TP03"]["ia_boa"])
    r = pedir(session, atleta, prov)
    assert (r.estado, r.motivo, r.texto, r.origem_texto, r.rodape_texto) == ("indisponivel", "texto_reprovado", None, None, None)
    assert r.mensagem == "Ainda não foi possível gerar o feedback deste período. Tente de novo mais tarde."
    assert len(prov.pedidos) == 2  # uma nova tentativa, não duas
    assert len(prov.respostas) == 1
    fb = linha(session, atleta)
    assert (fb.estado, fb.motivo, fb.texto, fb.exibido_em, fb.tentativas) == ("sem_feedback", "texto_reprovado", None, None, 2)
    for texto in (ruim["texto"], outro["texto"]):
        assert texto not in colunas(fb) and texto not in repr(r)
    # o GET seguinte não mostra nada e não oferece texto
    assert feedback_ia_periodo.do_atleta_periodo(session, atleta.id, "semana", INICIO, pacote_de("TP03")["p"]).estado == "nao_pedido"


def test_texto_acima_de_900_caracteres_nunca_passa(session, atleta, pacote_de):
    pacote_de("TP03")
    linha_boa = "Foi 1 treino na semana, com 40 min."
    grande = linha_boa + "\n" + "\n" * 1000 + linha_boa + "\n" + linha_boa  # linhas em branco no meio: a camada só apara as pontas
    assert len(grande) > 900
    r = pedir(session, atleta, Roteiro(grande, grande))
    assert (r.estado, r.motivo) == ("indisponivel", "texto_reprovado")
    assert linha(session, atleta).texto is None


# ------------------------------------------------------------------ falha do provedor
@pytest.mark.parametrize("excecao,motivo", [(ErroProvedor(), "provedor_erro"), (TempoLimite(), "provedor_tempo_limite")])
def test_erro_do_provedor_nao_repete_e_vira_sem_feedback(session, atleta, pacote_de, excecao, motivo):
    pacote_de("TP02")
    prov = Roteiro(excecao)
    r = pedir(session, atleta, prov)
    assert (r.estado, r.motivo, r.texto) == ("indisponivel", motivo, None)
    assert len(prov.pedidos) == 1
    fb = linha(session, atleta)
    assert (fb.estado, fb.motivo, fb.texto, fb.tentativas, fb.exibido_em) == ("sem_feedback", motivo, None, 1, None)


def test_resposta_vazia_e_erro_do_provedor(session, atleta, pacote_de):
    pacote_de("TP02")
    r = pedir(session, atleta, Roteiro("   "))
    assert (r.estado, r.motivo) == ("indisponivel", "provedor_erro")


def test_sem_provedor_nao_chama_nada_e_diz_que_nao_esta_ligado(session, atleta, pacote_de):
    pacote_de("TP02")
    chamou = []
    r = feedback_ia_periodo.pedir(session, atleta.id, "semana", INICIO, Redator(None, None, None), lambda: AGORA, lambda: chamou.append(1))
    assert (r.estado, r.motivo, r.mensagem) == ("indisponivel", "provedor_nao_configurado", "O feedback da IA não está ligado neste app.")
    assert chamou == []  # sem provedor, o limite por hora não é reservado
    fb = linha(session, atleta)
    assert (fb.estado, fb.motivo, fb.tentativas, fb.provedor) == ("sem_feedback", "provedor_nao_configurado", 0, None)


# ------------------------------------------------------------------ pacote grande demais
def test_pacote_acima_de_3500_nao_chama_o_provedor(session, atleta, pacote_de):
    vivo = pacote_de("TP02")
    vivo["p"]["enchimento"] = "x" * 3600
    assert not fatos_periodo.cabe(vivo["p"])
    prov, chamou = Roteiro(CASOS["TP02"]["ia_boa"]), []
    r = pedir(session, atleta, prov, ao_chamar=lambda: chamou.append(1))
    assert (r.estado, r.motivo, r.texto) == ("indisponivel", "pedido_grande_demais", None)
    assert prov.pedidos == [] and chamou == []
    fb = linha(session, atleta)
    assert (fb.estado, fb.motivo, fb.tentativas, fb.texto) == ("sem_feedback", "pedido_grande_demais", 0, None)


def test_pacote_no_teto_exato_ainda_vai(session, atleta, pacote_de):
    vivo = pacote_de("TP03")
    falta = lim.PACOTE_MAX_CARACTERES - fatos_periodo.tamanho(vivo["p"])
    vivo["p"]["enchimento"] = ""
    vivo["p"]["enchimento"] = "x" * (falta - len(',"enchimento":""'))
    assert fatos_periodo.tamanho(vivo["p"]) == lim.PACOTE_MAX_CARACTERES
    prov = Roteiro(CASOS["TP03"]["ia_boa"])
    assert pedir(session, atleta, prov).estado == "pronto" and len(prov.pedidos) == 1


# ------------------------------------------------------------------ guardado, desatualizado, "só no toque"
def test_guardado_em_dia_volta_sem_chamar_e_sem_contar_no_limite(session, atleta, pacote_de):
    pacote_de("TP02")
    pedir(session, atleta, Roteiro(CASOS["TP02"]["ia_boa"]))
    prov, chamou = Roteiro(), []
    r = pedir(session, atleta, prov, ao_chamar=lambda: chamou.append(1), agora=AGORA + timedelta(hours=1))
    assert (r.estado, r.texto) == ("pronto", CASOS["TP02"]["ia_boa"])
    assert prov.pedidos == [] and chamou == []
    assert linha(session, atleta).exibido_em.replace(tzinfo=UTC) == AGORA  # não se move


def test_guardado_sem_exibido_em_ganha_o_instante_ao_ser_mostrado_sem_chamar(session, atleta, pacote_de):
    pacote = pacote_de("TP02")["p"]
    versoes = ("fatos_periodo@2", "feedback_periodo_prompt@1", "checagens_periodo@1")
    session.add(FeedbackIaPeriodo(atleta_id=atleta.id, escopo="semana", periodo_inicio=INICIO, estado="pronto", texto="Foi 1 treino.",
                                  versao_fatos=versoes[0], versao_prompt=versoes[1], versao_checagens=versoes[2], provedor="falso", modelo="m",
                                  tentativas=1, pacote_visto=feedback_ia.impressao_do_pacote(pacote), tentado_em=AGORA))
    session.commit()
    # antes do toque o GET não mostra o texto
    assert feedback_ia_periodo.do_atleta_periodo(session, atleta.id, "semana", INICIO, pacote).estado == "nao_pedido"
    prov = Roteiro()
    r = pedir(session, atleta, prov)
    assert (r.estado, r.texto) == ("pronto", "Foi 1 treino.") and prov.pedidos == []
    assert linha(session, atleta).exibido_em is not None


def test_pacote_que_muda_deixa_desatualizado_sem_o_texto_e_o_toque_gera_de_novo(session, atleta, pacote_de):
    vivo = pacote_de("TP02")
    pedir(session, atleta, Roteiro(CASOS["TP02"]["ia_boa"]))
    p0 = copy.deepcopy(vivo["p"])
    assert feedback_ia_periodo.do_atleta_periodo(session, atleta.id, "semana", INICIO, p0).estado == "pronto"
    vivo["p"]["carga"]["carga_texto"] = "131,0 pontos"  # um treino ganhou carga: o pacote mudou
    lido = feedback_ia_periodo.do_atleta_periodo(session, atleta.id, "semana", INICIO, vivo["p"])
    assert (lido.estado, lido.texto, lido.origem_texto, lido.rodape_texto) == ("desatualizado", None, None, None)
    novo = "Foram 3 treinos de corrida na semana, com 155 min e 26,00 km.\nA carga foi 131,0 pontos.\nVocê registrou dor em 2 treinos."
    prov, chamou = Roteiro(novo), []
    r = pedir(session, atleta, prov, ao_chamar=lambda: chamou.append(1), agora=AGORA + timedelta(days=1))
    assert (r.estado, r.texto) == ("pronto", novo) and len(prov.pedidos) == 1 and chamou == [1]
    assert len(todas(session, atleta)) == 1 and linha(session, atleta).pacote_visto == feedback_ia.impressao_do_pacote(vivo["p"])


def test_versao_dos_fatos_diferente_tambem_desatualiza(session, atleta, pacote_de):
    pacote = pacote_de("TP02")["p"]
    pedir(session, atleta, Roteiro(CASOS["TP02"]["ia_boa"]))
    linha(session, atleta).versao_fatos = "fatos_periodo@0"
    session.commit()
    assert feedback_ia_periodo.do_atleta_periodo(session, atleta.id, "semana", INICIO, pacote).estado == "desatualizado"


def test_a_impressao_e_a_mesma_que_o_professor_usa(session, atleta, pacote_de):
    """O que o atleta gravou aparece para o professor (`do_professor_periodo`) e some quando o pacote muda."""
    vivo = pacote_de("TP02")
    pedir(session, atleta, Roteiro(CASOS["TP02"]["ia_boa"]))
    ver = lambda: feedback_ia.do_professor_periodo(session, atleta.id, "semana", INICIO, vivo["p"])  # noqa: E731
    assert ver().texto == CASOS["TP02"]["ia_boa"]
    vivo["p"]["checkins"]["com"] = 3
    assert ver() is None


def test_periodo_sem_treino_nao_tem_resumo(session, atleta, monkeypatch):
    monkeypatch.setattr(feedback_ia_periodo, "_fatos_do_periodo", lambda *a, **k: None)
    prov = Roteiro()
    assert pedir(session, atleta, prov) is None and prov.pedidos == [] and linha(session, atleta) is None
    assert feedback_ia_periodo.do_atleta_periodo(session, atleta.id, "semana", INICIO, None) is None


def test_semana_e_quinzena_do_mesmo_inicio_sao_linhas_diferentes(session, atleta, pacote_de):
    pacote_de("TP02")
    pedir(session, atleta, Roteiro(CASOS["TP02"]["ia_boa"]), escopo="semana")
    pacote_de("TP04")
    pedir(session, atleta, Roteiro(CASOS["TP04"]["ia_boa"]), escopo="quinzena")
    assert sorted(f.escopo for f in todas(session, atleta)) == ["quinzena", "semana"]


# ------------------------------------------------------------------ falha com texto já guardado
def test_falha_nao_apaga_o_pronto_guardado_mesmo_desatualizado(session, atleta, pacote_de):
    vivo = pacote_de("TP02")
    pedir(session, atleta, Roteiro(CASOS["TP02"]["ia_boa"]))
    vivo["p"]["carga"]["carga_texto"] = "131,0 pontos"
    for resposta, motivo in ((ErroProvedor(), "provedor_erro"), ("Ótimo treino! Descanse amanhã.", "texto_reprovado")):
        r = pedir(session, atleta, Roteiro(resposta, resposta), agora=AGORA + timedelta(days=1))
        assert (r.estado, r.motivo, r.texto) == ("indisponivel", motivo, None)
        fb = linha(session, atleta)
        assert (fb.estado, fb.texto, fb.motivo) == ("pronto", CASOS["TP02"]["ia_boa"], None)
        assert fb.pacote_visto != feedback_ia.impressao_do_pacote(vivo["p"])  # segue desatualizado
        assert feedback_ia_periodo.do_atleta_periodo(session, atleta.id, "semana", INICIO, vivo["p"]).estado == "desatualizado"


def test_sem_feedback_antigo_e_trocado_pelo_pronto(session, atleta, pacote_de):
    pacote_de("TP02")
    pedir(session, atleta, Roteiro(ErroProvedor()))
    assert linha(session, atleta).estado == "sem_feedback"
    assert pedir(session, atleta, Roteiro(CASOS["TP02"]["ia_boa"])).estado == "pronto"
    fb = linha(session, atleta)
    assert (fb.estado, fb.motivo, fb.tentativas) == ("pronto", None, 1) and len(todas(session, atleta)) == 1


def test_gravar_sem_feedback_do_429_tem_tentativas_zero_e_nao_apaga_pronto(session, atleta, pacote_de):
    pacote = pacote_de("TP02")["p"]
    assert feedback_ia_periodo.gravar_sem_feedback(session, atleta.id, "semana", INICIO, pacote, "limite_de_chamadas", AGORA) is True
    fb = linha(session, atleta)
    assert (fb.estado, fb.motivo, fb.tentativas, fb.texto) == ("sem_feedback", "limite_de_chamadas", 0, None)
    pedir(session, atleta, Roteiro(CASOS["TP02"]["ia_boa"]))
    assert feedback_ia_periodo.gravar_sem_feedback(session, atleta.id, "semana", INICIO, pacote, "limite_de_chamadas", AGORA) is False
    assert linha(session, atleta).estado == "pronto"


def test_gravar_sem_feedback_nao_mexe_em_sem_feedback_existente(session, atleta, pacote_de):
    pacote = pacote_de("TP03")["p"]
    pedir(session, atleta, Roteiro(ruim_de("TP03")["texto"], ruim_de("TP03", 1)["texto"]))
    antes = colunas(linha(session, atleta))
    assert "texto_reprovado" in antes and linha(session, atleta).tentativas == 2
    assert feedback_ia_periodo.gravar_sem_feedback(session, atleta.id, "semana", INICIO, pacote, "limite_de_chamadas", AGORA + timedelta(hours=1)) is False
    assert colunas(linha(session, atleta)) == antes


def test_duplo_toque_o_texto_que_chegou_primeiro_fica(session, atleta, pacote_de):
    pacote = pacote_de("TP02")["p"]
    primeiro = "Foram 3 treinos de corrida na semana, com 155 min e 26,00 km.\nA carga foi 130,0 pontos.\nVocê registrou dor em 2 treinos."
    prov = Roteiro(CASOS["TP02"]["ia_boa"])

    def outro_toque():
        session.add(FeedbackIaPeriodo(
            atleta_id=atleta.id, escopo="semana", periodo_inicio=INICIO, estado="pronto", texto=primeiro, versao_fatos="fatos_periodo@2",
            versao_prompt="feedback_periodo_prompt@1", versao_checagens="checagens_periodo@1", provedor="falso", modelo="m", tentativas=1,
            pacote_visto=feedback_ia.impressao_do_pacote(pacote), exibido_em=AGORA, tentado_em=AGORA))
        session.commit()

    prov.antes = outro_toque
    r = pedir(session, atleta, prov)
    assert (r.estado, r.texto) == ("pronto", primeiro)
    assert linha(session, atleta).texto == primeiro and len(todas(session, atleta)) == 1


# ------------------------------------------------------------------ o limite por hora (`ao_chamar`)
def test_ao_chamar_roda_uma_vez_antes_da_primeira_chamada_e_nao_na_nova_tentativa(session, atleta, pacote_de):
    pacote_de("TP03")
    ordem = []
    prov = Roteiro(ruim_de("TP03")["texto"], CASOS["TP03"]["ia_boa"])
    prov.antes = lambda: ordem.append("chamada")
    pedir(session, atleta, prov, ao_chamar=lambda: ordem.append("reserva"))
    assert ordem == ["reserva", "chamada", "chamada"]


def test_se_a_reserva_levanta_nada_e_chamado_nem_gravado(session, atleta, pacote_de):
    pacote_de("TP02")

    class Limite(Exception):
        pass

    def reserva():
        raise Limite

    prov = Roteiro(CASOS["TP02"]["ia_boa"])
    with pytest.raises(Limite):
        pedir(session, atleta, prov, ao_chamar=reserva)
    assert prov.pedidos == [] and linha(session, atleta) is None


# ------------------------------------------------------------------ durante a chamada
def test_atleta_excluido_durante_a_chamada_nada_e_gravado_nem_devolvido(session, atleta, pacote_de):
    pacote_de("TP02")
    prov = Roteiro(CASOS["TP02"]["ia_boa"])
    atleta_id = atleta.id

    def exclui():
        session.delete(session.get(Atleta, atleta_id))
        session.commit()

    prov.antes = exclui
    r = feedback_ia_periodo.pedir(session, atleta_id, "semana", INICIO, redator(prov), lambda: AGORA)
    assert r is None
    assert session.scalars(select(FeedbackIaPeriodo)).all() == []


def test_pacote_que_mudou_durante_a_chamada_nasce_desatualizado_e_o_texto_nao_sai(session, atleta, pacote_de):
    vivo = pacote_de("TP02")
    prov = Roteiro(CASOS["TP02"]["ia_boa"])

    def muda():
        vivo["p"]["carga"]["carga_texto"] = "131,0 pontos"

    prov.antes = muda
    r = pedir(session, atleta, prov)
    assert (r.estado, r.texto) == ("desatualizado", None)
    assert linha(session, atleta).estado == "pronto"


# ------------------------------------------------------------------ o que nunca vai ao provedor (pacote do BANCO)
def _semear(session, dentro_do_periodo=True):
    """Um atleta com treinos na semana de `INICIO`, check-ins com a observação marcada, noites de recuperação, texto de professor e arquivo."""
    ass = Assessoria(nome="Assessoria Ficticia")
    session.add(ass)
    session.flush()
    atleta = Atleta(nome=M_NOME, assessoria_id=ass.id)
    outro = Atleta(nome="Outro Ficticio", assessoria_id=ass.id)
    prof = Professor(nome="Professor Ficticio", assessoria_id=ass.id)
    session.add_all([atleta, outro, prof])
    session.flush()
    for n, dia in enumerate((date(2030, 3, 5), date(2030, 3, 7))):
        a = Atividade(atleta_id=atleta.id, fonte="t", fonte_id=f"{M_ARQUIVO}-{n}", modalidade="corrida", tipo_treino="leve",
                      inicio=datetime.combine(dia, datetime.min.time(), tzinfo=UTC) + timedelta(hours=12), fuso_min=-180, duracao_s=47 * 60.0,
                      distancia_m=8200.0, arquivo_bruto=f"/dados/{M_ARQUIVO}/{n}.fit")
        session.add(a)
        session.flush()
        session.add(CheckinTreino(atividade_id=a.id, pse=5, sensacao=3, nada_a_relatar=False, texto=M_OBS, versao="checkin@1", registrado_em=AGORA,
                                  atualizado_em=AGORA, dor=False, cansaco=False, sono_ruim=False, calor=False, trabalho_estresse=False))
    for k in range(60):
        session.add(RecuperacaoDia(atleta_id=atleta.id, origem="garmin_connect", noite=date(2030, 1, 15) + timedelta(days=k), sono_s=23456, vfc_ms=73.7,
                                   fc_repouso_bpm=41, versao_leitura="recuperacao_leitura@1", importado_em=AGORA))
    for i, texto in enumerate((M_PROF, f"{M_PROF}-EXEMPLO")):
        session.add(FeedbackProfessor(professor_id=prof.id, atleta_id=atleta.id, escopo="semana", periodo_inicio=INICIO - timedelta(weeks=1 + i),
                                      texto=texto, enviado_em=AGORA - timedelta(days=3 + i), atualizado_em=AGORA))
    session.commit()
    return atleta


BOM_DO_BANCO = ("Foram 2 treinos de corrida na semana, com 94 min e 16,40 km.\n"
                "Você fez 2 treinos com check-in na semana.\n"
                "Nenhum treino ficou sem check-in.")


def test_nada_sensivel_vai_ao_provedor_e_o_texto_bom_passa(session):
    atleta = _semear(session)
    prov = Roteiro(BOM_DO_BANCO)
    r = feedback_ia_periodo.pedir(session, atleta.id, "semana", INICIO, redator(prov), lambda: AGORA)
    assert r.estado == "pronto", r
    tudo = prov.tudo
    usuarios = "\n".join(u for _, u in prov.pedidos)  # o prompt fixo cita sono, VFC, mediana e noites (#897); o corpo do usuário (o pacote) não
    for marcador in (M_OBS, M_NOME, M_PROF, M_ARQUIVO, "23456", "73,7", "73.7", ".fit", "Professor Ficticio", "Outro Ficticio"):
        assert marcador not in tudo
    for marcador in ("fc_repouso_bpm", "vfc_ms", "sono_s", "mediana", "desvio", "noite"):  # a recuperacao vai (#895), so como estado, n, total e texto pronto
        assert marcador not in usuarios
    assert not re.search(r"\d{4}-\d{2}-\d{2}", tudo) and not re.search(r"(?<![\d,.])\d{1,2}/\d{1,2}(?![\d])", tudo)  # nenhuma data
    baixo = tudo.casefold()
    for palavra in ("observação", "exemplos"):
        assert palavra not in baixo
    assert "observação" not in usuarios.casefold()
    usuario = json.loads(prov.pedidos[0][1])
    assert set(usuario) == {"fatos"}  # sem exemplos, sem texto de professor
    chaves = set()

    def coletar(x):
        if isinstance(x, dict):
            chaves.update(x)
            for v in x.values():
                coletar(v)
        elif isinstance(x, list):
            for v in x:
                coletar(v)

    coletar(usuario)
    assert not (chaves & {"id", "atleta_id", "atividade_id", "nome", "email", "conta_id", "texto", "observacao", "posicao", "arquivo", "inicio", "data"})
    assert usuario["fatos"]["versao"] == "fatos_periodo@2" and usuario["fatos"]["periodo"]["treinos"] == 2
    # as 60 noites iguais (23456 s, 73,7 ms, 41 bpm) viram so o texto pronto; o normal e o periodo sao iguais: tudo `dentro`
    assert usuario["fatos"]["recuperacao"] == {"estado": "ok", "medidas": [
        {"medida": "sono", "estado": "dentro", "n": 7, "total": 7, "valor_texto": "6 h 31 min", "normal_texto": "6 h 31 min"},
        {"medida": "vfc", "estado": "dentro", "n": 7, "total": 7, "valor_texto": "74 ms", "normal_texto": "74 ms"},
        {"medida": "fc_repouso", "estado": "dentro", "n": 7, "total": 7, "valor_texto": "41 bpm", "normal_texto": "41 bpm"}]}


def test_a_nova_tentativa_tambem_nao_leva_nada_sensivel(session):
    atleta = _semear(session)
    prov = Roteiro(f"{M_TEXTO}: descanse amanhã, foram 99 km.", BOM_DO_BANCO)
    r = feedback_ia_periodo.pedir(session, atleta.id, "semana", INICIO, redator(prov), lambda: AGORA)
    assert r.estado == "pronto" and len(prov.pedidos) == 2
    for marcador in (M_OBS, M_NOME, M_PROF, M_ARQUIVO, M_TEXTO, "23456", "73,7"):
        assert marcador not in prov.tudo
    assert json.loads(prov.pedidos[1][1])["reprovado_antes_por"]


def test_o_pacote_do_banco_muda_e_o_texto_fica_desatualizado(session):
    atleta = _semear(session)
    pedir_banco = lambda prov: feedback_ia_periodo.pedir(session, atleta.id, "semana", INICIO, redator(prov), lambda: AGORA)  # noqa: E731
    assert pedir_banco(Roteiro(BOM_DO_BANCO)).estado == "pronto"
    from app.servicos.fatos_periodo_banco import fatos_do_periodo

    ler = lambda: feedback_ia_periodo.do_atleta_periodo(session, atleta.id, "semana", INICIO, fatos_do_periodo(session, atleta.id, "semana", INICIO))  # noqa: E731
    assert ler().estado == "pronto"
    a = session.scalars(select(Atividade).where(Atividade.atleta_id == atleta.id)).first()
    session.add(Atividade(atleta_id=atleta.id, fonte="t", fonte_id="novo", modalidade="corrida", tipo_treino="leve", inicio=a.inicio + timedelta(days=2),
                          fuso_min=-180, duracao_s=1800.0))
    session.commit()
    assert ler().estado == "desatualizado"
    # recuperação mudar NÃO muda o pacote: não desatualiza
    assert pedir_banco(Roteiro("Foram 3 treinos de corrida na semana, com 124 min e 16,40 km.\nVocê fez 2 treinos com check-in.\nUm treino ficou sem check-in.")).estado == "pronto"
    session.add(RecuperacaoDia(atleta_id=atleta.id, origem="garmin_connect", noite=date(2030, 4, 1), sono_s=20000, vfc_ms=50.0, fc_repouso_bpm=50,
                               versao_leitura="recuperacao_leitura@1", importado_em=AGORA))
    session.commit()
    assert ler().estado == "pronto"


# ------------------------------------------------------------------ nada em log
@pytest.mark.parametrize("cenario", ["aprovado", "reprovado_duas_vezes", "erro_do_provedor", "tempo", "pacote_grande", "sem_provedor", "desatualizado"])
def test_nada_do_texto_do_pacote_nem_da_excecao_em_log_saida_ou_mensagem(session, atleta, pacote_de, caplog, capsys, cenario):
    caplog.set_level(logging.DEBUG)
    vivo = pacote_de("TP02")
    vivo["p"]["marcador"] = M_OBS  # o pacote de teste carrega um marcador: qualquer vazamento dele aparece
    bom = CASOS["TP02"]["ia_boa"] + ""
    if cenario == "pacote_grande":
        vivo["p"]["enchimento"] = M_OBS * 400
    respostas = {"aprovado": [bom], "reprovado_duas_vezes": [f"{M_TEXTO} descanse amanhã.", f"{M_TEXTO} foram 99 km."],
                 "erro_do_provedor": [ErroProvedor(M_ERRO)], "tempo": [TempoLimite(M_ERRO)], "pacote_grande": [], "sem_provedor": [],
                 "desatualizado": [bom, bom]}[cenario]
    prov = Roteiro(*respostas)
    saidas = []
    try:
        if cenario == "sem_provedor":
            saidas.append(feedback_ia_periodo.pedir(session, atleta.id, "semana", INICIO, Redator(None, None, None), lambda: AGORA))
        else:
            saidas.append(pedir(session, atleta, prov))
            if cenario == "desatualizado":
                vivo["p"]["carga"]["carga_texto"] = "131,0 pontos"
                saidas.append(feedback_ia_periodo.do_atleta_periodo(session, atleta.id, "semana", INICIO, vivo["p"]))
                saidas.append(pedir(session, atleta, prov))
    except Exception as e:  # noqa: BLE001
        pytest.fail(f"não devia levantar: {type(e).__name__}")
    fora = capsys.readouterr()
    tudo = caplog.text + fora.out + fora.err + " ".join(x.getMessage() for x in caplog.records) + repr(saidas)
    for marcador in (M_TEXTO, M_ERRO, M_OBS):
        if cenario == "desatualizado" and marcador == M_OBS:
            continue  # o texto aprovado é entregue por desenho; o marcador do pacote não está nele
        assert marcador not in tudo, (cenario, marcador)
    assert not [x for x in caplog.records if x.name.startswith("app")], cenario  # nenhum registro do app
    for fb in todas(session, atleta):
        assert M_TEXTO not in colunas(fb) and M_ERRO not in colunas(fb) and M_OBS not in colunas(fb)


def test_o_modulo_nao_importa_logging():
    fonte = (Path(feedback_ia_periodo.__file__)).read_text(encoding="utf-8")
    assert "logging" not in fonte and "print(" not in fonte and "logger" not in fonte
