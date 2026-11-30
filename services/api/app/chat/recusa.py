"""`recusar` (ADR 0017, item 1): o modelo so decide SE recusa; o texto que o atleta le e fixo, do codigo (`checagens_chat.TEXTOS_FIXOS`)."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.chat.registro import Consulta, registrar

from app.explicacao.checagens_chat import TEXTOS_FIXOS

MOTIVOS_RECUSA = ("fora_do_tema", "pedido_de_mudanca")
MOTIVOS_RECUSA_PROFESSOR = (*MOTIVOS_RECUSA, "evolucao_do_aluno")  # a tela de Evolucao nao e do professor (adendo 1 da ADR 0017, A4)
# `pedido_de_mudanca`: com professor vinculado, o texto fixo inteiro (a fonte e `checagens_chat.TEXTOS_FIXOS`); sem professor, so a primeira frase.
RECUSA_MUDANCA_COM_PROFESSOR = TEXTOS_FIXOS["pedido_de_mudanca"]
RECUSA_MUDANCA_SEM_PROFESSOR = "Mudar o treino é com o seu professor."


@registrar(
    "recusar",
    "Use quando a pergunta nao e sobre os treinos do atleta (`fora_do_tema`) ou pede para mudar, montar ou prescrever treino "
    "(`pedido_de_mudanca`). Nao escreva resposta: o sistema mostra o texto fixo.",
    {"motivo": {"type": "string", "enum": list(MOTIVOS_RECUSA)}},
    ("atleta", "professor"),
    ("motivo",),
    por_papel={"professor": (
        "Use quando a pergunta nao e sobre os treinos deste aluno (`fora_do_tema`, inclusive comparar alunos ou falar de outro aluno), pede para mudar, "
        "montar ou prescrever treino ou interpretar dor (`pedido_de_mudanca`), ou pede a tela, o grafico ou as series da Evolucao do aluno "
        "(`evolucao_do_aluno`; perguntar pelos treinos, carga ou normal dele em semanas nao e Evolucao). Nao escreva resposta: o sistema mostra o texto fixo.",
        {"motivo": {"type": "string", "enum": list(MOTIVOS_RECUSA_PROFESSOR)}})},
)
def recusar(session: Session, c: Consulta, a: dict[str, Any]) -> dict[str, Any]:
    return {"versao": "recusa@1", "estado": "ok", "motivo": a["motivo"]}
