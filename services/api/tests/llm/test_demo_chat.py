"""Provedor falso do `.env` respondendo ao chat (issue #648): `LLM_PROVIDER=falso` sem roteiro. Sem rede, dado sintetico."""

import json

import pytest
from app.config import Settings
from app.llm.camada import ErroProvedor, ProvedorFalso, criar_redator

def _tool(resultado):
    return {"role": "tool", "tool_call_id": "demo-1", "content": json.dumps(resultado)}

def test_primeira_volta_chama_uma_ferramenta_de_consulta():
    r = ProvedorFalso(demo_chat=True).conversar([{"role": "user", "content": "oi"}], [], 5)
    assert [(c.nome, c.argumentos) for c in r.chamadas] == [("listar_atividades", {"periodo": "ultimos_28_dias", "limite": 3})]

def test_segunda_volta_so_cita_o_texto_do_resultado():
    res = {"estado": "ok", "total": 3, "atividades": [{"data_texto": "26/11", "modalidade": "corrida", "distancia_texto": "8,2 km",
                                                        "duracao_texto": "46 min", "pace_texto": "5:37/km"}]}
    t = ProvedorFalso(demo_chat=True).conversar([{"role": "user", "content": "oi"}, _tool(res)], [], 5).texto
    assert t == "Seu treino mais recente foi em 26/11: corrida, 8,2 km em 46 min, pace de 5:37/km.\nNo período, 3 treinos."
    res["total"], res["atividades"][0]["pace_texto"] = 1, None
    assert ProvedorFalso(demo_chat=True).conversar([_tool(res)], [], 5).texto.endswith("No período, 1 treino.")

def test_sem_treino_e_resultado_malformado():
    p = ProvedorFalso(demo_chat=True)
    assert p.conversar([_tool({"estado": "sem_dados", "total": 0, "atividades": []})], [], 5).texto == "Não encontrei treinos nos últimos 28 dias."
    assert "Não encontrei" in p.conversar([{"role": "tool", "content": "{nao e json"}], [], 5).texto

def test_sem_o_modo_o_comportamento_dos_testes_nao_muda():
    with pytest.raises(ErroProvedor):
        ProvedorFalso().conversar([], [], 5)
    assert ProvedorFalso(roteiro=["ok"], demo_chat=True).conversar([], [], 5).texto == "ok"  # roteiro vence o modo

def test_so_o_env_liga_o_modo():
    assert criar_redator(Settings(_env_file=None, llm_provider="falso"))._provedor.demo_chat is True
    assert criar_redator(Settings(_env_file=None)).configurado is False
