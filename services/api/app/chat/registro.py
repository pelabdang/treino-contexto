"""Registro e executor das ferramentas do chat (ADR 0017, itens 1 e 2).

- Toda ferramenta so le. O `atleta_id` vem da `Consulta` (montada pela rota a partir da sessao), NUNCA dos argumentos: o esquema
  nao tem esse campo e `additionalProperties: false` reprova qualquer argumento extra (inclusive `atleta_id`).
- O esquema enviado ao provedor so inclui as ferramentas do papel; o executor confere de novo (`ferramenta_nao_permitida`).
- Erros viram `{"estado": "erro", "codigo": ...}` para o modelo corrigir uma vez; a mensagem da excecao e descartada (so o tipo).
- Dado de saude: nada daqui escreve argumento ou resultado em log.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from app.chat.esquema import ArgumentoInvalido, validar
from app.servicos.texto_professor import neutralizar


@dataclass(frozen=True)
class Quem:
    papel: str  # "atleta" (Meta 14) ou "professor" (Meta 16; o aluno vem do filtro `atleta_visivel`, nunca do modelo)
    conta_id: int


@dataclass(frozen=True)
class Consulta:
    """Quem pergunta e sobre quem. Montada pela ROTA (`atleta_da_sessao`); nunca vem do modelo."""

    quem: Quem
    atleta_id: int
    hoje: date  # "hoje" local do atleta


Funcao = Callable[[Session, Consulta, dict[str, Any]], dict[str, Any]]


@dataclass(frozen=True)
class Ferramenta:
    nome: str
    descricao: str
    esquema: dict[str, Any]  # JSON Schema do objeto de argumentos; sem campo de atleta
    papeis: frozenset[str]
    funcao: Funcao
    por_papel: dict[str, tuple[str, dict[str, Any]]] = field(default_factory=dict)  # papel -> (descricao, esquema) quando difere do padrao

    def para(self, papel: str) -> tuple[str, dict[str, Any]]:
        return self.por_papel.get(papel, (self.descricao, self.esquema))


REGISTRO: dict[str, Ferramenta] = {}


def _esquema(propriedades: dict[str, Any], obrigatorios: tuple[str, ...]) -> dict[str, Any]:
    esquema = {"type": "object", "properties": propriedades, "additionalProperties": False}
    if obrigatorios:
        esquema["required"] = list(obrigatorios)
    return esquema


def registrar(nome: str, descricao: str, propriedades: dict[str, Any], papeis: tuple[str, ...], obrigatorios: tuple[str, ...] = (),
              por_papel: dict[str, tuple[str, dict[str, Any]]] | None = None):
    """Decorador: registra a funcao com o esquema `{type: object, additionalProperties: false}`.

    `por_papel`: `{papel: (descricao, propriedades)}` para o papel que ve um esquema diferente (hoje so `recusar`, com o motivo `evolucao_do_aluno`
    so no professor); o executor valida contra o esquema do papel de quem perguntou."""

    def deco(funcao: Funcao) -> Funcao:
        assert nome not in REGISTRO and not {"atleta_id", "conta_id", "professor_id"} & set(propriedades)
        variantes = {p: (d, _esquema(props, obrigatorios)) for p, (d, props) in (por_papel or {}).items()}
        REGISTRO[nome] = Ferramenta(nome, descricao, _esquema(propriedades, obrigatorios), frozenset(papeis), funcao, variantes)
        return funcao

    return deco


def esquemas_para(papel: str) -> list[dict[str, Any]]:
    """As ferramentas do papel, no formato `tools` do provedor (OpenAI)."""
    return [{"type": "function", "function": {"name": f.nome, "description": f.para(papel)[0], "parameters": f.para(papel)[1]}}
            for f in REGISTRO.values() if papel in f.papeis]


def erro(codigo: str, **extra: Any) -> dict[str, Any]:
    return {"estado": "erro", "codigo": codigo, **extra}


def executar(session: Session, consulta: Consulta, nome: str, argumentos: Any) -> dict[str, Any]:
    """Valida e roda uma ferramenta. Nunca levanta: devolve o resultado ou `{"estado": "erro", "codigo": ...}`."""
    f = REGISTRO.get(nome) if isinstance(nome, str) else None
    if f is None:
        return erro("ferramenta_desconhecida")
    if consulta.quem.papel not in f.papeis:
        return erro("ferramenta_nao_permitida")
    try:
        validar(f.para(consulta.quem.papel)[1], argumentos if argumentos is not None else {})
    except ArgumentoInvalido as e:
        return erro("argumento_invalido", argumento=e.caminho)
    try:
        resultado = f.funcao(session, consulta, argumentos or {})
        # Os servicos escrevem para o atleta ("seu normal", "Voce registrou dor"): o professor le o MESMO dado em forma neutra (#723), como na ficha.
        return neutralizar(resultado) if consulta.quem.papel == "professor" else resultado
    except Exception as e:  # noqa: BLE001 - so o tipo da excecao sai; a mensagem pode ter dado de saude
        session.rollback()
        return erro("ferramenta_erro", tipo=type(e).__name__)
