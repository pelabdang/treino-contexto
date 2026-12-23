"""O "Gerar feedback da IA" sob pedido e o fim do automático (issue #755; ADR 0019, itens 1 a 3 e 9; adendo 25 da ADR 0004).

Provedor falso, sem rede, tudo sintético. Os caminhos BT01 a BT21 vêm de `fixtures/feedback_professor/botao_ia.json` (#757) e a prova de
que nenhum texto de professor vai ao provedor usa o oráculo `explicacao/oraculo_feedback.py`.
"""

import importlib.util
import json
import logging
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from app.autenticacao import ContaAtual, conta_liberada
from app.db.models import (
    Assessoria, Atividade, Atleta, CheckinTreino, Conta, FeedbackProfessor, FeedbackTreino, Professor, UsoIa, VinculoProfessorAtleta,
)
from app.db.session import get_session
from app.llm.camada import ProvedorFalso, Redator
from app.main import criar_app
from app.rotas.feedback_ia import get_redator, relogio
from app.servicos import checkin as checkin_svc
from app.servicos import consentimento, feedback_ia, uso_ia
from app.servicos.professor import agora_utc
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from tests.acesso_de_teste import sem_login


def _modulo(nome, caminho):
    spec = importlib.util.spec_from_file_location(nome, caminho)
    m = importlib.util.module_from_spec(spec)
    sys.modules[nome] = m
    spec.loader.exec_module(m)
    return m


O = _modulo("oraculo_feedback_755", Path(__file__).parents[1] / "explicacao" / "oraculo_feedback.py")
BT = O.carregar("botao_ia")["caminhos"]
EX = O.carregar("exemplos")

AGORA = datetime(2026, 11, 10, 12, 0, tzinfo=timezone.utc)
BOA = ProvedorFalso.TEXTO_BOM
GUARDADO = "Este é um texto guardado de teste.\nEsta linha foi escrita só para os testes.\nNenhum dado real é usado aqui."
MARCADOR_PROF = "MARCADOR-TEXTO-DO-PROFESSOR-755"
RODAPE = "Gerado pela IA a partir dos seus dados. Não é uma recomendação."
RODAPE_PROF = "Gerado pela IA a partir dos dados do aluno. Não é uma recomendação."
INDISPONIVEL = "Ainda não foi possível gerar o feedback deste treino. Tente de novo mais tarde."
SEM_PROVEDOR = "O feedback da IA não está ligado neste app."


class Mundo:
    """Um aluno com conta, um professor conectado, o cliente HTTP e o provedor que grava o que iria à IA."""

    def __init__(self, session):
        self.session = session
        assessoria = Assessoria(nome="Assessoria Fixture")
        session.add(assessoria)
        session.flush()
        self.atleta = Atleta(nome="Ana Modelo", assessoria_id=assessoria.id)
        self.professor = Professor(nome="Carlos Exemplo", assessoria_id=assessoria.id)
        session.add_all([self.atleta, self.professor])
        session.flush()
        self.conta = Conta(email="aluno@fixture.invalid", senha_hash="x", atleta_id=self.atleta.id)
        session.add_all([self.conta, VinculoProfessorAtleta(professor_id=self.professor.id, atleta_id=self.atleta.id,
                                                            consentimento_em=AGORA - timedelta(days=60),
                                                            termo_versao=consentimento.TERMO_VIGENTE)])
        session.commit()
        self.usar(ProvedorFalso())
        self.agora = AGORA
        app = sem_login(criar_app("http://localhost:8081"))
        app.dependency_overrides[get_session] = lambda: session
        app.dependency_overrides[conta_liberada] = lambda: ContaAtual(self.conta.id, self.atleta.id, None, False, 1, AGORA)
        app.dependency_overrides[get_redator] = lambda: self.redator
        app.dependency_overrides[relogio] = lambda: self.agora
        app.dependency_overrides[agora_utc] = lambda: self.agora
        self.client = TestClient(app, raise_server_exceptions=False)
        self.n = 0

    def usar(self, provedor, configurado=True):
        pedidos = []

        class Grava(type(provedor)):
            def completar(self, sistema, usuario, timeout_s):
                pedidos.append(sistema + "\n" + usuario)
                return super().completar(sistema, usuario, timeout_s)

        provedor.__class__ = Grava
        self.provedor, self.pedidos = provedor, pedidos
        self.redator = Redator(provedor if configurado else None, "falso", "falso")

    def atividade(self, subtipo=None, dias=1, checkin=True, atalhos=(), modalidade="corrida", atleta=None):
        self.n += 1
        a = Atividade(atleta_id=(atleta or self.atleta).id, fonte="t", fonte_id=str(self.n), modalidade=modalidade, subtipo=subtipo,
                      inicio=AGORA - timedelta(days=dias, minutes=self.n), fuso_min=0, duracao_s=1800.0, distancia_m=5000.0)
        self.session.add(a)
        self.session.commit()
        if checkin:
            self.checkin(a, atalhos)
        return a

    def checkin(self, a, atalhos=()):
        c = CheckinTreino(atividade_id=a.id, pse=4, sensacao=4, nada_a_relatar=not atalhos, versao="checkin@1",
                          registrado_em=AGORA, atualizado_em=AGORA, **{k: True for k in atalhos})
        self.session.add(c)
        self.session.commit()
        self.session.expire(a)
        return c

    def guardado(self, a, **kw):
        c = self.session.scalars(select(CheckinTreino).where(CheckinTreino.atividade_id == a.id)).first()
        campos = dict(atividade_id=a.id, checkin_id=None if c is None else c.id, checkin_atualizado_em=None if c is None else c.atualizado_em,
                      estado="pronto", motivo=None, texto=GUARDADO, versao_fatos="fatos_treino@2" if c else "fatos_treino@3",
                      versao_prompt="feedback_prompt@9", versao_checagens="checagens_feedback@6", provedor="groq", modelo="modelo-x",
                      tentativas=1, tentado_em=AGORA - timedelta(days=1))
        campos.update(kw)
        self.session.add(FeedbackTreino(**campos))
        self.session.commit()

    def do_professor(self, a, texto=MARCADOR_PROF, professor=None, enviado=AGORA, editado=None):
        self.session.add(FeedbackProfessor(professor_id=(professor or self.professor).id, atleta_id=a.atleta_id, escopo="treino",
                                           atividade_id=a.id, texto=texto, enviado_em=enviado, editado_em=editado,
                                           atualizado_em=editado or enviado))
        self.session.commit()

    def linha(self, a):
        self.session.expire_all()
        return self.session.scalars(select(FeedbackTreino).where(FeedbackTreino.atividade_id == a.id)).first()

    def pedir(self, a, **corpo):
        return self.client.post(f"/atletas/{self.atleta.id}/feedback-ia", json=corpo or {"escopo": "treino", "atividade_id": a.id})

    def ver(self, a):
        r = self.client.get(f"/atletas/{self.atleta.id}/atividades/{a.id}")
        assert r.status_code == 200, r.text
        return r.json()

    def ficha(self, a):
        r = self.client.get(f"/professores/{self.professor.id}/alunos/{self.atleta.id}/treinos/{a.id}")
        assert r.status_code == 200, r.text
        return r.json()

    def usos(self):
        return self.session.scalar(select(func.count()).select_from(UsoIa))


@pytest.fixture
def m(session):
    return Mundo(session)


# ------------------------------------------------------------------ os caminhos BT01 a BT21 (#757)
_DESATUALIZAR = {
    "versao": {"versao_fatos": "fatos_treino@1"},
    "noite": {"recuperacao_importada_em": AGORA},
    "clima": {"clima_visto": "0" * 64},
    "tipo": {"tipo_visto": "longo"},
    "transicao": {"transicao_visto": True},
    "checkin": {"checkin_atualizado_em": AGORA - timedelta(hours=1)},
}


@pytest.mark.parametrize("caso", BT, ids=[c["id"] for c in BT])
def test_caminho_do_botao(m, caso):
    resposta = (caso["respostas_provedor"] or ["boa"])[0]
    m.usar(ProvedorFalso(modo={"boa": "bom"}.get(resposta, resposta)))
    if caso.get("de_outro_atleta"):
        outro = Atleta(nome="Beto Modelo")
        m.session.add(outro)
        m.session.commit()
        a = m.atividade(atleta=outro)
    else:
        a = m.atividade(subtipo="troca" if caso.get("nao_elegivel") else None,
                        checkin=not caso.get("sem_checkin") and not caso.get("nao_elegivel"))
    if caso.get("sem_professor"):
        m.session.query(VinculoProfessorAtleta).delete()
        m.session.commit()
    if caso.get("com_feedback_do_professor"):
        m.do_professor(a)
    guardado = caso["guardado"]
    if guardado == "pronto_em_dia":
        m.guardado(a)
    elif guardado == "sem_feedback":
        m.guardado(a, estado="sem_feedback", motivo="provedor_erro", texto=None, provedor=None, modelo=None)
    elif guardado.startswith("desatualizado_"):
        m.guardado(a, **_DESATUALIZAR[guardado.removeprefix("desatualizado_")])
    for i in range(caso.get("usos_na_ultima_hora", 0)):
        m.session.add(UsoIa(conta_id=m.conta.id, tipo="feedback_ia", ocorrida_em=AGORA - timedelta(minutes=30, seconds=i)))
    m.session.commit()
    antes = m.usos()

    r = m.pedir(a)

    assert len(m.pedidos) == caso["chamadas"]
    assert m.usos() - antes == int(caso["conta_no_limite"])
    assert not any(MARCADOR_PROF in p for p in m.pedidos)
    estado = caso["estado"]
    if estado == "nao_encontrado":
        assert r.status_code == 404 and r.json() == {"detail": "atividade não encontrada"}
    elif estado == "nao_elegivel":
        assert r.status_code == 422 and r.json()["detail"][0]["type"] == "atividade_sem_feedback_ia"
    elif estado == "limite_de_uso":
        assert r.status_code == 429
    else:
        assert r.status_code == 200 and r.json()["estado"] == estado, r.text
        assert r.headers["cache-control"] == "no-store"
    fb = m.linha(a)
    if estado == "pronto":
        texto = BOA if caso["grava_texto"] else GUARDADO
        rodape = feedback_ia.RODAPE_TESTE if caso["grava_texto"] else RODAPE
        assert r.json() == {"estado": "pronto", "texto": texto, "origem_texto": "ia", "rodape_texto": rodape, "mensagem": None, "motivo": None}
        assert fb.texto == texto and fb.exibido_em is not None
    elif estado == "indisponivel":
        assert r.json()["texto"] is None and r.json()["origem_texto"] is None and r.json()["mensagem"] == INDISPONIVEL
        assert fb.estado == "sem_feedback" and fb.texto is None and fb.exibido_em is None and fb.motivo == r.json()["motivo"]
    else:
        assert fb is None


# ------------------------------------------------------------------ nada antes do toque
def test_o_antigo_nao_aparece_antes_do_toque_e_depois_aparece_sem_nova_chamada(m):
    a = m.atividade()
    m.guardado(a)  # automatico antigo, `fatos_treino@2`
    for corpo in (m.ver(a), m.ficha(a)):
        assert corpo["feedback"] is None and GUARDADO.split("\n")[0] not in json.dumps(corpo, ensure_ascii=False)
    assert m.ver(a)["feedback_ia"] == {"estado": "nao_pedido", "texto": None, "origem_texto": None, "rodape_texto": None,
                                       "mensagem": None, "motivo": None}
    assert m.ficha(a)["feedback_ia"] is None and m.linha(a).exibido_em is None
    assert m.pedir(a).json()["texto"] == GUARDADO and m.pedidos == []
    primeiro = m.linha(a).exibido_em
    m.agora = AGORA + timedelta(hours=2)
    m.pedir(a)
    assert m.linha(a).exibido_em == primeiro and m.pedidos == [] and m.usos() == 0  # nao existe "gerar de novo" em dia
    assert m.ver(a)["feedback_ia"]["texto"] == GUARDADO
    da_ficha = m.ficha(a)["feedback_ia"]
    assert (da_ficha["estado"], da_ficha["origem_texto"], da_ficha["rodape_texto"]) == ("pronto", "ia", RODAPE_PROF)


def test_ler_e_fazer_checkin_nao_chamam_o_provedor(m):
    a = m.atividade(checkin=False)
    r = m.client.put(f"/atletas/{m.atleta.id}/atividades/{a.id}/checkin",
                     json={"pse": 4, "sensacao": 4, "nada_a_relatar": True, "atalhos": []})
    assert r.status_code == 200, r.text
    m.ver(a)
    m.ficha(a)
    m.client.get(f"/atletas/{m.atleta.id}/atividades")
    m.client.get(f"/professores/{m.professor.id}/caixa-do-dia")
    assert m.pedidos == [] and m.linha(a) is None


@pytest.mark.parametrize("subtipo", ["multiesporte_pai", "troca"])
def test_nao_elegivel_nao_tem_botao_mas_mostra_o_do_professor(m, subtipo):
    a = m.atividade(subtipo=subtipo, checkin=False)
    m.do_professor(a, texto="Texto sintético do professor.")
    j = m.ver(a)
    assert j["feedback_ia"] is None and j["feedback"] is None and j["feedback_professor"][0]["texto"] == "Texto sintético do professor."


@pytest.mark.parametrize("corpo", [{"escopo": "treino"}, {"escopo": "treino", "atividade_id": 1, "periodo_inicio": "2026-11-02"}])
def test_alvo_invalido(m, corpo):
    r = m.client.post(f"/atletas/{m.atleta.id}/feedback-ia", json=corpo)
    assert r.status_code == 422 and r.json()["detail"][0]["type"] == "alvo_invalido" and m.pedidos == []


@pytest.mark.parametrize("atividade_id", [0, -1, 2**31, 10**20, 999999])
def test_atividade_inexistente_ou_fora_do_intervalo(m, atividade_id):
    r = m.pedir(None, escopo="treino", atividade_id=atividade_id)
    assert r.status_code == 404 and r.json() == {"detail": "atividade não encontrada"} and m.pedidos == []


def test_periodo_fora_da_janela_e_o_422_nao_repete_o_enviado(m):  # o periodo de verdade: test_feedback_ia_periodo_rota.py (#822)
    r = m.client.post(f"/atletas/{m.atleta.id}/feedback-ia", json={"escopo": "semana", "periodo_inicio": "2026-11-02"})
    assert r.status_code == 422 and "2026-11-02" not in r.text and "input" not in r.json()["detail"][0]


# ------------------------------------------------------------------ sem check-in
def test_sem_checkin_gera_le_por_atividade_e_nao_leva_nada_do_checkin(m):
    texto = "Foram 5,00 km em 30 min.\nSem check-in neste treino."  # 2 linhas bastam sem check-in
    m.usar(ProvedorFalso(texto=texto))
    a = m.atividade(checkin=False)
    assert m.pedir(a).json()["texto"] == texto
    (pedido,) = m.pedidos
    assert "ESTE treino não tem check-in" in pedido
    pacote = json.loads(pedido.rsplit("\n", 1)[1])
    assert pacote["versao"] == "fatos_treino@3"
    assert pacote["checkin"] == {"estado": "sem_checkin"} and pacote["carga_pse"] == {"estado": "sem_checkin"}
    fb = m.linha(a)
    assert (fb.checkin_id, fb.checkin_atualizado_em) == (None, None) and fb.exibido_em is not None
    assert m.ver(a)["feedback_ia"]["texto"] == texto  # lido por atividade_id, sem passar pelo check-in
    assert m.pedir(a).json()["texto"] == texto and len(m.pedidos) == 1


def test_texto_que_cita_o_checkin_inexistente_nao_e_gravado(m):
    m.usar(ProvedorFalso(texto="Foram 5,00 km em 30 min.\nVocê marcou sensação bem."))
    a = m.atividade(checkin=False)
    r = m.pedir(a).json()
    assert (r["estado"], r["motivo"], r["texto"]) == ("indisponivel", "texto_reprovado", None)
    assert m.linha(a).texto is None


def test_o_checkin_que_aparece_depois_desatualiza_e_o_toque_gera_de_novo(m):
    a = m.atividade(checkin=False)
    m.pedir(a)
    m.checkin(a)
    assert m.ver(a)["feedback_ia"]["estado"] == "desatualizado" and m.ver(a)["feedback_ia"]["texto"] is None
    assert m.ficha(a)["feedback_ia"] is None
    assert m.pedir(a).json()["estado"] == "pronto" and len(m.pedidos) == 2
    fb = m.linha(a)
    assert fb.checkin_id is not None and fb.checkin_atualizado_em is not None and fb.tentativas == 1
    assert m.session.scalar(select(func.count()).select_from(FeedbackTreino)) == 1


def test_apagar_o_checkin_nao_apaga_o_feedback_gerado_sem_ele(m):
    a = m.atividade(checkin=False)
    m.pedir(a)
    m.checkin(a)
    assert checkin_svc.apagar_checkin(m.session, a.id)
    assert m.ver(a)["feedback_ia"]["estado"] == "pronto" and len(m.pedidos) == 1


# ------------------------------------------------------------------ exibido_em na regeneracao
def test_regeracao_pelo_botao_marca_o_texto_novo_como_exibido(m):
    a = m.atividade()
    m.guardado(a, exibido_em=AGORA - timedelta(days=1), checkin_atualizado_em=AGORA - timedelta(hours=1))
    assert m.ver(a)["feedback_ia"]["estado"] == "desatualizado"
    assert m.pedir(a).json()["texto"] == BOA
    assert m.linha(a).exibido_em.replace(tzinfo=timezone.utc) == AGORA


@pytest.mark.parametrize("modo", ["erro", "ruim", "limite"])
def test_falha_na_regeracao_nao_apaga_o_texto_guardado(m, modo):
    m.usar(ProvedorFalso(modo=modo))
    a = m.atividade()
    m.guardado(a, exibido_em=AGORA - timedelta(days=1), checkin_atualizado_em=AGORA - timedelta(hours=1))
    assert m.pedir(a).json()["estado"] == "indisponivel"
    fb = m.linha(a)
    assert (fb.estado, fb.texto) == ("pronto", GUARDADO) and fb.exibido_em is not None
    j = m.ver(a)["feedback_ia"]
    assert j["estado"] == "desatualizado" and j["texto"] is None


def test_sem_provedor_nao_chama_nem_conta_e_o_get_volta_a_nao_pedido(m):
    m.usar(ProvedorFalso(), configurado=False)
    a = m.atividade()
    r = m.pedir(a).json()
    assert (r["estado"], r["motivo"], r["mensagem"]) == ("indisponivel", "provedor_nao_configurado", SEM_PROVEDOR)
    assert m.pedidos == [] and m.usos() == 0
    assert m.ver(a)["feedback_ia"]["estado"] == "nao_pedido"


@pytest.mark.parametrize("apagar", ["checkin", "atividade"])
def test_o_que_some_durante_a_chamada_nao_e_gravado(m, apagar):
    a = m.atividade()
    atividade_id = a.id

    class Apaga(ProvedorFalso):
        def completar(self, sistema, usuario, timeout_s):
            if apagar == "checkin":
                checkin_svc.apagar_checkin(m.session, atividade_id)
            else:
                m.session.delete(m.session.get(Atividade, atividade_id))
                m.session.commit()
            return super().completar(sistema, usuario, timeout_s)

    m.usar(Apaga())
    r = m.pedir(None, escopo="treino", atividade_id=atividade_id)
    if apagar == "checkin":
        assert r.status_code == 200 and r.json()["estado"] == "indisponivel" and r.json()["texto"] is None
    else:
        assert r.status_code == 404
    assert m.session.scalar(select(func.count()).select_from(FeedbackTreino)) == 0


# ------------------------------------------------------------------ limite de 10 por hora por aluno
def test_limite_de_10_por_hora_com_a_frase_pronta(m):
    treinos = [m.atividade(dias=1 + i) for i in range(11)]
    for i, a in enumerate(treinos[:10]):
        m.agora = AGORA + timedelta(minutes=i)  # o primeiro uso e as 12:00; libera as 13:00
        assert m.pedir(a).status_code == 200
    m.agora = AGORA + timedelta(minutes=48, seconds=30)
    r = m.pedir(treinos[10])
    # 13:00:00 - 12:48:30 = 690 s -> 11,5 min -> para cima, 12
    assert r.status_code == 429 and r.headers["retry-after"] == "690" and r.headers["cache-control"] == "no-store"
    assert r.json() == {"detail": "Você fez 10 pedidos à IA na última hora.", "espere_s": 690,
                        "espere_texto": "Tente de novo em 12 minutos."}
    assert len(m.pedidos) == 10 and m.usos() == 10 and m.linha(treinos[10]) is None
    assert m.pedir(treinos[0]).status_code == 200 and m.usos() == 10  # o guardado em dia nao conta nem e barrado
    m.agora = AGORA + timedelta(minutes=60, seconds=1)
    assert m.pedir(treinos[10]).status_code == 200


def test_o_limite_e_por_conta_e_por_tipo(m):
    outra = Conta(email="outro@fixture.invalid", senha_hash="x", professor_id=m.professor.id)
    m.session.add(outra)
    m.session.commit()
    for conta, tipo in [(m.conta.id, "rascunho"), (outra.id, "feedback_ia")]:
        m.session.add_all([UsoIa(conta_id=conta, tipo=tipo, ocorrida_em=AGORA) for _ in range(10)])
    m.session.commit()
    assert m.pedir(m.atividade()).status_code == 200


@pytest.mark.parametrize("segundos,texto", [(1, "1 minuto"), (60, "1 minuto"), (61, "2 minutos"), (3600, "60 minutos")])
def test_espere_texto(segundos, texto):
    assert uso_ia.espere_texto(segundos) == f"Tente de novo em {texto}." and len(uso_ia.espere_texto(segundos)) <= 40


# ------------------------------------------------------------------ nenhum texto de professor vai ao provedor
def _montar_o_botao(session, mundo, professor_id, pacote, agora):
    """A montagem REAL do botao no mundo do oraculo: grava os feedbacks dos professores no banco e pede o de um aluno do professor."""
    for i, f in enumerate(mundo["feedbacks"]):
        atleta_id = mundo["alunos"][f["aluno"]]
        if session.get(Atleta, atleta_id) is None:  # conta excluida no cenario
            continue
        a = Atividade(atleta_id=atleta_id, fonte="o", fonte_id=f"f{i}", modalidade="corrida", inicio=agora - timedelta(days=1, minutes=i),
                      duracao_s=1800.0, distancia_m=5000.0)
        session.add(a)
        session.flush()
        session.add(FeedbackProfessor(professor_id=mundo["professores"][f["professor"]], atleta_id=atleta_id, escopo="treino",
                                      atividade_id=a.id, texto=f["texto"], enviado_em=O.momento(f["enviado_em"]),
                                      atualizado_em=O.momento(f["enviado_em"])))
    session.commit()
    # o treino pedido TEM texto do professor, para provar que nem o do proprio treino vai
    fb = session.scalars(select(FeedbackProfessor).where(FeedbackProfessor.professor_id == professor_id)).first()
    if fb is None:  # professor sem nenhum texto (cenario `sem_exemplos`): o pedido sai de um treino novo de um aluno qualquer
        alvo = Atividade(atleta_id=session.scalars(select(Atleta.id)).first(), fonte="o", fonte_id="alvo", modalidade="corrida",
                         inicio=agora - timedelta(hours=3), duracao_s=1800.0, distancia_m=5000.0)
        session.add(alvo)
        session.commit()
        return feedback_ia.montar_pedido(session, alvo)
    return feedback_ia.montar_pedido(session, session.get(Atividade, fb.atividade_id))


@pytest.mark.parametrize("ident", [c["id"] for c in EX["cenarios"]])
def test_oraculo_o_pedido_do_botao_nao_leva_nenhum_texto_de_professor(session, tmp_path, ident):
    """O oraculo e o do rascunho (os esperados TEM de aparecer): para o botao, tudo falta e nada vaza nem identifica ninguem."""
    (cenario,) = [c for c in EX["cenarios"] if c["id"] == ident]
    problemas = O.rodar_cenario(session, EX, cenario, {}, tmp_path, montar=_montar_o_botao)
    assert sorted(problemas) == sorted(f"faltou:{i}" for i in cenario["esperados"])


def test_o_botao_pela_rota_so_manda_o_prompt_e_o_pacote(m):
    a = m.atividade()
    outro = m.atividade(dias=2)
    m.do_professor(a)
    m.do_professor(outro, texto="MARCADOR-DE-OUTRO-TREINO-755")
    assert m.pedir(a).status_code == 200
    (pedido,) = m.pedidos
    sistema, pacote = feedback_ia.montar_pedido(m.session, a)
    assert pedido == sistema + "\n" + json.dumps(pacote, ensure_ascii=False, separators=(",", ":"))
    for proibido in (MARCADOR_PROF, "MARCADOR-DE-OUTRO-TREINO-755", "Carlos Exemplo", "Ana Modelo", "aluno@fixture", "2026-11-"):
        assert proibido not in pedido


def test_nada_do_texto_nem_do_pacote_vai_para_o_log(m, caplog, capsys):
    caplog.set_level(logging.DEBUG)
    marcador = "Este marcador de resposta 755 é só de teste."
    for provedor in (ProvedorFalso(texto=f"{marcador}\nEsta linha é de teste.\nNenhum dado real é usado aqui."),
                     ProvedorFalso(texto=f"Você correu 99 km, {marcador}"), ProvedorFalso(modo="erro")):
        m.usar(provedor)
        a = m.atividade()
        m.do_professor(a)
        m.pedir(a)
        m.ver(a)
        m.ficha(a)
    saida = capsys.readouterr()
    for proibido in (marcador, MARCADOR_PROF, "fatos_treino", "99 km"):
        assert proibido not in caplog.text and proibido not in saida.out + saida.err


# ------------------------------------------------------------------ os dois objetos nas leituras
def test_feedback_professor_formato_ordem_datas_e_quem_ve(m):
    a = m.atividade()
    outro = Professor(nome="Dora Exemplo", assessoria_id=m.professor.assessoria_id)  # sem vinculo: "desconectado"
    m.session.add(outro)
    m.session.commit()
    a.fuso_min = -180  # 02:00 UTC de 26/11 ainda e 25/11 para o aluno
    m.session.commit()
    envio = datetime(2026, 11, 26, 2, 0, tzinfo=timezone.utc)
    m.do_professor(a, texto="Seu pace ficou bom.\nVocê soube segurar.", enviado=envio, editado=datetime(2026, 11, 27, 15, 0, tzinfo=timezone.utc))
    m.do_professor(a, texto="Texto sintético mais antigo.", professor=outro, enviado=envio - timedelta(days=1))
    j = m.ver(a)["feedback_professor"]
    assert [x["autor_texto"] for x in j] == ["Carlos Exemplo · 25/11", "Dora Exemplo · 24/11"]
    assert j[0] == {"texto": "Seu pace ficou bom.\nVocê soube segurar.", "origem_texto": "professor", "autor_texto": "Carlos Exemplo · 25/11",
                    "enviado_texto": None, "editado_texto": "editado em 27/11", "enviado_em": "2026-11-26T02:00:00Z"}
    assert j[1]["editado_texto"] is None
    m.agora = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)
    (ficha,) = m.ficha(a)["feedback_professor"]  # so o dele
    assert ficha["texto"] == "Seu pace ficou bom.\nVocê soube segurar."  # nunca reescrito
    assert ficha["enviado_texto"] == "Você enviou este feedback em 25/11."


def test_sem_texto_e_lista_vazia(m):
    a = m.atividade()
    assert m.ver(a)["feedback_professor"] == [] and m.ficha(a)["feedback_professor"] == []


def test_caixa_do_dia_traz_os_dois_e_o_feedback_antigo_nulo(m):
    a = m.atividade(atalhos=("dor",), dias=0)
    m.guardado(a)
    m.do_professor(a, texto="Texto sintético para a caixa.")

    def detalhe():
        r = m.client.get(f"/professores/{m.professor.id}/caixa-do-dia")
        assert r.status_code == 200, r.text
        (aluno,) = r.json()["alunos"]
        return aluno["treinos"][0]["detalhe"], r.text

    d, corpo = detalhe()
    assert d["feedback"] is None and d["feedback_ia"] is None and GUARDADO.split("\n")[0] not in corpo
    assert d["feedback_professor"][0]["texto"] == "Texto sintético para a caixa."
    m.pedir(a)
    d, _ = detalhe()
    assert (d["feedback_ia"]["texto"], d["feedback_ia"]["origem_texto"], d["feedback_ia"]["rodape_texto"]) == (GUARDADO, "ia", RODAPE_PROF)


def test_a_lista_nao_diz_estado_de_feedback(m):
    a = m.atividade()
    m.guardado(a, exibido_em=AGORA)
    r = m.client.get(f"/atletas/{m.atleta.id}/atividades")
    assert r.json()["itens"][0]["feedback_estado"] is None and GUARDADO.split("\n")[0] not in r.text


def test_as_leituras_com_texto_nao_ficam_em_cache(m):
    a = m.atividade()
    assert m.client.get(f"/atletas/{m.atleta.id}/atividades/{a.id}").headers["cache-control"] == "no-store"
    assert m.client.get(f"/professores/{m.professor.id}/alunos/{m.atleta.id}/treinos/{a.id}").headers["cache-control"] == "no-store"
