"""QA da Meta 21 (#936, P9): o limite |z| exato visto pela API, pela caixa do dia, pelos pacotes de feedback e de periodo, e o que a troca
de versao da linha de base NAO faz com o que ja estava gravado. Sem Groq, sem rede, sem data fixa (as datas saem do dia em que se roda).

Roda no SQLite em memoria e, com `TEST_DATABASE_URL` (um Postgres vazio e proprio, `127.0.0.1`, nunca a 5433), no Postgres. Dado 100% sintetico.

Contas feitas a mao. Linha de base: 10 corridas leves com FC media 150 bpm (MAD 0, piso absoluto 4 bpm) -> desvio 4; FC 160 e z = +2,5
exato e FC 140 e z = -2,5 exato. Recuperacao: normal de 28 noites com a mesma VFC de 48 ms (piso 5% = 2,4000000000000004) -> VFC 52,8 e
z = 2,0 na conta exata (1,9999999999999984 em ponto flutuante: o caso do #917/#920); sono de 28.800 s (piso 1.440) -> 31.680 s e z = 2,0 exato.
NAO COBRE: o app, o professor na tela, o texto de um modelo (nenhum e chamado), as noites de varias medidas ao mesmo tempo.
"""

import os
from datetime import UTC, date, datetime, time, timedelta

import pytest
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from app.db.base import Base
from app.db.models import Assessoria, Atividade, Atleta, CheckinTreino, FeedbackTreino, Professor, VinculoProfessorAtleta
from app.db.session import get_session
from app.explicacao import fatos_periodo as fp  # noqa: F401  (o pacote de periodo sai de `fatos_periodo_banco`)
from app.main import criar_app
from app.metricas import linha_base as lb
from app.servicos import feedback as svc_feedback
from app.servicos import feedback_fatos
from app.servicos import recuperacao_banco as rb
from app.servicos import fatos_periodo_banco as fpb
from app.servicos import feedback_leitura as fl
from app.servicos import professor as svc_prof
from app.servicos.consentimento import TERMO_VIGENTE
from fastapi.testclient import TestClient
from tests.acesso_de_teste import sem_login
from tests.noites_de_teste import gravar

AGORA = datetime.now(UTC).replace(microsecond=0)
HOJE = AGORA.date()
SEGUNDA_PASSADA = HOJE - timedelta(days=HOJE.weekday() + 7)  # a semana anterior, ja fechada
DENTRO, FORA = "dentro", "fora"

# d = quanto o |z| fica ABAIXO do limite (z = limite - d). Folga da regra: 1e-9.
D_EXATO, D_DENTRO_DA_FOLGA, D_FORA_DA_FOLGA, D_LONGE = 0.0, 0.9e-9, 1.1e-9, 1e-6
CASOS_LIMITE = [
    (+1, D_EXATO, FORA), (-1, D_EXATO, FORA),
    (+1, D_DENTRO_DA_FOLGA, FORA), (-1, D_DENTRO_DA_FOLGA, FORA),
    (+1, D_FORA_DA_FOLGA, DENTRO), (-1, D_FORA_DA_FOLGA, DENTRO),
    (+1, D_LONGE, DENTRO), (-1, D_LONGE, DENTRO),
]
ID_CASO = [f"{'+' if s > 0 else '-'}2.5-{d:g}" for s, d, _ in CASOS_LIMITE]


def _atividade(session, atleta_id, quando, fc, n, tipo="leve"):
    a = Atividade(atleta_id=atleta_id, fonte="qa21", fonte_id=f"{atleta_id}-{n}", modalidade="corrida", inicio=quando, fuso_min=0,
                  duracao_s=2700.0, distancia_m=8000.0, fc_media=fc, tipo_treino=tipo, tipo_origem="professor", tipo_confirmado=True)
    session.add(a)
    session.flush()
    return a


def _fc_do_caso(sinal, d):
    return 150 + sinal * (2.5 - d) * 4.0


def _mundo_linha_base(session, quando, fc_alvo, com_professor=False):
    """Atleta com 10 leves de FC 150 nos 70 dias antes de `quando` e o treino alvo em `quando` com `fc_alvo`."""
    session.add(Assessoria(id=1, nome="Assessoria QA"))
    session.add(Professor(id=1, assessoria_id=1, nome="Professor QA"))
    atleta = Atleta(id=1, assessoria_id=1, nome="Atleta QA")
    session.add(atleta)
    session.flush()
    if com_professor:
        session.add(VinculoProfessorAtleta(professor_id=1, atleta_id=1, consentimento_em=AGORA - timedelta(days=30), termo_versao=TERMO_VIGENTE))
    for i in range(10):
        _atividade(session, 1, quando - timedelta(days=7 + 6 * i), 150.0, i)
    alvo = _atividade(session, 1, quando, fc_alvo, 99)
    session.commit()
    return atleta, alvo


@pytest.fixture
def engine():
    """As rotas sincronas rodam em outra thread: o SQLite em memoria precisa de conexao unica compartilhada (como `tests/rotas/conftest.py`)."""
    url = os.environ.get("TEST_DATABASE_URL", "sqlite://")
    if url.startswith("sqlite"):
        eng = create_engine(url, connect_args={"check_same_thread": False}, poolclass=StaticPool)
    else:
        eng = create_engine(url)
    Base.metadata.drop_all(eng)
    Base.metadata.create_all(eng)
    yield eng
    Base.metadata.drop_all(eng)
    eng.dispose()


@pytest.fixture
def client(session, monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "professor_id", 1)
    app = sem_login(criar_app("http://localhost:8081"))
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[svc_prof.agora_utc] = lambda: AGORA
    return TestClient(app, raise_server_exceptions=True)


def _fc(metricas):
    return next(m for m in metricas if m["chave"] == "fc_media")


# ---------------------------------------------------------------------------------------------------------------- linha_base@4 = 2,5
@pytest.mark.parametrize("sinal,d,esperado", CASOS_LIMITE, ids=ID_CASO)
def test_api_da_atividade_mostra_o_limite_2_5_exato(session, client, sinal, d, esperado):
    atleta, alvo = _mundo_linha_base(session, AGORA - timedelta(days=1), _fc_do_caso(sinal, d))
    j = client.get(f"/atletas/{atleta.id}/atividades/{alvo.id}").json()
    assert j["linha_base"]["versao"] == "linha_base@4"
    m = _fc(j["linha_base"]["metricas"])
    assert m["estado"] == esperado, m
    assert abs(m["z"]) == pytest.approx(2.5 - d, abs=1e-6)
    assert m["n"] == 10


@pytest.mark.parametrize("sinal,d,esperado", CASOS_LIMITE, ids=ID_CASO)
def test_caixa_do_dia_mostra_o_fora_do_normal_so_no_limite(session, client, sinal, d, esperado):
    _mundo_linha_base(session, AGORA - timedelta(days=1), _fc_do_caso(sinal, d), com_professor=True)
    j = client.get("/professores/1/caixa-do-dia").json()
    assert j["versao"] == "atencao@4"
    motivos = [m for al in j["alunos"] for t in al["treinos"] for m in t["motivos"] if m["codigo"] == "fora_do_normal"]
    if esperado == FORA:
        assert len(motivos) == 1
        assert ("FC média acima do habitual" if sinal > 0 else "FC média abaixo do habitual") in motivos[0]["texto"]
    else:
        assert motivos == []  # logo abaixo do limite: o aluno fica "sem motivo" (ou so com outro motivo, nao este)


@pytest.mark.parametrize("sinal,d,esperado", CASOS_LIMITE, ids=ID_CASO)
def test_pacote_do_feedback_de_treino_traz_o_estado_do_limite(session, sinal, d, esperado):
    atleta, alvo = _mundo_linha_base(session, AGORA - timedelta(days=1), _fc_do_caso(sinal, d))
    pacote = feedback_fatos.fatos_da_atividade(session, alvo, None)
    assert pacote["linha_base"]["versao"] == "linha_base@4"
    assert _fc(pacote["linha_base"]["metricas"])["estado"] == esperado


@pytest.mark.parametrize("sinal,d,esperado", CASOS_LIMITE, ids=ID_CASO)
def test_pacote_de_periodo_conta_o_treino_fora_no_normal(session, sinal, d, esperado):
    """O resumo da semana conta os treinos leves `fora`/`dentro` pela linha de base de cada um (so a FC varia; o pace e igual em todos; a contagem e por metrica)."""
    _mundo_linha_base(session, datetime.combine(SEGUNDA_PASSADA + timedelta(days=2), time(10, 0), tzinfo=UTC), _fc_do_caso(sinal, d))
    pacote = fpb.fatos_do_periodo(session, 1, "semana", SEGUNDA_PASSADA)
    leve = next(x for x in pacote["normal"] if x["tipo"] == "leve")
    # o bloco `normal` conta por METRICA do treino alvo (1 treino): o pace (igual ao historico) e sempre `dentro`; a FC e o que varia
    assert (leve["fora"], leve["dentro"]) == ((1, 1) if esperado == FORA else (0, 2))
    assert (len(leve["fora_textos"]) == 1) == (esperado == FORA)


# ---------------------------------------------------------------------------------------------------------------- recuperacao@2 = 2,0
def _noites_do_normal(session, ate_vespera, **medidas):
    for i in range(1, 29):
        gravar(session, 1, ate_vespera - timedelta(days=i - 1), **medidas)


CASOS_RECUP = [
    (+1, D_EXATO, "acima"), (-1, D_EXATO, "abaixo"),
    (+1, D_DENTRO_DA_FOLGA, "acima"), (-1, D_DENTRO_DA_FOLGA, "abaixo"),
    (+1, D_FORA_DA_FOLGA, "dentro"), (-1, D_FORA_DA_FOLGA, "dentro"),
    (+1, D_LONGE, "dentro"), (-1, D_LONGE, "dentro"),
]
ID_RECUP = [f"{'+' if s > 0 else '-'}2.0-{d:g}" for s, d, _ in CASOS_RECUP]


def _vfc_do_caso(sinal, d):
    return 48.0 + sinal * (2.0 - d) * 2.4000000000000004


@pytest.mark.parametrize("sinal,d,esperado", CASOS_RECUP, ids=ID_RECUP)
def test_pacote_do_feedback_de_treino_traz_a_recuperacao_do_dia_no_limite_2_0(session, sinal, d, esperado):
    quando = datetime.combine(HOJE - timedelta(days=1), time(10, 0), tzinfo=UTC)
    _, alvo = _mundo_linha_base(session, quando, 150.0)
    dia = quando.date()
    _noites_do_normal(session, dia - timedelta(days=1), vfc=48.0)
    gravar(session, 1, dia, vfc=_vfc_do_caso(sinal, d))
    rec = feedback_fatos.fatos_da_atividade(session, alvo, None)["recuperacao"]
    assert rec["versao"] == "recuperacao@2" and rec["estado"] == "ok"
    assert next(m for m in rec["medidas"] if m["chave"] == "vfc")["estado"] == esperado


@pytest.mark.parametrize("sinal,d,esperado", CASOS_RECUP, ids=ID_RECUP)
def test_pacote_de_periodo_traz_a_recuperacao_no_limite_2_0(session, sinal, d, esperado):
    _mundo_linha_base(session, datetime.combine(SEGUNDA_PASSADA + timedelta(days=2), time(10, 0), tzinfo=UTC), 150.0)
    _noites_do_normal(session, SEGUNDA_PASSADA - timedelta(days=1), vfc=48.0)
    for i in range(7):
        gravar(session, 1, SEGUNDA_PASSADA + timedelta(days=i), vfc=_vfc_do_caso(sinal, d))
    rec = fpb.fatos_do_periodo(session, 1, "semana", SEGUNDA_PASSADA)["recuperacao"]
    vfc = next(m for m in rec["medidas"] if m["medida"] == "vfc")
    assert vfc["estado"] == esperado and vfc["n"] == 7 and vfc["total"] == 7


@pytest.mark.parametrize("sono_s,esperado", [(31680, "acima"), (31679, "dentro"), (25920, "abaixo"), (25921, "dentro")])
def test_o_sono_exato_em_2_0_com_numeros_inteiros(session, sono_s, esperado):
    """Sono de 28.800 s no normal (piso 1.440): 31.680 s e z = 2,0 exato (`acima`); 31.679 s fica `dentro`; 25.920 s e `abaixo`, 25.921 s `dentro`."""
    quando = datetime.combine(HOJE - timedelta(days=1), time(10, 0), tzinfo=UTC)
    _, alvo = _mundo_linha_base(session, quando, 150.0)
    dia = quando.date()
    for i in range(1, 29):
        rb.gravar_noite(session, 1, dia - timedelta(days=i), 28800, None, None, "recuperacao_leitura@1", AGORA)
    rb.gravar_noite(session, 1, dia, sono_s, None, None, "recuperacao_leitura@1", AGORA)
    session.commit()
    rec = feedback_fatos.fatos_da_atividade(session, alvo, None)["recuperacao"]
    assert next(m for m in rec["medidas"] if m["chave"] == "sono")["estado"] == esperado


# ---------------------------------------------------------------------------------------------------------------- versao x gravado (#930)
def test_trocar_a_versao_da_linha_de_base_nao_marca_desatualizado_o_feedback_de_treino(session, monkeypatch):
    """Exceção do mapa #930: o `desatualizado` do feedback de treino olha `versao_fatos`, check-in, noite, clima, tipo e transicao; a versao da linha
    de base NAO entra. Um texto gravado com o pacote da `linha_base@3` (em que a FC no 2,5 exato podia ser `dentro`) segue `pronto` com a `@4`,
    mesmo quando o estado da metrica mudou entre as duas."""
    quando = AGORA - timedelta(days=1)
    atleta, alvo = _mundo_linha_base(session, quando, 160.0)
    c = CheckinTreino(atividade_id=alvo.id, pse=4, sensacao=4, nada_a_relatar=True, versao="checkin@1", registrado_em=AGORA, atualizado_em=AGORA)
    session.add(c)
    session.commit()
    session.add(FeedbackTreino(atividade_id=alvo.id, checkin_id=c.id, estado="pronto", motivo=None, texto="Texto sintetico.",
                               versao_fatos=fl.VERSAO_FATOS, versao_prompt="feedback_prompt@10", versao_checagens="checagens_feedback@9",
                               provedor="falso", modelo="falso", tentativas=1, checkin_atualizado_em=c.atualizado_em, tentado_em=AGORA))
    session.commit()
    session.refresh(alvo)
    antes = fl.feedback_da_atividade(alvo, alvo.checkin, True)
    assert antes.estado == "pronto"
    # simula o estado da @3 para a mesma atividade (parametros sem a folga) e o da @4: o pacote muda de versao, o feedback gravado nao
    original = lb.linha_base
    monkeypatch.setattr("app.servicos.linha_base_leitura.lb.linha_base", lambda s, h, p=lb.PARAMETROS_V3: original(s, h, p))
    pacote_v3 = feedback_fatos.fatos_da_atividade(session, alvo, c)
    monkeypatch.undo()
    pacote_v4 = feedback_fatos.fatos_da_atividade(session, alvo, c)
    assert pacote_v3["linha_base"]["versao"] == "linha_base@3" and pacote_v4["linha_base"]["versao"] == "linha_base@4"
    assert pacote_v3["versao"] == pacote_v4["versao"] == fl.VERSAO_FATOS  # o pacote nao sobe (decisao registrada no mapa da #930)
    depois = fl.feedback_da_atividade(alvo, alvo.checkin, True)
    assert depois.estado == "pronto" and depois.texto == "Texto sintetico."
    assert svc_feedback.motivos_desatualizado(alvo.checkin.feedback, alvo.checkin, fl.VERSAO_FATOS) == frozenset()


def test_o_estado_exato_do_2_5_igual_nas_duas_versoes_para_a_fc(session):
    """Controle: com FC 160 sobre normal 150/4 o z e 2,5 exato e `fora` nas duas versoes (a diferenca da @3 e so no ponto flutuante, ver #920)."""
    _, alvo = _mundo_linha_base(session, AGORA - timedelta(days=1), 160.0)
    from app.servicos.linha_base_leitura import _treino
    historico = [_treino(a) for a in session.query(Atividade).filter(Atividade.id != alvo.id)]
    for p in (lb.PARAMETROS_V3, lb.PADRAO):
        r = lb.linha_base(_treino(alvo), historico, p)
        assert next(m for m in r.metricas if m.chave == "fc_media").estado == "fora"

