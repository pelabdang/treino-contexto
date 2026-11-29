"""Dois modelos com o mesmo nome em rotas diferentes fazem o OpenAPI renomear os dois para `app__rotas__<modulo>__<Nome>` e
quebram o tipo gerado que o app importa (aconteceu com `AlunoOut`, #684). Este teste falha quando aparece colisao nova: de um nome unico a
cada modelo. As duas exceções abaixo ja existiam antes (o app usa `app__rotas__chat__Muitas`); nao acrescente outras."""

from app.main import criar_app

LEGADO = {"app__rotas__chat__Muitas", "app__rotas__sessao__Muitas"}


def test_nenhum_modelo_do_openapi_colide_de_nome():
    nomes = set(criar_app().openapi()["components"]["schemas"])
    colididos = sorted(n for n in nomes if n.startswith("app__") and n not in LEGADO)
    assert not colididos, f"modelos com nome repetido (de um nome unico a cada um): {colididos}"
