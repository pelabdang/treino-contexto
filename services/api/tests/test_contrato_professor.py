"""Contrato das rotas de período do professor contra o adendo 25 da ADR 0004 (#833, parte da #756).

Confere o OpenAPI de `app.main` (não o dado): rota, método, `operationId`, parâmetros, corpo, campos das respostas e erros.
Só o lado do PROFESSOR: `GET` da tela, `PUT`, `DELETE` e o rascunho, com alvo de treino, semana ou quinzena.

As rotas do ATLETA (`/resumos`, `/feedback-ia`) têm o teste irmão `test_contrato_atleta.py` (#825): acrescente entradas em `ROTAS` e
os esquemas novos em `ESQUEMAS` de cada arquivo; os testes percorrem as tabelas e não mudam. O comportamento de cada erro
(`periodo_invalido`, `periodo_sem_treino`, `429`) já tem teste de rota em `tests/rotas/`; aqui se confere que o contrato o declara.
"""

import pytest
from app.main import criar_app

BASE = "/professores/{professor_id}/alunos/{atleta_id}/feedbacks"
ALVO = {"escopo": "Escopo", "atividade_id": "Atividade Id", "periodo_inicio": "Periodo Inicio"}

# (método, caminho) -> operationId, parâmetros (nome: obrigatório), corpo, respostas e códigos que o 422 declara
ROTAS = {
    ("get", BASE): dict(
        operation_id="feedbackDoAluno", query={"escopo": True, "atividade_id": False, "periodo_inicio": False}, corpo=None,
        respostas={"200": "TelaFeedbackOut", "404": "Erro", "422": None},
        codigos_422=["alvo_invalido", "periodo_invalido"]),
    ("put", BASE): dict(
        operation_id="enviarFeedbackDoAluno", query={}, corpo="EnvioIn",
        respostas={"200": "FeedbackProfessorOut", "404": "Erro", "422": None},
        codigos_422=["alvo_invalido", "periodo_invalido", "texto_vazio", "texto_longo"]),
    ("delete", BASE): dict(
        operation_id="apagarFeedbackDoAluno", query={"escopo": True, "atividade_id": False, "periodo_inicio": False}, corpo=None,
        respostas={"204": None, "404": "Erro", "422": None},
        codigos_422=["alvo_invalido", "periodo_invalido"]),
    ("post", BASE + "/rascunho"): dict(
        operation_id="gerarRascunhoDoAluno", query={}, corpo="AlvoIn",
        respostas={"200": "RascunhoOut", "404": "Erro", "422": None, "429": "app__rotas__chat__Muitas"},
        codigos_422=["alvo_invalido", "periodo_invalido", "periodo_sem_treino", "atividade_sem_rascunho"]),
}

# esquema -> (campos, obrigatórios). Os campos são os do adendo 25 ("Professor: tela de escrever", "Dois objetos", "Rascunho", "Erros").
ESQUEMAS = {
    "AlvoIn": (["escopo", "atividade_id", "periodo_inicio"], ["escopo"]),
    "EnvioIn": (["escopo", "atividade_id", "periodo_inicio", "texto"], ["escopo", "texto"]),
    "TelaFeedbackOut": (
        ["escopo", "atividade_id", "periodo_inicio", "aluno_nome", "alvo_texto", "periodos", "aviso_nomes", "limite_caracteres",
         "periodos_enviados", "rascunho_disponivel", "sem_exemplos_texto", "resumo_periodo", "feedback_professor", "feedback_ia"],
        ["escopo", "atividade_id", "periodo_inicio", "aluno_nome", "alvo_texto", "periodos", "aviso_nomes", "limite_caracteres",
         "periodos_enviados", "rascunho_disponivel", "sem_exemplos_texto", "resumo_periodo", "feedback_professor", "feedback_ia"]),
    "PeriodoOut": (["periodo_inicio", "periodo_texto"], ["periodo_inicio", "periodo_texto"]),
    "ResumoPeriodoOut": (["frases", "sem_treinos_texto"], ["frases"]),
    "FeedbackProfessorOut": (
        ["texto", "origem_texto", "autor_texto", "enviado_texto", "editado_texto", "enviado_em"], ["texto", "autor_texto", "enviado_em"]),
    "FeedbackIaOut": (["estado", "texto", "origem_texto", "rodape_texto", "mensagem", "motivo"], ["estado"]),
    "RascunhoOut": (["texto", "mensagem", "motivo", "sem_exemplos_texto"], ["texto", "mensagem", "motivo", "sem_exemplos_texto"]),
    "app__rotas__chat__Muitas": (["detail", "espere_s", "espere_texto"], ["detail", "espere_s", "espere_texto"]),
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
    metodo, caminho = chave
    esperado, op = ROTAS[chave], api["paths"][caminho][chave[0]]
    caminho_ids = {p["name"] for p in op["parameters"] if p["in"] == "path"}
    assert caminho_ids == {"professor_id", "atleta_id"}
    consulta = {p["name"]: p["required"] for p in op["parameters"] if p["in"] == "query"}
    assert consulta == esperado["query"]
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
def test_o_422_declara_os_codigos_do_adendo(api, chave):
    descricao = api["paths"][chave[1]][chave[0]]["responses"]["422"]["description"]
    faltam = [c for c in ROTAS[chave]["codigos_422"] if f"`{c}`" not in descricao]
    assert not faltam, f"o 422 de {chave} não declara {faltam}"


@pytest.mark.parametrize("nome", ESQUEMAS)
def test_campos_e_obrigatorios_do_esquema(api, nome):
    campos, obrigatorios = ESQUEMAS[nome]
    esquema = api["components"]["schemas"][nome]
    assert set(esquema["properties"]) == set(campos), f"{nome}: campos diferentes do adendo 25"
    assert set(esquema.get("required", [])) == set(obrigatorios), f"{nome}: obrigatórios diferentes"


def test_o_alvo_aceita_treino_semana_e_quinzena(api):
    esquemas = api["components"]["schemas"]
    for nome in ("AlvoIn", "EnvioIn"):
        assert esquemas[nome]["properties"]["escopo"]["enum"] == ["treino", "semana", "quinzena"]
        assert _sem_nulo(esquemas[nome]["properties"]["periodo_inicio"]) == [{"type": "string", "format": "date"}]
        assert _sem_nulo(esquemas[nome]["properties"]["atividade_id"]) == [{"type": "integer"}]
    consulta = {p["name"]: p["schema"] for p in api["paths"][BASE]["get"]["parameters"] if p["in"] == "query"}
    assert consulta["escopo"]["enum"] == ["treino", "semana", "quinzena"]


def test_a_tela_traz_os_dados_de_periodo(api):
    props = api["components"]["schemas"]["TelaFeedbackOut"]["properties"]
    for lista in ("periodos", "periodos_enviados"):
        assert props[lista]["type"] == "array" and _ref(props[lista]["items"]) == "PeriodoOut"
    assert props["rascunho_disponivel"]["type"] == "boolean"
    assert props["limite_caracteres"]["type"] == "integer"
    assert [_ref(o) for o in _sem_nulo(props["resumo_periodo"])] == ["ResumoPeriodoOut"]
    assert [_ref(o) for o in _sem_nulo(props["feedback_ia"])] == ["FeedbackIaOut"]
    assert props["feedback_professor"]["type"] == "array" and _ref(props["feedback_professor"]["items"]) == "FeedbackProfessorOut"
    resumo = api["components"]["schemas"]["ResumoPeriodoOut"]["properties"]
    assert resumo["frases"]["type"] == "array" and resumo["frases"]["items"] == {"type": "string"}


def test_a_marca_da_ia_e_a_do_professor(api):
    esquemas = api["components"]["schemas"]
    ia = esquemas["FeedbackIaOut"]["properties"]
    assert ia["estado"]["enum"] == ["nao_pedido", "pronto", "desatualizado", "indisponivel"]
    assert [o.get("const") for o in ia["origem_texto"]["anyOf"] if "const" in o] == ["ia"]
    assert esquemas["FeedbackProfessorOut"]["properties"]["origem_texto"]["const"] == "professor"


def test_o_429_do_rascunho_traz_o_limite(api):
    resposta = api["paths"][BASE + "/rascunho"]["post"]["responses"]["429"]
    assert "espere_texto" in resposta["description"] and "Retry-After" in resposta["description"]
    props = api["components"]["schemas"]["app__rotas__chat__Muitas"]["properties"]
    assert props["espere_s"]["type"] == "integer" and props["espere_texto"]["type"] == "string"


def test_so_estas_rotas_do_professor_tem_feedbacks(api):
    """Rota nova de feedback do professor sem entrada em `ROTAS` falha aqui, para o contrato não ficar para trás."""
    achadas = {(m, p) for p, ops in api["paths"].items() if p.startswith(BASE) for m in ops}
    assert achadas == set(ROTAS)
