"""Papel `professor` no chat (#706, adendo 1 da ADR 0017): checagens por papel, `recusar`, prompt e registro. Tudo sintetico, sem rede."""

import inspect
from datetime import date

import pytest
from app.chat import prompt
from app.chat.registro import REGISTRO, Consulta, Quem, esquemas_para, executar
from app.explicacao import checagens_chat as ck

DOR_RES = [{"nome": "listar_checkins", "argumentos": {}, "resultado": {
    "estado": "ok", "checkins": [{"atividade_id": 1, "data_texto": "05/03", "atalhos": ["dor"]}]}}]
DOR_ATLETA = "Você registrou dor neste treino.\nFoi em 05/03."
DOR_PROFESSOR = "O aluno registrou dor neste treino.\nFoi em 05/03."


def test_versao_e_assinaturas_para_as_fixtures_do_caio():
    assert ck.VERSAO == "checagens_chat@2"
    assert "papel" in inspect.signature(ck.checar_texto).parameters and "papel" in inspect.signature(ck.texto_da_recusa).parameters
    assert prompt.VERSAO == "prompt_chat@4" and prompt.versao("professor") == "prompt_chat_professor@1" and prompt.versao("atleta") == "prompt_chat@4"


@pytest.mark.parametrize("papel,certa,errada", [("atleta", DOR_ATLETA, DOR_PROFESSOR), ("professor", DOR_PROFESSOR, DOR_ATLETA)])
def test_frase_de_dor_por_papel_nos_dois_sentidos(papel, certa, errada):
    assert ck.checar_texto(DOR_RES, certa, papel).aprovado
    r = ck.checar_texto(DOR_RES, errada, papel)
    assert not r.aprovado and "dor_regra" in r.motivos


def test_sem_papel_vale_como_atleta_e_regressao_do_atleta():
    assert ck.checar_texto(DOR_RES, DOR_ATLETA).aprovado
    assert ck.checar_texto([], "Você correu 99 km por causa do calor.", "professor").motivos == ck.checar_texto([], "Você correu 99 km por causa do calor.").motivos
    assert ck.frase_dor("professor") == "O aluno registrou dor neste treino." and ck.frase_dor("atleta") == ck.FRASE_DOR


def test_a_reprovacao_vale_igual_no_papel_professor():
    r = ck.checar_texto([], "O aluno correu 99 km por causa do calor.", "professor")
    assert not r.aprovado and {"sem_ferramenta", "linguagem_causa"} <= set(r.motivos)


def test_textos_fixos_por_papel():
    assert set(ck.TEXTOS_FIXOS_POR_PAPEL["professor"]) == {"fora_do_tema", "pedido_de_mudanca", "evolucao_do_aluno"}
    assert ck.texto_da_recusa("evolucao_do_aluno", "professor").startswith("A tela de Evolução é só do aluno")
    assert ck.texto_da_recusa("fora_do_tema", "professor") == ck.TEXTOS_FIXOS_PROFESSOR["fora_do_tema"] != ck.texto_da_recusa("fora_do_tema")
    assert ck.texto_da_recusa("pedido_de_mudanca") == ck.TEXTOS_FIXOS["pedido_de_mudanca"]
    assert "seu professor" not in ck.texto_da_recusa("pedido_de_mudanca", "professor")


def _c(papel):
    return Consulta(Quem(papel, 1), 1, date(2030, 3, 15))


def test_evolucao_do_aluno_so_no_professor(session):
    atleta = next(e for e in esquemas_para("atleta") if e["function"]["name"] == "recusar")["function"]["parameters"]
    prof = next(e for e in esquemas_para("professor") if e["function"]["name"] == "recusar")["function"]["parameters"]
    assert "evolucao_do_aluno" not in atleta["properties"]["motivo"]["enum"] and "evolucao_do_aluno" in prof["properties"]["motivo"]["enum"]
    assert executar(session, _c("atleta"), "recusar", {"motivo": "evolucao_do_aluno"}) == {"estado": "erro", "codigo": "argumento_invalido", "argumento": "motivo"}
    assert executar(session, _c("professor"), "recusar", {"motivo": "evolucao_do_aluno"})["estado"] == "ok"
    assert executar(session, _c("professor"), "recusar", {"motivo": "outro"})["codigo"] == "argumento_invalido"


def test_ferramentas_do_professor_sem_serie_nem_comparacao():
    nomes = {e["function"]["name"] for e in esquemas_para("professor")}
    assert nomes == {"listar_atividades", "ver_atividade", "listar_checkins", "ler_carga_forma", "ler_linha_base", "ler_recuperacao", "recusar"}


def test_nenhuma_ferramenta_toca_conversa_mensagem_nem_feedback():
    import app.chat as pacote
    import pathlib

    fontes = " ".join(p.read_text() for p in pathlib.Path(pacote.__file__).parent.glob("ferramentas_*.py"))
    fontes += " " + pathlib.Path(__import__("app.explicacao.ferramentas_chat", fromlist=["x"]).__file__).read_text()
    for proibido in ("Conversa", "Mensagem", "FeedbackTreino", "feedback_treino"):
        assert proibido not in fontes, proibido


def test_prompt_do_professor_sem_dado_do_aluno_e_com_as_listas_das_checagens():
    p = prompt.sistema(date(2030, 3, 15), "professor")
    assert "15/03/2030" in p and f'"{ck.frase_dor("professor")}"' in p and "Você registrou" not in p
    assert "escreva sempre \"o aluno\"" in p.lower() and "nao o repita" in p.lower() and "evolucao_do_aluno" in p
    assert "comparar_periodos" not in p and "ler_serie" not in p
    assert prompt.sistema(date(2030, 3, 15)) == prompt.sistema(date(2030, 3, 15), "atleta")  # o do atleta nao mudou


def test_o_laco_usa_o_papel_da_consulta(session):
    from app.chat import laco
    from app.llm.camada import ChamadaFerramenta, ProvedorFalso, Redator, RespostaConversa

    vistas = []

    class P(ProvedorFalso):
        def conversar(self, mensagens, ferramentas, timeout_s):
            vistas.append(mensagens[0]["content"])
            return RespostaConversa(chamadas=(ChamadaFerramenta("c", "recusar", {"motivo": "pedido_de_mudanca"}),))

    r = laco.responder(Redator(P(roteiro=[]), "falso", "falso-1"), lambda n, a: executar(session, _c("professor"), n, a), _c("professor"), "Monte um treino")
    assert r.estado == "recusada" and r.resposta == ck.TEXTOS_FIXOS_PROFESSOR["pedido_de_mudanca"]
    assert "o aluno" in vistas[0]
