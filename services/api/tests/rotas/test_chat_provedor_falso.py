"""A API responde ao chat so com `LLM_PROVIDER=falso` (issue #648). Sessao de verdade, sem rede, dado sintetico."""

from datetime import datetime, timedelta, timezone

import pytest
from app.config import Settings
from app.db.models import Assessoria, Atividade, Atleta
from app.db.session import get_session
from app.llm.camada import criar_redator
from app.main import criar_app
from app.rotas.chat import get_redator
from app.servicos import conta as svc
from fastapi.testclient import TestClient

SENHA = "senha-de-teste-123"
AGORA = datetime.now(timezone.utc)


@pytest.fixture
def client(session):
    a = criar_app("http://localhost:8081")
    a.dependency_overrides[get_session] = lambda: session
    a.dependency_overrides[get_redator] = lambda: criar_redator(Settings(_env_file=None, llm_provider="falso"), sem_pausa=True)
    return TestClient(a, raise_server_exceptions=False)


def test_a_api_responde_ao_chat_so_com_o_env(client, session):
    ass = Assessoria(nome="Assessoria Teste")
    session.add(ass)
    session.flush()
    ana = Atleta(nome="Ana Teste", assessoria_id=ass.id)
    session.add(ana)
    session.flush()
    inicio = (AGORA - timedelta(days=2)).replace(hour=12, minute=0, second=0, microsecond=0)
    session.add(Atividade(atleta_id=ana.id, fonte="t", fonte_id="1", modalidade="corrida", inicio=inicio, fuso_min=-180, duracao_s=2820.0,
                          distancia_m=8200.0, fc_media=146.0, tipo_treino="leve"))
    svc.criar_conta(session, "ana@exemplo.com", SENHA, atleta_id=ana.id)
    session.commit()
    tok = client.post("/sessao", json={"email": "ana@exemplo.com", "senha": SENHA}).json()["token"]
    r = client.post(f"/atletas/{ana.id}/conversas", json={"pergunta": "Como foi meu último treino?"}, headers={"Authorization": f"Bearer {tok}"})
    assert r.status_code == 201, r.text
    m = r.json()["mensagens"][0]
    assert m["estado"] == "respondida" and m["texto"].startswith("Seu treino mais recente foi em ") and "8,20 km" in m["texto"]
