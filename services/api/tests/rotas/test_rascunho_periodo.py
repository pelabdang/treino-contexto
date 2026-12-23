"""Rascunho de semana e quinzena do professor (#823; ADR 0019, itens 3 a 5, 7; ADR 0004, adendo 25). Provedor falso que grava os pedidos, tudo sintetico.

"Hoje" do aluno: segunda 14/12/2026 (fuso -180). Semana fechada mais recente: 07/12. Janela: a partir de 21/09/2026. Nenhuma chamada ao provedor real.
"""

import json
import logging
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest
from app.db.models import (Assessoria, Atividade, Atleta, CheckinTreino, Conta, FeedbackIaPeriodo, FeedbackProfessor, FeedbackTreino, Professor,
                           RecuperacaoDia, UsoIa, VinculoProfessorAtleta)
from app.db.session import get_session
from app.explicacao import checagens_rascunho as ck
from app.llm import limites_feedback as lim
from app.llm import prompt_rascunho
from app.llm.camada import ErroProvedor, ProvedorFalso, Redator
from app.main import criar_app
from app.rotas.chat import get_redator
from app.servicos import conexoes_vivas, exclusao, rascunho
from app.servicos import conta as svc_conta
from app.servicos.consentimento import TERMO_VIGENTE
from app.servicos.fatos_periodo_banco import fatos_do_periodo
from app.servicos.professor import agora_utc
from fastapi.testclient import TestClient
from sqlalchemy import func, select

SENHA = "senha-de-teste-123"
HOJE = datetime(2026, 12, 14, 15, 0, tzinfo=timezone.utc)
SEMANA = "2026-12-07"
QUINZENA = "2026-11-30"
SEMANA_VAZIA = "2026-11-23"
SEMANA_FORA = "2026-09-14"
QUINZENA_FORA = "2026-09-07"
# Passa nas checagens de periodo com o pacote do `m`: so numeros do pacote, sem elogio, sem data.
BOA = "Foi 1 treino na semana, 47 min de corrida.\nA carga pela PSE não foi calculada."
RUIM = "MARCADOR-REPROVADO-823: descanse amanhã, foram 99 km."
MARC_A, MARC_B, MARC_C = "MARCADOR-ALUNO-A-823", "MARCADOR-ALUNO-B-823", "MARCADOR-ALUNO-DESCONECTADO-823"


class Roteiro(ProvedorFalso):
    """Responde na ordem do roteiro (texto ou excecao; o ultimo se repete se `repete`) e GRAVA os pedidos."""

    def __init__(self, *respostas, repete=False):
        super().__init__()
        self.respostas, self.pedidos, self.repete, self.antes = list(respostas), [], repete, None

    def completar(self, sistema, usuario, timeout_s):
        self.pedidos.append((sistema, usuario))
        if self.antes:
            self.antes()
        r = self.respostas[0] if self.repete else self.respostas.pop(0)
        if isinstance(r, BaseException):
            raise r
        return r

    @property
    def tudo(self):
        return " ".join(s + u for s, u in self.pedidos)


@pytest.fixture
def prov():
    return {"falso": Roteiro(BOA, repete=True)}


@pytest.fixture
def client(session, prov):
    a = criar_app("http://localhost:8081")
    a.dependency_overrides[get_session] = lambda: session
    a.dependency_overrides[get_redator] = lambda: Redator(prov["falso"], "falso", "falso-1")
    a.dependency_overrides[agora_utc] = lambda: HOJE
    return TestClient(a, raise_server_exceptions=False)


@pytest.fixture
def m(session):
    ass = Assessoria(nome="Assessoria Teste")
    session.add(ass)
    session.flush()
    ana, bia, cora = (Atleta(nome=n, assessoria_id=ass.id) for n in ("Ana Modelo", "Bia Modelo", "Cora Modelo"))
    carlos, dora = (Professor(nome=n, assessoria_id=ass.id) for n in ("Carlos Exemplo", "Dora Exemplo"))
    session.add_all([ana, bia, cora, carlos, dora])
    session.flush()
    ativs = {}
    for nome, quem, dia, fid in (("ana", ana, datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc), "1"),
                                 ("ana_fora", ana, datetime(2026, 9, 15, 12, 0, tzinfo=timezone.utc), "2"),
                                 ("bia", bia, datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc), "3"),
                                 ("cora", cora, datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc), "4")):
        a = Atividade(atleta_id=quem.id, fonte="t", fonte_id=fid, modalidade="corrida", inicio=dia, fuso_min=-180, duracao_s=2820.0,
                      distancia_m=8200.0, tipo_treino="leve")
        session.add(a)
        ativs[nome] = a
    for prof in (carlos, dora):
        for quem in (ana, bia, cora):
            session.add(VinculoProfessorAtleta(professor_id=prof.id, atleta_id=quem.id, consentimento_em=HOJE - timedelta(days=400),
                                               termo_versao=TERMO_VIGENTE))
    for email, kw in (("carlos@exemplo.com", dict(professor_id=carlos.id)), ("dora@exemplo.com", dict(professor_id=dora.id)),
                      ("ana@exemplo.com", dict(atleta_id=ana.id))):
        svc_conta.criar_conta(session, email, SENHA, **kw)
    session.commit()
    return dict(ana=ana.id, bia=bia.id, cora=cora.id, carlos=carlos.id, dora=dora.id, ativ_ana=ativs["ana"].id, ativ_bia=ativs["bia"].id)


def _h(client, quem="carlos"):
    r = client.post("/sessao", json={"email": f"{quem}@exemplo.com", "senha": SENHA})
    return {"Authorization": f"Bearer {r.json()['token']}"}


def _rascunho(client, m, escopo="semana", inicio=SEMANA, aluno="ana", prof="carlos", **extra):
    corpo = {"escopo": escopo, **({} if inicio is None else {"periodo_inicio": inicio}), **extra}
    return client.post(f"/professores/{m[prof]}/alunos/{m[aluno]}/feedbacks/rascunho", json=corpo, headers=_h(client, prof))


def _texto(session, m, aluno, texto, escopo, inicio=None, dias_atras=5, prof="carlos", atividade=None):
    quando = HOJE - timedelta(days=dias_atras)
    alvo = dict(atividade_id=m[f"ativ_{atividade}"]) if escopo == "treino" else dict(periodo_inicio=date.fromisoformat(inicio))
    session.add(FeedbackProfessor(professor_id=m[prof], atleta_id=m[aluno], escopo=escopo, texto=texto, enviado_em=quando, atualizado_em=quando,
                                  **alvo))
    session.commit()


def _exemplos(prov, i=-1):
    return json.loads(prov["falso"].pedidos[i][1])["exemplos"]


# ------------------------------------------------------------------ o caminho feliz
@pytest.mark.parametrize("escopo,inicio,aluno", [("semana", SEMANA, "ana"), ("quinzena", QUINZENA, "ana")])
def test_rascunho_de_semana_e_de_quinzena(client, session, m, prov, escopo, inicio, aluno):
    antes = (session.scalar(select(func.count()).select_from(FeedbackProfessor)), session.scalar(select(func.count()).select_from(FeedbackTreino)))
    r = _rascunho(client, m, escopo, inicio)
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store", r.text
    assert r.json() == {"texto": BOA, "mensagem": None, "motivo": None, "sem_exemplos_texto": "Você ainda não tem feedbacks enviados; o rascunho vem sem o seu estilo."}
    ((sistema, usuario),) = prov["falso"].pedidos
    assert sistema == prompt_rascunho.TEXTO and prompt_rascunho.VERSAO == "rascunho_prompt@4"
    corpo = json.loads(usuario)
    pacote = fatos_do_periodo(session, m["ana"], escopo, date.fromisoformat(inicio))
    assert corpo == {"fatos": pacote, "exemplos": []} and pacote["versao"] == "fatos_periodo@2" and pacote["periodo"]["escopo"] == escopo
    assert len(sistema) + len(usuario) <= lim.PEDIDO_MAX_CARACTERES
    # nada gravado, so um uso do contador
    session.expire_all()
    assert antes == (session.scalar(select(func.count()).select_from(FeedbackProfessor)), session.scalar(select(func.count()).select_from(FeedbackTreino)))
    assert session.scalars(select(FeedbackIaPeriodo)).all() == []
    assert session.scalar(select(func.count()).select_from(UsoIa)) == 1


def test_exemplos_de_qualquer_escopo_so_texto_e_rotulo(client, session, m, prov):
    _texto(session, m, "ana", "Texto de treino.", "treino", atividade="ana", dias_atras=9)
    _texto(session, m, "bia", "Texto de semana.", "semana", "2026-11-23", dias_atras=7)
    _texto(session, m, "bia", "Texto de quinzena.", "quinzena", "2026-11-09", dias_atras=3)
    assert _rascunho(client, m).status_code == 200
    assert _exemplos(prov) == [{"escopo": "treino", "modalidade": "corrida", "tipo": "leve", "texto": "Texto de treino."},
                               {"escopo": "semana", "texto": "Texto de semana."}, {"escopo": "quinzena", "texto": "Texto de quinzena."}]
    assert _rascunho(client, m).json()["sem_exemplos_texto"] is None
    # nada de id, nome nem data de outro aluno
    usuario = prov["falso"].pedidos[0][1]
    assert not re.search(r"Ana|Bia|Cora|\d{4}-\d{2}-\d{2}|atleta_id|atividade_id|periodo_inicio", usuario)


def test_texto_de_exemplo_e_cortado_em_500(client, session, m, prov):
    _texto(session, m, "bia", "Frase curta e inteira. " * 40, "semana", "2026-11-23")
    assert _rascunho(client, m).status_code == 200
    (e,) = _exemplos(prov)
    assert len(e["texto"]) <= lim.EXEMPLO_MAX_CARACTERES and e["texto"].endswith(".")


def test_so_os_dez_ultimos(client, session, m, prov):
    for n in range(12):
        _texto(session, m, "bia", f"Exemplo numero {n:02d} do professor.", "semana", (date(2026, 9, 21) + timedelta(weeks=n)).isoformat(), dias_atras=40 - n)
    assert _rascunho(client, m).status_code == 200
    assert [e["texto"] for e in _exemplos(prov)] == [f"Exemplo numero {n:02d} do professor." for n in range(2, 12)]


def test_exemplos_de_outro_professor_nunca_entram(client, session, m, prov):
    _texto(session, m, "bia", "MARCADOR-DA-DORA-823 texto dela.", "semana", "2026-11-23", prof="dora")
    assert _rascunho(client, m).status_code == 200
    assert "MARCADOR-DA-DORA-823" not in prov["falso"].tudo and _exemplos(prov) == []


# ------------------------------------------------------------------ condicao 1 do Caio, no periodo
def _mundo_do_oraculo(session, m):
    """A tem texto de semana, B de quinzena e C (o que vai desconectar) de semana; os tres alunos estao conectados ao Carlos."""
    _texto(session, m, "ana", f"{MARC_A} sobre a semana.", "semana", "2026-11-23", dias_atras=9)
    _texto(session, m, "bia", f"{MARC_B} sobre a quinzena.", "quinzena", "2026-11-09", dias_atras=7)
    _texto(session, m, "cora", f"{MARC_C} sobre a semana.", "semana", "2026-11-23", dias_atras=5)


def _vinculo(session, m, quem):
    return session.get(VinculoProfessorAtleta, (m["carlos"], m[quem]))


def _desfazer(session, m, quem):
    conexoes_vivas.desfazer(session, m["cora"], m["carlos"], quem, HOJE)
    session.commit()


CAMINHOS = {
    "desconectado_pelo_atleta": lambda s, m: _desfazer(s, m, "atleta"),
    "desconectado_pelo_professor": lambda s, m: _desfazer(s, m, "professor"),
    "consentimento_revogado": lambda s, m: (setattr(_vinculo(s, m, "cora"), "consentimento_revogado_em", HOJE), s.commit()),
    "termo_desatualizado": lambda s, m: (setattr(_vinculo(s, m, "cora"), "termo_versao", "termo@0"), s.commit()),
    "reconexao_nao_traz_o_antigo": lambda s, m: (_desfazer(s, m, "atleta"), s.add(VinculoProfessorAtleta(
        professor_id=m["carlos"], atleta_id=m["cora"], consentimento_em=HOJE - timedelta(days=1), termo_versao=TERMO_VIGENTE)), s.commit()),
    "conta_excluida": lambda s, m: exclusao.excluir_atleta(s, m["cora"], Path(".")),
}


@pytest.mark.parametrize("caminho", list(CAMINHOS))
@pytest.mark.parametrize("escopo,inicio", [("semana", SEMANA), ("quinzena", QUINZENA)])
def test_o_marcador_do_aluno_desconectado_nunca_chega_ao_provedor(client, session, m, prov, caminho, escopo, inicio):
    _mundo_do_oraculo(session, m)
    CAMINHOS[caminho](session, m)
    assert _rascunho(client, m, escopo, inicio).status_code == 200
    assert MARC_C not in prov["falso"].tudo  # nem no sistema, nem nos fatos, nem nos exemplos
    assert {e["texto"] for e in _exemplos(prov)} == {f"{MARC_A} sobre a semana.", f"{MARC_B} sobre a quinzena."}  # os de A e B chegam


def test_com_todos_conectados_os_tres_marcadores_chegam(client, session, m, prov):
    _mundo_do_oraculo(session, m)
    assert _rascunho(client, m).status_code == 200
    assert all(x in prov["falso"].tudo for x in (MARC_A, MARC_B, MARC_C))


def test_a_condicao_1_vale_tambem_na_segunda_tentativa(client, session, m, prov):
    _mundo_do_oraculo(session, m)
    prov["falso"] = Roteiro(RUIM, BOA)
    prov["falso"].antes = lambda: _desfazer(session, m, "atleta") if len(prov["falso"].pedidos) == 1 else None
    assert _rascunho(client, m).json()["texto"] == BOA
    assert MARC_C in prov["falso"].pedidos[0][1] and MARC_C not in prov["falso"].pedidos[1][1]


# ------------------------------------------------------------------ o que nunca vai ao provedor
def test_pedido_leva_a_recuperacao_so_com_os_campos_permitidos_e_nada_de_data_nem_observacao(client, session, m, prov):
    session.add(CheckinTreino(atividade_id=m["ativ_ana"], pse=4, sensacao=4, nada_a_relatar=False, dor=True, texto="OBSERVACAO-SINTETICA-823",
                              versao="checkin@1", registrado_em=HOJE, atualizado_em=HOJE))
    for dia in range(6, 14):
        session.add(RecuperacaoDia(atleta_id=m["ana"], origem="garmin_connect", noite=date(2026, 12, dia), sono_s=27001 + dia, vfc_ms=73.37,
                                   fc_repouso_bpm=137, versao_leitura="recuperacao@1", importado_em=HOJE))
    session.commit()
    assert _rascunho(client, m).status_code == 200
    ((sistema, usuario),) = prov["falso"].pedidos
    fatos = json.loads(usuario)["fatos"]
    assert "OBSERVACAO-SINTETICA-823" not in usuario
    assert fatos["checkins"]["atalhos"] == {"dor": 1}
    # #895: a recuperacao vai ao pedido, de lista fechada (a semana tem 7 noites, 7 a 13/12; o normal tem 1 so: `aprendendo`, sem normal)
    assert fatos["recuperacao"] == {"estado": "ok", "medidas": [
        {"medida": "sono", "estado": "aprendendo", "n": 7, "total": 7, "valor_texto": "7 h 30 min"},
        {"medida": "vfc", "estado": "aprendendo", "n": 7, "total": 7, "valor_texto": "73 ms"},
        {"medida": "fc_repouso", "estado": "aprendendo", "n": 7, "total": 7, "valor_texto": "137 bpm"}]}
    assert not re.search(r"27\d{3}|73[.,]37|sono_s|vfc_ms|fc_repouso_bpm|mediana|desvio|\"z\"|noite", usuario, re.I)  # nenhum valor cru, noite nem estatistica
    assert not re.search(r"\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}(?!\d)|\d{1,2}/\d{2}/\d{2,4}", usuario)  # nenhuma data (o "5:44/km" nao e data)
    assert not re.search(r"Ana|Modelo|Carlos|atleta|atividade|professor", usuario)


# ------------------------------------------------------------------ tetos
def _pacote_de_periodo(tamanho):
    p = {"versao": "fatos_periodo@1", "enchimento": ""}
    base = len(json.dumps(p, ensure_ascii=False, separators=(",", ":")))
    p["enchimento"] = "x" * (tamanho - base)
    return p


def test_pior_caso_do_periodo_fecha_em_14000_e_corta_no_fim_da_frase():
    exemplos = [rascunho.Exemplo(["semana", "quinzena"][n % 2], None, None, rascunho.cortar_exemplo("Frase curta. " * 54)) for n in range(10)]  # 700+ antes do corte
    assert all(e.texto.endswith(".") and len(e.texto) <= 500 for e in exemplos)
    p = rascunho.montar_pedido(_pacote_de_periodo(3500), exemplos, motivos=("numero_fora_do_pacote",) * 20)
    assert p is not None and len(p.exemplos) == 10 and len(p.sistema) + len(p.usuario) <= lim.PEDIDO_MAX_CARACTERES


def test_acima_de_14000_saem_os_mais_antigos_um_a_um_no_periodo():
    exemplos = [rascunho.Exemplo("quinzena", None, None, f"{n:02d}" + '"' * 497) for n in range(10)]  # as aspas dobram no JSON
    p = rascunho.montar_pedido(_pacote_de_periodo(3500), exemplos)
    n = len(p.exemplos)
    assert 0 < n < 10 and len(p.sistema) + len(p.usuario) <= lim.PEDIDO_MAX_CARACTERES
    assert list(p.exemplos) == [e.texto for e in exemplos[-n:]]
    assert len(p.sistema) + len(p.usuario) + len(json.dumps(exemplos[-n - 1].item(), ensure_ascii=False, separators=(",", ":"))) + 1 > lim.PEDIDO_MAX_CARACTERES


def test_pacote_de_periodo_acima_de_3500_nao_vai_ao_provedor(client, session, m, prov, monkeypatch):
    monkeypatch.setattr(rascunho, "fatos_do_periodo", lambda *a, **k: _pacote_de_periodo(3501))
    r = _rascunho(client, m)
    assert r.status_code == 200 and r.json()["texto"] is None and r.json()["motivo"] == "pedido_grande_demais"
    assert prov["falso"].pedidos == [] and session.scalar(select(func.count()).select_from(UsoIa)) == 0


def test_o_pedido_da_rota_com_dez_exemplos_longos_fecha_em_14000(client, session, m, prov):
    for n in range(12):
        _texto(session, m, "bia", ("Exemplo longo de professor sobre a semana. " * 30)[:900], "quinzena" if n % 2 else "semana",
               (date(2026, 9, 21) + timedelta(weeks=n)).isoformat(), dias_atras=40 - n)
    assert _rascunho(client, m).status_code == 200
    ((sistema, usuario),) = prov["falso"].pedidos
    assert len(_exemplos(prov)) == 10 and len(sistema) + len(usuario) <= lim.PEDIDO_MAX_CARACTERES
    assert all(len(e["texto"]) <= 500 for e in _exemplos(prov))


# ------------------------------------------------------------------ checagens e nova tentativa
def test_rascunho_com_ctl_e_poucos_dias_reprova(client, session, m, prov):
    ctl = "A forma ficou em CTL 12,3 no domingo.\nForam 47 min de corrida."
    assert fatos_do_periodo(session, m["ana"], "semana", date.fromisoformat(SEMANA))["forma"]["estado"] in ("poucos_dias", "sem_serie")
    assert not ck.checar_texto(fatos_do_periodo(session, m["ana"], "semana", date.fromisoformat(SEMANA)), ctl).aprovado
    prov["falso"] = Roteiro(ctl, ctl)
    r = _rascunho(client, m)
    assert r.status_code == 200 and r.json()["texto"] is None and r.json()["motivo"] == "texto_reprovado"
    assert r.json()["mensagem"] == "Não foi possível gerar o rascunho agora. Escreva o seu texto."
    assert len(prov["falso"].pedidos) == 2 and "CTL 12,3" not in r.text  # o texto reprovado nao sai


def test_uma_nova_tentativa_so_com_os_codigos(client, session, m, prov):
    prov["falso"] = Roteiro(RUIM, BOA)
    r = _rascunho(client, m, "quinzena", QUINZENA)
    assert r.json()["texto"] == BOA
    primeiro, segundo = (json.loads(u) for _, u in prov["falso"].pedidos)
    assert "reprovado_antes_por" not in primeiro and segundo["reprovado_antes_por"]
    assert all(c in ck.MOTIVOS for c in segundo["reprovado_antes_por"])
    assert "MARCADOR-REPROVADO-823" not in prov["falso"].pedidos[1][1]
    assert session.scalar(select(func.count()).select_from(UsoIa)) == 1  # um uso por toque, mesmo com duas chamadas


def test_o_teto_do_periodo_e_1000_e_nao_700(client, m, prov):
    longa = "Foi 1 treino na semana.\n" + "A carga pela PSE não foi calculada.\n" * 20  # acima de 700 e abaixo de 1.000
    longa = longa.strip()
    assert 700 < len(longa) <= 1000
    prov["falso"] = Roteiro(longa)
    assert _rascunho(client, m).json()["texto"] == longa


def test_texto_com_markdown_ou_acima_de_1000_reprova(client, m, prov):
    prov["falso"] = Roteiro("**Foi 1 treino.**", "x " * 600)
    r = _rascunho(client, m)
    assert r.json()["motivo"] == "texto_reprovado" and len(prov["falso"].pedidos) == 2


def test_provedor_com_erro_nao_grava_nem_devolve_texto(client, session, m, prov):
    prov["falso"] = Roteiro(ErroProvedor())
    r = _rascunho(client, m)
    assert r.status_code == 200 and r.json()["texto"] is None and r.json()["motivo"] == "provedor_erro"
    assert session.scalars(select(FeedbackProfessor)).all() == []


# ------------------------------------------------------------------ erros
@pytest.mark.parametrize("escopo,inicio", [
    ("semana", "2026-12-14"),  # em curso
    ("semana", "2026-12-08"),  # nao e segunda
    ("semana", SEMANA_FORA),  # fora das 12 semanas
    ("quinzena", QUINZENA_FORA),  # a primeira semana fora
    ("quinzena", "2026-12-07"),  # a segunda semana em curso
    ("quinzena", "2026-12-01"),
], ids=["em_curso", "nao_e_segunda", "semana_fora", "quinzena_fora", "quinzena_em_curso", "quinzena_nao_segunda"])
def test_periodo_invalido(client, session, m, prov, escopo, inicio):
    r = _rascunho(client, m, escopo, inicio)
    assert r.status_code == 422 and r.json()["detail"][0]["type"] == "periodo_invalido" and r.headers["cache-control"] == "no-store", r.text
    assert inicio not in r.text and prov["falso"].pedidos == [] and session.scalar(select(func.count()).select_from(UsoIa)) == 0


def test_fora_da_janela_nao_abre_nem_com_texto_do_professor(client, session, m, prov):
    _texto(session, m, "ana", "Texto antigo.", "semana", SEMANA_FORA)
    assert _rascunho(client, m, "semana", SEMANA_FORA).json()["detail"][0]["type"] == "periodo_invalido"
    assert prov["falso"].pedidos == []


@pytest.mark.parametrize("escopo,inicio", [("semana", SEMANA_VAZIA), ("quinzena", "2026-10-26")])
def test_periodo_sem_treino(client, session, m, prov, escopo, inicio):
    r = _rascunho(client, m, escopo, inicio)
    assert r.status_code == 422 and r.json()["detail"][0]["type"] == "periodo_sem_treino" and r.headers["cache-control"] == "no-store", r.text
    assert prov["falso"].pedidos == [] and session.scalar(select(func.count()).select_from(UsoIa)) == 0


def test_treino_de_outro_aluno_nao_conta_para_o_periodo(client, m, prov):
    # a Bia treinou em 09/12 e a Ana tambem (08/12); a Cora so em 10/12. Uma semana sem treino DELA e vazia mesmo que outros tenham treinado
    assert _rascunho(client, m, "semana", SEMANA_VAZIA, "bia").json()["detail"][0]["type"] == "periodo_sem_treino"


@pytest.mark.parametrize("alvo", [
    {"escopo": "semana"}, {"escopo": "quinzena"}, {"escopo": "semana", "periodo_inicio": SEMANA, "atividade_id": 1},
    {"escopo": "treino", "periodo_inicio": SEMANA}, {"escopo": "treino", "atividade_id": 1, "periodo_inicio": SEMANA},
], ids=["semana_sem_data", "quinzena_sem_data", "misturado", "treino_com_data", "treino_misturado"])
def test_alvo_invalido(client, m, prov, alvo):
    r = client.post(f"/professores/{m['carlos']}/alunos/{m['ana']}/feedbacks/rascunho", json=alvo, headers=_h(client))
    assert r.status_code == 422 and r.json()["detail"][0]["type"] == "alvo_invalido", r.text
    assert prov["falso"].pedidos == []


@pytest.mark.parametrize("mudanca", ["outro_professor", "sem_consentimento", "revogado", "termo_antigo", "sem_vinculo"])
def test_aluno_invisivel_e_o_404_uniforme(client, session, m, prov, mudanca):
    prof = "carlos"
    v = _vinculo(session, m, "ana")
    if mudanca == "outro_professor":
        session.delete(session.get(VinculoProfessorAtleta, (m["dora"], m["ana"])))
        prof = "dora"
    elif mudanca == "sem_consentimento":
        v.consentimento_em = v.termo_versao = None
    elif mudanca == "revogado":
        v.consentimento_revogado_em = HOJE
    elif mudanca == "termo_antigo":
        v.termo_versao = "termo@0"
    else:
        session.delete(v)
    session.commit()
    for escopo, inicio in (("semana", SEMANA), ("quinzena", QUINZENA)):
        r = _rascunho(client, m, escopo, inicio, prof=prof)
        assert r.status_code == 404 and r.json()["detail"][0]["type"] == "atleta_nao_encontrado", r.text
    assert prov["falso"].pedidos == []


def test_atleta_nao_gera_rascunho_de_periodo(client, m):
    r = client.post(f"/professores/{m['carlos']}/alunos/{m['ana']}/feedbacks/rascunho", json={"escopo": "semana", "periodo_inicio": SEMANA},
                    headers=_h(client, "ana"))
    assert r.status_code == 404
    assert client.post(f"/professores/{m['carlos']}/alunos/{m['ana']}/feedbacks/rascunho", json={"escopo": "semana", "periodo_inicio": SEMANA}).status_code == 401


def test_conexao_desfeita_durante_a_chamada_descarta(client, session, m, prov):
    prov["falso"].antes = lambda: (conexoes_vivas.desfazer(session, m["ana"], m["carlos"], "atleta", HOJE), session.commit())
    r = _rascunho(client, m)
    assert r.status_code == 404 and r.json()["detail"][0]["type"] == "atleta_nao_encontrado" and BOA not in r.text


# ------------------------------------------------------------------ 429: o mesmo contador do treino
def test_429_na_11a_com_o_mesmo_contador_do_treino(client, session, m, prov):
    conta_id = session.scalar(select(Conta.id).where(Conta.professor_id == m["carlos"]))
    for n in range(5):  # cinco usos que podiam ser de rascunhos de treino
        session.add(UsoIa(conta_id=conta_id, tipo="rascunho", ocorrida_em=HOJE - timedelta(minutes=50 - n)))
    session.commit()
    for _ in range(5):
        assert _rascunho(client, m).status_code == 200
    n_pedidos = len(prov["falso"].pedidos)
    r = _rascunho(client, m, "quinzena", QUINZENA)
    assert r.status_code == 429 and len(prov["falso"].pedidos) == n_pedidos
    corpo = r.json()
    assert corpo["detail"] == "Você pediu 10 rascunhos na última hora." and r.headers["retry-after"] == str(corpo["espere_s"])
    assert 0 < corpo["espere_s"] <= 3600 and corpo["espere_texto"].startswith("Tente de novo em ")
    # o de treino tambem para: e o mesmo contador
    r2 = client.post(f"/professores/{m['carlos']}/alunos/{m['ana']}/feedbacks/rascunho", json={"escopo": "treino", "atividade_id": m["ativ_ana"]}, headers=_h(client))
    assert r2.status_code == 429


def test_periodo_invalido_e_sem_treino_nao_gastam_o_contador(client, session, m):
    for _ in range(12):
        assert _rascunho(client, m, "semana", SEMANA_VAZIA).status_code == 422
    assert _rascunho(client, m).status_code == 200


# ------------------------------------------------------------------ nada em log
@pytest.mark.parametrize("respostas", [
    ("MARCADOR-RESPOSTA-823 foi 1 treino.",), (RUIM, RUIM), (RuntimeError("MARCADOR-EXCECAO-823"),),
], ids=["sucesso", "reprovacao", "erro"])
def test_nada_do_texto_em_log_nem_na_saida(client, session, m, prov, caplog, capsys, respostas):
    caplog.set_level(logging.DEBUG)
    _texto(session, m, "bia", "MARCADOR-EXEMPLO-823 texto do professor.", "quinzena", "2026-11-09")
    prov["falso"] = Roteiro(*respostas)
    r = _rascunho(client, m)
    assert r.status_code == 200
    saida = capsys.readouterr()
    tudo = caplog.text + saida.out + saida.err + " ".join(x.getMessage() for x in caplog.records)
    for marcador in ("MARCADOR-EXEMPLO-823", "MARCADOR-RESPOSTA-823", "MARCADOR-REPROVADO-823", "MARCADOR-EXCECAO-823", "Ana Modelo", "Bia Modelo",
                     "fatos_periodo", "periodo_inicio"):
        assert marcador not in tudo, marcador
    assert any(x.name == "app.rotas.feedback_professor" and x.getMessage().startswith("rascunho: conta=") for x in caplog.records)


def test_erro_inesperado_nao_repete_nada(client, m, caplog, monkeypatch):
    def estoura(*a, **k):
        raise RuntimeError("MARCADOR-EXCECAO-823")

    monkeypatch.setattr(rascunho, "gerar_rascunho_de_periodo", estoura)
    caplog.set_level(logging.DEBUG)
    r = _rascunho(client, m)
    assert r.status_code == 500 and r.headers["cache-control"] == "no-store"
    assert "MARCADOR-EXCECAO-823" not in r.text + caplog.text
