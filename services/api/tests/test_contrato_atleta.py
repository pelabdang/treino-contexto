"""Contrato das rotas de período do ATLETA contra o adendo 25 da ADR 0004 (#825, fecha a #756; o irmão de `test_contrato_professor.py`, #833).

Confere o OpenAPI de `app.main` (não o dado): rota, método, `operationId`, parâmetros, corpo, campos das respostas e erros.
Rotas: `GET /atletas/{id}/resumos` (`itens`, `resumo_novo`), `GET` de um período (resumo do professor e "da IA" nos quatro estados), `PUT .../visto`
(204) e o `POST /atletas/{id}/feedback-ia` com alvo de treino, semana ou quinzena.

Para estender: acrescente entradas em `ROTAS` e os esquemas novos em `ESQUEMAS`; os testes percorrem as tabelas e não mudam. O comportamento de cada
erro tem teste de rota (`tests/rotas/test_resumos_atleta.py` e `test_feedback_ia_periodo_rota.py`); aqui se confere que o contrato o declara.
"""

import pytest
from app.main import criar_app

RESUMOS = "/atletas/{atleta_id}/resumos"
UM = RESUMOS + "/{escopo}/{periodo_inicio}"
VISTO = UM + "/visto"
IA = "/atletas/{atleta_id}/feedback-ia"
SO_ATLETA = {"atleta_id"}
COM_PERIODO = {"atleta_id", "escopo", "periodo_inicio"}

# (método, caminho) -> operationId, parâmetros de caminho, corpo, respostas e códigos que o `404`/`422` declaram
ROTAS = {
    ("get", RESUMOS): dict(
        operation_id="resumosDoAtleta", caminho=SO_ATLETA, corpo=None, respostas={"200": "ResumosOut", "404": "Erro", "422": "HTTPValidationError"},
        codigos_404=[], codigos_422=[]),
    ("get", UM): dict(
        operation_id="resumoDoPeriodo", caminho=COM_PERIODO, corpo=None,
        respostas={"200": "ResumoDoPeriodoOut", "404": "Erro", "422": "HTTPValidationError"}, codigos_404=["resumo_nao_encontrado"], codigos_422=[]),
    ("put", VISTO): dict(
        operation_id="marcarResumoVisto", caminho=COM_PERIODO, corpo=None,
        respostas={"204": None, "404": "Erro", "422": "HTTPValidationError"}, codigos_404=["resumo_nao_encontrado"], codigos_422=[]),
    ("post", IA): dict(
        operation_id="gerarFeedbackIa", caminho=SO_ATLETA, corpo="PedidoFeedbackIaIn",
        respostas={"200": "FeedbackIaOut", "404": "Erro", "422": None, "429": "MuitosPedidosOut"}, codigos_404=[],
        codigos_422=["alvo_invalido", "atividade_sem_feedback_ia", "periodo_invalido", "periodo_sem_treino"]),
}

# esquema -> (campos, obrigatórios). Os campos são os do adendo 25 ("Resumos do atleta", "Dois objetos", "Botão da IA", "Erros").
ESQUEMAS = {
    "ResumosOut": (["resumo_novo", "itens"], ["resumo_novo", "itens"]),
    "ResumoItemOut": (["escopo", "periodo_inicio", "periodo_texto", "do_professor"], ["escopo", "periodo_inicio", "periodo_texto", "do_professor"]),
    "ResumoDoPeriodoOut": (
        ["escopo", "periodo_inicio", "periodo_texto", "sem_treinos_texto", "feedback_professor", "feedback_ia"],
        ["escopo", "periodo_inicio", "periodo_texto", "sem_treinos_texto", "feedback_professor", "feedback_ia"]),
    "PedidoFeedbackIaIn": (["escopo", "atividade_id", "periodo_inicio"], ["escopo"]),
    "FeedbackIaOut": (["estado", "texto", "origem_texto", "rodape_texto", "mensagem", "motivo"], ["estado"]),
    "FeedbackProfessorOut": (
        ["texto", "origem_texto", "autor_texto", "enviado_texto", "editado_texto", "enviado_em"], ["texto", "autor_texto", "enviado_em"]),
    "MuitosPedidosOut": (["detail", "espere_s", "espere_texto"], ["detail", "espere_s", "espere_texto"]),
    "Erro": (["detail"], ["detail"]),
}


@pytest.fixture(scope="module")
def api():
    return criar_app("http://localhost:8081").openapi()


def _ref(r):
    return r["$ref"].rsplit("/", 1)[-1]


def _sem_nulo(campo):
    """O tipo do campo sem o `null` do `anyOf` (Pydantic escreve `X | None` assim)."""
    return [o for o in campo.get("anyOf", [campo]) if o.get("type") != "null"]


@pytest.mark.parametrize("chave", ROTAS)
def test_a_rota_existe_com_o_operation_id(api, chave):
    metodo, caminho = chave
    assert caminho in api["paths"], f"falta a rota {caminho}"
    assert metodo in api["paths"][caminho], f"falta {metodo.upper()} {caminho}"
    assert api["paths"][caminho][metodo]["operationId"] == ROTAS[chave]["operation_id"]


@pytest.mark.parametrize("chave", ROTAS)
def test_parametros_e_corpo(api, chave):
    esperado, op = ROTAS[chave], api["paths"][chave[1]][chave[0]]
    assert {p["name"] for p in op.get("parameters", []) if p["in"] == "path"} == esperado["caminho"]
    assert all(p["required"] for p in op.get("parameters", []) if p["in"] == "path")
    assert not [p for p in op.get("parameters", []) if p["in"] == "query"], "a consulta não faz parte deste contrato"
    if esperado["corpo"] is None:
        assert "requestBody" not in op
    else:
        assert op["requestBody"]["required"] is True
        assert _ref(op["requestBody"]["content"]["application/json"]["schema"]) == esperado["corpo"]


@pytest.mark.parametrize("chave", ROTAS)
def test_respostas_declaradas(api, chave):
    op = api["paths"][chave[1]][chave[0]]
    esperado = ROTAS[chave]["respostas"]
    assert set(op["responses"]) == set(esperado), "o contrato declara outros status do que o adendo 25"
    for status, esquema in esperado.items():
        if esquema is not None:
            assert _ref(op["responses"][status]["content"]["application/json"]["schema"]) == esquema, f"{status} de {chave}"


@pytest.mark.parametrize("chave", ROTAS)
def test_o_404_e_o_422_declaram_os_codigos_do_adendo(api, chave):
    respostas = api["paths"][chave[1]][chave[0]]["responses"]
    for status, codigos in (("404", ROTAS[chave]["codigos_404"]), ("422", ROTAS[chave]["codigos_422"])):
        faltam = [c for c in codigos if f"`{c}`" not in respostas[status]["description"]]
        assert not faltam, f"o {status} de {chave} não declara {faltam}"


@pytest.mark.parametrize("nome", ESQUEMAS)
def test_campos_e_obrigatorios_do_esquema(api, nome):
    campos, obrigatorios = ESQUEMAS[nome]
    esquema = api["components"]["schemas"][nome]
    assert set(esquema["properties"]) == set(campos), f"{nome}: campos diferentes do adendo 25"
    assert set(esquema.get("required", [])) == set(obrigatorios), f"{nome}: obrigatórios diferentes"


def test_a_lista_traz_itens_e_o_resumo_novo(api):
    props = api["components"]["schemas"]["ResumosOut"]["properties"]
    assert props["itens"]["type"] == "array" and _ref(props["itens"]["items"]) == "ResumoItemOut"
    assert [_ref(o) for o in _sem_nulo(props["resumo_novo"])] == ["ResumoItemOut"]  # `null` sem novidade
    item = api["components"]["schemas"]["ResumoItemOut"]["properties"]
    assert item["escopo"]["enum"] == ["semana", "quinzena"] and item["periodo_inicio"]["format"] == "date"
    assert item["periodo_texto"]["type"] == "string" and item["do_professor"]["type"] == "boolean"
    assert "autor_texto" not in item and "professor_nome" not in item  # o nome do professor não vai ao item (Lia, #867)


def test_o_periodo_traz_o_professor_e_a_ia(api):
    props = api["components"]["schemas"]["ResumoDoPeriodoOut"]["properties"]
    assert props["escopo"]["enum"] == ["semana", "quinzena"] and props["periodo_inicio"]["format"] == "date"
    assert [o["type"] for o in props["sem_treinos_texto"]["anyOf"]] == ["string", "null"]
    assert props["feedback_professor"]["type"] == "array" and _ref(props["feedback_professor"]["items"]) == "FeedbackProfessorOut"  # sempre lista
    assert [_ref(o) for o in _sem_nulo(props["feedback_ia"])] == ["FeedbackIaOut"]  # `null` quer dizer sem botão


def test_a_marca_da_ia_e_a_do_professor(api):
    esquemas = api["components"]["schemas"]
    ia = esquemas["FeedbackIaOut"]["properties"]
    assert ia["estado"]["enum"] == ["nao_pedido", "pronto", "desatualizado", "indisponivel"]  # os quatro estados
    assert [o.get("const") for o in ia["origem_texto"]["anyOf"] if "const" in o] == ["ia"]
    assert esquemas["FeedbackProfessorOut"]["properties"]["origem_texto"]["const"] == "professor"


def test_o_botao_aceita_treino_semana_e_quinzena(api):
    props = api["components"]["schemas"]["PedidoFeedbackIaIn"]["properties"]
    assert props["escopo"]["enum"] == ["treino", "semana", "quinzena"]
    assert _sem_nulo(props["periodo_inicio"]) == [{"type": "string", "format": "date"}]
    assert _sem_nulo(props["atividade_id"]) == [{"type": "integer"}]
    assert "periodo" in api["paths"][IA]["post"]["responses"]["422"]["description"]


def test_o_429_do_botao_traz_o_limite(api):
    resposta = api["paths"][IA]["post"]["responses"]["429"]
    assert "Retry-After" in resposta["description"]
    props = api["components"]["schemas"]["MuitosPedidosOut"]["properties"]
    assert props["espere_s"]["type"] == "integer" and props["espere_texto"]["type"] == "string" and props["detail"]["type"] == "string"


def test_o_visto_nao_tem_corpo_nem_resposta_com_corpo(api):
    op = api["paths"][VISTO]["put"]
    assert "requestBody" not in op and "content" not in op["responses"]["204"]


def test_so_estas_rotas_de_resumos_e_de_feedback_ia_existem(api):
    """Rota nova de resumos ou do botão sem entrada em `ROTAS` falha aqui, para o contrato não ficar para trás."""
    achadas = {(m, p) for p, ops in api["paths"].items() if p.startswith(RESUMOS) or p == IA for m in ops}
    assert achadas == set(ROTAS)
