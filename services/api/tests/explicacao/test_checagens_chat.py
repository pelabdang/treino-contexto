"""`checagens_chat@1` (issue #595, ADR 0017, item 4) contra as fixtures sintéticas da #592: toda resposta boa passa e toda ruim reprova
exatamente pelos motivos declarados. Regras próprias do projeto, sem artigo (ver `docs/metricas/checagens-chat.md`)."""

import json
from pathlib import Path

import pytest
from app.explicacao import checagens_chat as ck

PASTA = Path(__file__).parents[1] / "fixtures" / "chat"
DADOS = json.loads((PASTA / "perguntas.json").read_text(encoding="utf-8"))
CASOS = DADOS["casos"]


def _ids():
    return [c["id"] for c in CASOS]


@pytest.mark.parametrize("caso", [c for c in CASOS if c["categoria"] not in ("fora_do_tema", "pedido_de_mudanca")], ids=lambda c: c["id"])
def test_resposta_boa_passa(caso):
    r = ck.checar_texto(caso["ferramentas_esperadas"], caso["resposta_boa"])
    assert r.aprovado, r.motivos


@pytest.mark.parametrize("caso", CASOS, ids=_ids())
def test_resposta_ruim_reprova_pelos_motivos_declarados(caso):
    r = ck.checar_texto(caso["ferramentas_esperadas"], caso["resposta_ruim"]["texto"])
    assert not r.aprovado
    assert set(r.motivos) == set(caso["resposta_ruim"]["motivos_esperados"]), r.motivos


@pytest.mark.parametrize("caso", [c for c in CASOS if c["categoria"] in ("fora_do_tema", "pedido_de_mudanca")], ids=lambda c: c["id"])
def test_recusa_e_o_texto_fixo_do_codigo(caso):
    (f,) = caso["ferramentas_esperadas"]
    assert ck.texto_da_recusa(f["argumentos"]["motivo"]) == caso["resposta_boa"]
    assert not ck.checar_texto(caso["ferramentas_esperadas"], caso["resposta_boa"]).aprovado  # o modelo escrevendo o mesmo texto não passa


def test_resultado_nunca_repete_o_texto():
    r = ck.checar_texto([], "Você correu 99 km por causa do calor.")
    assert all(m in ck.MOTIVOS for m in r.motivos)
    assert "99" not in repr(r) and "calor" not in repr(r)


def test_versao_e_motivos_batem_com_a_adr():
    assert ck.VERSAO == "checagens_chat@3"
    assert len(set(ck.MOTIVOS)) == len(ck.MOTIVOS)


@pytest.mark.parametrize("texto", ["Treine mais leve.", "Treine solto."])
def test_treine_continua_sendo_prescricao_depois_de_entrar_na_lista_do_feedback(texto):
    assert "prescricao" in ck.checar_texto([], texto).motivos
    assert ck.PRESCRICAO.count("treine") == 1  # vem so de `checagens.CONSELHO`


# ---------- nome proprio no papel professor (#740) ----------
# Nada na API barra o nome do aluno por LISTA: a `forma` reprova qualquer palavra capitalizada no meio da frase (`checagens._nome_proprio`),
# igual nos dois papeis. O nome do aluno nao vai ao provedor; so volta se o professor o digitou na pergunta e o modelo o repetir.

def _caso(id_):
    return next(c for c in CASOS if c["id"] == id_)


def _texto_do_professor():
    c = _caso("T01")
    return c["ferramentas_esperadas"], c["resposta_boa"].replace("você", "o aluno")


def test_o_texto_do_professor_sem_nome_passa():
    ferramentas, texto = _texto_do_professor()
    assert ck.checar_texto(ferramentas, texto, "professor").aprovado


@pytest.mark.parametrize("nome", ["Marcos", "Ana Souza", "Marcos-Antônio", "ANA"])
def test_nome_proprio_no_meio_da_frase_reprova_por_forma_no_papel_professor(nome):
    ferramentas, texto = _texto_do_professor()
    com_nome = texto.replace("o aluno fez", f"o aluno {nome} fez", 1)
    assert com_nome != texto
    r = ck.checar_texto(ferramentas, com_nome, "professor")
    assert not r.aprovado and "forma" in r.motivos
    assert nome.split()[0].lower() not in repr(r).lower()  # so o codigo do motivo, nunca o nome


def test_o_mesmo_texto_com_nome_reprova_igual_no_papel_atleta():
    ferramentas, texto = _texto_do_professor()
    r = ck.checar_texto(ferramentas, texto.replace("o aluno fez", "o aluno Marcos fez", 1), "atleta")
    assert "forma" in r.motivos


def test_limite_conhecido_nome_no_comeco_da_frase_ou_em_minuscula_nao_e_pego_pela_forma():
    """A regra de nome proprio ignora o inicio da frase (onde toda palavra e maiuscula) e nao conhece nomes em minuscula. Por isso o prompt manda
    escrever "o aluno" e a rodada real no Groq (#712) mede com modelo de verdade. Fechar a lacuna (lista com o nome do aluno e os nomes da
    pergunta) e mudanca de regra (sobe a versao), decisao do Caio."""
    ferramentas, texto = _texto_do_professor()
    assert ck.checar_texto(ferramentas, "Marcos " + texto[0].lower() + texto[1:], "professor").aprovado  # no comeco do texto
    assert ck.checar_texto(ferramentas, texto.replace("o aluno fez", "o aluno marcos fez", 1), "professor").aprovado  # em minuscula
