"""Montagem do pedido do rascunho (#754, ADR 0019, itens 3 a 5), ligada ao oraculo da #757. Tudo sintetico, provedor falso, sem rede."""

import importlib.util
import json
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest
from app.db.models import Atividade, Atleta, CheckinTreino, FeedbackProfessor
from app.llm import limites_feedback as lim
from app.llm import prompt_rascunho
from app.servicos import rascunho

TESTS = Path(__file__).parents[1]
_spec = importlib.util.spec_from_file_location("oraculo_feedback_754", TESTS / "explicacao" / "oraculo_feedback.py")
O = importlib.util.module_from_spec(_spec)
sys.modules["oraculo_feedback_754"] = O
_spec.loader.exec_module(O)

EX = O.carregar("exemplos")
CENARIOS = {c["id"]: c for c in EX["cenarios"]}
PACOTE = {"versao": "fatos_treino@2", "treino": {"modalidade": "corrida", "distancia_texto": "8,20 km"}}


def montar_do_produto(session, mundo, professor_id, pacote, agora):
    """Os feedbacks do oraculo viram linhas de `feedback_professor`; a selecao e a montagem sao as do produto."""
    for n, f in enumerate(mundo["feedbacks"]):
        atleta_id = mundo["alunos"][f["aluno"]]
        if session.get(Atleta, atleta_id) is None:  # conta excluida: a linha teria saido junto
            continue
        alvo = {"escopo": f["escopo"]}
        if f["escopo"] == "treino":
            a = Atividade(atleta_id=atleta_id, fonte="t", fonte_id=f["id"], modalidade=f["modalidade"], tipo_treino=f["tipo"],
                          inicio=O.momento(f["enviado_em"]), duracao_s=1800.0)
            session.add(a)
            session.flush()
            alvo["atividade_id"] = a.id
        else:
            alvo["periodo_inicio"] = date(2029, 1, 1) + timedelta(weeks=n)
        session.add(FeedbackProfessor(professor_id=mundo["professores"][f["professor"]], atleta_id=atleta_id, texto=f["texto"],
                                      enviado_em=O.momento(f["enviado_em"]), atualizado_em=O.momento(f["enviado_em"]), **alvo))
    session.commit()
    pedido = rascunho.montar_pedido(pacote, rascunho.selecionar_exemplos(session, professor_id, agora))
    return pedido.sistema, pedido.usuario


@pytest.mark.parametrize("invertida", [False, True], ids=["ordem_normal", "criacao_invertida"])
@pytest.mark.parametrize("ident", list(CENARIOS))
def test_o_pedido_do_produto_passa_no_oraculo(session, tmp_path, ident, invertida):
    assert O.rodar_cenario(session, EX, CENARIOS[ident], PACOTE, tmp_path, montar=montar_do_produto, criacao_invertida=invertida) == []


@pytest.mark.parametrize("caso", EX["cortes"], ids=[c["id"] for c in EX["cortes"]])
def test_corte_do_exemplo_do_produto(caso):
    if "partes" in caso:
        texto = " ".join(letra * n + fim for letra, n, fim in caso["partes"])
    else:
        texto = " ".join([caso["palavra"][0]] * caso["palavra"][1])
    assert rascunho.cortar_exemplo(texto) == O.cortar_exemplo(texto)
    assert len(rascunho.cortar_exemplo(texto)) == caso["tamanho_esperado"]


def test_corte_sem_nenhum_espaco_respeita_o_teto():
    assert len(rascunho.cortar_exemplo("x" * 700)) == lim.EXEMPLO_MAX_CARACTERES


def test_prompt_fixo_cabe_no_teto():
    assert len(prompt_rascunho.TEXTO) <= lim.PROMPT_MAX_CARACTERES


def _pacote_de(tamanho):
    p = {"versao": "fatos_treino@2", "enchimento": ""}
    base = len(json.dumps(p, ensure_ascii=False, separators=(",", ":")))
    p["enchimento"] = "x" * (tamanho - base)
    assert len(json.dumps(p, ensure_ascii=False, separators=(",", ":"))) == tamanho
    return p


def _exemplos(texto):
    return [rascunho.Exemplo("treino", "corrida", "intervalado", rascunho.cortar_exemplo(f"{n:02d} {texto}")) for n in range(10)]


def test_pior_caso_normal_leva_os_dez_dentro_do_teto():
    exemplos = _exemplos("Frase curta. " * 53)  # 700 caracteres antes do corte
    assert all(e.texto.endswith(".") and len(e.texto) <= 500 for e in exemplos)  # corte no fim de uma frase
    p = rascunho.montar_pedido(_pacote_de(3500), exemplos, motivos=("numero_fora_do_pacote",) * 20)
    assert len(p.exemplos) == 10 and len(p.sistema) + len(p.usuario) <= lim.PEDIDO_MAX_CARACTERES


def test_acima_de_14000_saem_os_mais_antigos_um_a_um():
    exemplos = _exemplos('"' * 497)  # as aspas dobram no JSON
    p = rascunho.montar_pedido(_pacote_de(3500), exemplos)
    n = len(p.exemplos)
    assert 0 < n < 10 and len(p.sistema) + len(p.usuario) <= lim.PEDIDO_MAX_CARACTERES
    assert list(p.exemplos) == [e.texto for e in exemplos[-n:]]  # ficam os mais novos, na ordem
    um_a_mais = json.dumps(exemplos[-n - 1].item(), ensure_ascii=False, separators=(",", ":"))
    assert len(p.sistema) + len(p.usuario) + len(um_a_mais) + 1 > lim.PEDIDO_MAX_CARACTERES  # nao tirou mais do que precisava


def test_pacote_acima_de_3500_nao_vira_pedido_e_nunca_e_cortado():
    assert rascunho.montar_pedido(_pacote_de(3501), []) is None
    assert rascunho.montar_pedido(_pacote_de(3500), []) is not None


def test_pedido_sem_exemplos_e_sem_motivos():
    p = rascunho.montar_pedido(PACOTE, [])
    assert json.loads(p.usuario) == {"fatos": PACOTE, "exemplos": []} and p.sistema == prompt_rascunho.TEXTO


def _atividade(session, **kw):
    atleta = Atleta(nome="Aluno Fixture Pacote")
    session.add(atleta)
    session.flush()
    base = dict(atleta_id=atleta.id, fonte="t", fonte_id="1", modalidade="corrida", tipo_treino="leve", inicio=O.momento("2030-03-06T09:00:00+00:00"),
                fuso_min=-180, duracao_s=2820.0, distancia_m=8200.0, fc_media=146.0)
    a = Atividade(**(base | kw))
    session.add(a)
    session.commit()
    return a


def test_pacote_sem_checkin_nao_leva_nada_do_checkin(session):
    p = rascunho.pacote_do_rascunho(session, _atividade(session))
    assert p["versao"] == "fatos_treino@3"
    assert p["checkin"] == {"estado": "sem_checkin"} and p["carga_pse"] == {"estado": "sem_checkin"}
    assert p["treino"]["distancia_texto"] == "8,20 km"
    assert len(json.dumps(p, ensure_ascii=False, separators=(",", ":"))) <= lim.PACOTE_MAX_CARACTERES


def test_pacote_com_checkin_nao_leva_a_observacao(session):
    a = _atividade(session)
    quando = a.inicio
    session.add(CheckinTreino(atividade_id=a.id, pse=4, sensacao=4, nada_a_relatar=False, texto="OBSERVACAO-SINTETICA-754", versao="checkin@1",
                              registrado_em=quando, atualizado_em=quando))
    session.commit()
    session.refresh(a)
    p = rascunho.pacote_do_rascunho(session, a)
    assert p["checkin"]["pse"] == 4 and "OBSERVACAO-SINTETICA-754" not in json.dumps(p)


@pytest.mark.parametrize("subtipo", ["multiesporte_pai", "troca"])
def test_treino_nao_elegivel_nao_tem_pacote(session, subtipo):
    assert rascunho.pacote_do_rascunho(session, _atividade(session, subtipo=subtipo)) is None


# ------------------------------------------------------------------ `rascunho_prompt@2` (#823): so acrescenta o paragrafo de periodo
SHA256_DO_PROMPT_1_ATE_A_ULTIMA_LINHA = "c654796a044ae26bac38bd802afaf221c944ac9d967cdf7391068b45d74dc262"  # o TEXTO do `@1`, sem a linha final "Responda somente..."
MARCA_PERIODO = "SEMANA OU QUINZENA:"
LINHA_FINAL = "Responda somente com o texto do rascunho."


def test_o_prompt_2_ate_o_paragrafo_de_periodo_e_o_do_1():
    import hashlib

    assert prompt_rascunho.TEXTO.count(MARCA_PERIODO) == 1
    antes = prompt_rascunho.TEXTO[: prompt_rascunho.TEXTO.index(MARCA_PERIODO)]
    assert hashlib.sha256(antes.encode()).hexdigest() == SHA256_DO_PROMPT_1_ATE_A_ULTIMA_LINHA


def test_o_paragrafo_de_periodo_e_o_ultimo_trecho_do_prompt():
    depois = prompt_rascunho.TEXTO[prompt_rascunho.TEXTO.index(MARCA_PERIODO):]
    paragrafo, linha_final = depois.rsplit("\n\n", 1)
    assert "\n" not in paragrafo and linha_final == LINHA_FINAL and prompt_rascunho.TEXTO.endswith(LINHA_FINAL)
