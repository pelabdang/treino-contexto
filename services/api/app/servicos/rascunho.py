"""Rascunho da IA para o professor, de um treino (#754) ou de uma semana ou quinzena (#823; ADR 0019, itens 3 a 5 e 7): exemplos -> pedido -> LLM -> checagens.

O de periodo e o mesmo caminho do treino: so muda o pacote (`fatos_periodo@2`, da #818 e #893) e, por ele, o ramo de periodo da `checagens_rascunho`.
Os exemplos sao os mesmos (10 ultimos de QUALQUER escopo, com o rotulo `treino`, `semana` ou `quinzena`).

- Os exemplos sao os 10 ultimos feedbacks ENVIADOS do professor, so de aluno visivel AGORA (`atletas_do_professor`) e so os enviados desde
  o consentimento VIVO; calculados de novo antes de CADA chamada. So texto e rotulo: nada de pacote, id, nome ou data de outro aluno.
- Nada e gravado: o rascunho volta so para a tela do professor. Texto reprovado nao sai daqui nem volta ao provedor (so os codigos).
- Dado de saude: nada do pacote, dos exemplos, do texto ou de excecao vai para log.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Atividade, Atleta, FeedbackProfessor, Professor, VinculoProfessorAtleta
from app.explicacao import checagens_rascunho as ck
from app.llm import limites_feedback as lim
from app.llm import prompt_rascunho
from app.llm.camada import Redator
from app.servicos.checkin import elegivel
from app.servicos.fatos_periodo_banco import fatos_do_periodo
from app.servicos.feedback_fatos import fatos_da_atividade
from app.servicos.professor import atletas_do_professor

MOTIVO_REPROVADO = "texto_reprovado"
MOTIVO_PEDIDO_GRANDE = "pedido_grande_demais"
TENTATIVAS = 2  # reprovou: uma nova, so com os codigos


@dataclass(frozen=True)
class Exemplo:
    escopo: str
    modalidade: str | None
    tipo: str | None
    texto: str  # ja cortado

    def item(self) -> dict[str, Any]:
        base: dict[str, Any] = {"escopo": self.escopo}
        if self.escopo == "treino":
            base |= {"modalidade": self.modalidade, "tipo": self.tipo}
        return base | {"texto": self.texto}


@dataclass(frozen=True)
class Pedido:
    sistema: str
    usuario: str
    exemplos: tuple[str, ...]  # os textos que foram, para a checagem de copia


@dataclass(frozen=True)
class Rascunho:
    texto: str | None
    motivo: str | None
    exemplos: int  # quantos foram na ultima chamada
    chamadas: int


def cortar_exemplo(texto: str, maximo: int = lim.EXEMPLO_MAX_CARACTERES) -> str:
    """No fim da ultima frase inteira que caiba; sem frase, na ultima palavra; sem reticencias (ADR 0019, item 5)."""
    if len(texto) <= maximo:
        return texto
    frases = [m.end() for m in re.finditer(r"[.!?](?=\s|$)", texto) if m.end() <= maximo]
    if frases:
        return texto[: frases[-1]]
    return texto[: maximo + 1].rsplit(" ", 1)[0][:maximo]


def selecionar_exemplos(session: Session, professor_id: int, agora: datetime) -> list[Exemplo]:
    """ADR 0019, item 3, regras 1 a 3 e 5. Do mais antigo ao mais novo."""
    q = (
        select(FeedbackProfessor.escopo, Atividade.modalidade, Atividade.tipo_treino, FeedbackProfessor.texto)
        .join(VinculoProfessorAtleta, (VinculoProfessorAtleta.professor_id == FeedbackProfessor.professor_id)
              & (VinculoProfessorAtleta.atleta_id == FeedbackProfessor.atleta_id))
        .outerjoin(Atividade, Atividade.id == FeedbackProfessor.atividade_id)
        .where(
            FeedbackProfessor.professor_id == professor_id,
            FeedbackProfessor.atleta_id.in_(atletas_do_professor(professor_id, agora)),
            FeedbackProfessor.enviado_em >= VinculoProfessorAtleta.consentimento_em,
        )
        .order_by(FeedbackProfessor.enviado_em.desc(), FeedbackProfessor.id.desc())
        .limit(lim.EXEMPLOS_MAX)
    )
    linhas = session.execute(q).all()
    return [Exemplo(escopo, modalidade, tipo, cortar_exemplo(texto)) for escopo, modalidade, tipo, texto in reversed(linhas)]


def pacote_do_rascunho(session: Session, atividade: Atividade) -> dict[str, Any] | None:
    """O pacote de fatos do treino, com ou sem check-in (ADR 0019, item 2A); `None` em treino nao elegivel."""
    if not elegivel(atividade):
        return None
    return fatos_da_atividade(session, atividade, atividade.checkin)


def montar_pedido(pacote: dict[str, Any], exemplos: list[Exemplo], motivos: tuple[str, ...] = ()) -> Pedido | None:
    """Prompt + pacote + exemplos dentro dos tetos: saem os exemplos mais antigos, um a um. `None`: nao vai ao provedor."""
    def compacto(x: Any) -> str:
        return json.dumps(x, ensure_ascii=False, separators=(",", ":"))

    if len(compacto(pacote)) > lim.PACOTE_MAX_CARACTERES:
        return None  # o pacote nunca e cortado
    sistema = prompt_rascunho.TEXTO
    vao = list(exemplos[-lim.EXEMPLOS_MAX:])
    while True:
        corpo: dict[str, Any] = {"fatos": pacote, "exemplos": [e.item() for e in vao]}
        if motivos:
            corpo["reprovado_antes_por"] = list(motivos)
        usuario = compacto(corpo)
        if len(sistema) + len(usuario) <= lim.PEDIDO_MAX_CARACTERES:
            return Pedido(sistema, usuario, tuple(e.texto for e in vao))
        if not vao:
            return None
        vao = vao[1:]


def _nomes_conhecidos(session: Session, professor_id: int, atleta_id: int, agora: datetime) -> list[str]:
    """Nomes que o rascunho nao pode citar (so para a checagem local; nunca vao ao provedor)."""
    alunos = session.scalars(select(Atleta.nome).where((Atleta.id == atleta_id) | Atleta.id.in_(atletas_do_professor(professor_id, agora)))).all()
    professor = session.scalar(select(Professor.nome).where(Professor.id == professor_id))
    return [n for n in (*alunos, professor) if n]


def gerar_rascunho(session: Session, professor_id: int, atividade: Atividade, redator: Redator, agora: Callable[[], datetime],
                   conferir_acesso: Callable[[], None], ao_chamar: Callable[[], None]) -> Rascunho:
    """Uma chamada, mais uma se as checagens reprovarem. `conferir_acesso` roda antes de cada chamada e depois da ultima (levanta
    se a conexao acabou); `ao_chamar` roda uma vez, antes da primeira chamada que vai de fato ao provedor (reserva do limite por hora; pode levantar)."""
    pacote = pacote_do_rascunho(session, atividade)
    if pacote is None:  # quem chama ja recusou o nao elegivel
        raise ValueError("treino sem rascunho")
    return _gerar(session, professor_id, atividade.atleta_id, pacote, redator, agora, conferir_acesso, ao_chamar)


def gerar_rascunho_de_periodo(session: Session, professor_id: int, atleta_id: int, escopo: str, periodo_inicio: date, redator: Redator,
                              agora: Callable[[], datetime], conferir_acesso: Callable[[], None], ao_chamar: Callable[[], None]) -> Rascunho:
    """O mesmo de `gerar_rascunho`, para uma semana ou quinzena FECHADA (quem chama ja validou o periodo e o acesso). O pacote e o
    `fatos_periodo@2`: sem datas, sem a observacao do check-in; a recuperacao (sono, VFC e FC de repouso) so como estado, n, total e texto pronto."""
    pacote = fatos_do_periodo(session, atleta_id, escopo, periodo_inicio)
    if pacote is None:  # quem chama ja recusou o periodo sem treino
        raise ValueError("periodo sem treino")
    return _gerar(session, professor_id, atleta_id, pacote, redator, agora, conferir_acesso, ao_chamar)


def _gerar(session: Session, professor_id: int, atleta_id: int, pacote: dict[str, Any], redator: Redator, agora: Callable[[], datetime],
           conferir_acesso: Callable[[], None], ao_chamar: Callable[[], None]) -> Rascunho:
    motivos: tuple[str, ...] = ()
    chamadas = n_exemplos = 0
    for _ in range(TENTATIVAS):
        conferir_acesso()
        momento = agora()
        pedido = montar_pedido(pacote, selecionar_exemplos(session, professor_id, momento), motivos)
        if pedido is None:
            return Rascunho(None, MOTIVO_PEDIDO_GRANDE, 0, chamadas)
        nomes = _nomes_conhecidos(session, professor_id, atleta_id, momento)
        if not chamadas and redator.configurado:
            ao_chamar()
        res = redator.redigir(pedido.sistema, pedido.usuario)
        chamadas += int(redator.configurado)
        n_exemplos = len(pedido.exemplos)
        conferir_acesso()  # a conexao pode ter acabado durante a chamada: descarta
        if res.texto is None:
            return Rascunho(None, res.motivo, n_exemplos, chamadas)
        conferido = ck.checar_texto(pacote, res.texto, pedido.exemplos, nomes)
        if conferido.aprovado:
            return Rascunho(res.texto, None, n_exemplos, chamadas)
        motivos = conferido.motivos
    return Rascunho(None, MOTIVO_REPROVADO, n_exemplos, chamadas)
