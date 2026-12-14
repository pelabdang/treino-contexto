"""A leitura de cinco estados do feedback automatico (issue #328, ADR 0013 item 2). **A API nao a mostra mais** (#755, ADR 0019 e adendo
25 da ADR 0004): o `feedback` do GET e sempre `null`; o que o app le e `feedback_ia` (`servicos/feedback_ia.py`).

Fica como a leitura do estado da linha de um CHECK-IN, para os testes das regras de "desatualizado" e do comando do operador; sai junto
com o campo `feedback` do contrato, quando as telas deixarem de o ler. So le: nunca gera, nunca chama o provedor.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Atividade, CheckinTreino, ClimaAtividade
from app.explicacao.fatos_treino import VERSAO as VERSAO_FATOS
from app.servicos.checkin import checkin_aberto as _checkin_aberto
from app.servicos.checkin import elegivel
from app.servicos.clima import assinatura_clima
from app.servicos.feedback import _NAO_SEI, motivos_desatualizado, tipo_atual, transicao_atual
from app.servicos.recuperacao_pacote import carregar_da_atividade, importado_em_de_hoje

MSG_SEM_CHECKIN = "Faça o check-in para ver o feedback."
MSG_PRAZO_VENCIDO = "O prazo do check-in deste treino acabou, então ele fica sem feedback."
MSG_PENDENTE = "O feedback deste treino ainda não foi gerado. Ele é preparado em lote; volte mais tarde."
MSG_DESATUALIZADO = "Você editou o check-in. O feedback será refeito."
MSG_DESATUALIZADO_VERSAO = "O feedback será refeito."  # #402: so a versao do pacote de fatos mudou; o atleta nao fez nada
MSG_DESATUALIZADO_NOITE = "Os dados da noite anterior foram atualizados. O feedback será refeito."  # #396: so a noite mudou
MSG_DESATUALIZADO_CLIMA = "Os dados do clima foram atualizados. O feedback será refeito."  # #409: so o clima mudou
MSG_DESATUALIZADO_TIPO = "O tipo do treino mudou depois deste feedback. O feedback será refeito."  # #425: o professor corrigiu o tipo
MSG_DESATUALIZADO_TRANSICAO = "A marcação de treino de transição mudou depois deste feedback. O feedback será refeito."  # #510: o atleta corrigiu ou desfez o rótulo
MSG_DESATUALIZADO_TREINO = "O tipo e a marcação de transição do treino mudaram depois deste feedback. O feedback será refeito."
MSG_DESATUALIZADO_NOITE_CLIMA = "Os dados da noite anterior e do clima foram atualizados. O feedback será refeito."
MSG_INDISPONIVEL = "Ainda não foi possível gerar o feedback deste treino. Uma nova tentativa será feita mais tarde."
MSG_SEM_PROVEDOR = "O feedback automático não está ligado neste app."


@dataclass(frozen=True)
class FeedbackLido:
    estado: str  # pronto | sem_checkin | pendente | desatualizado | indisponivel
    texto: str | None = None  # so em pronto
    origem: str | None = None  # so em pronto: automatico | teste (provedor falso)
    mensagem: str | None = None  # frase pronta, em todos os estados menos pronto
    checkin_aberto: bool | None = None  # so em sem_checkin
    motivo: str | None = None  # so em indisponivel (codigo; o app nao o mostra)


def feedback_da_atividade(a: Atividade, checkin: CheckinTreino | None, checkin_aberto: bool,
                          versao_fatos: str = VERSAO_FATOS, recuperacao_hoje=_NAO_SEI, clima_hoje=_NAO_SEI, tipo_hoje=_NAO_SEI,
                          transicao_hoje=_NAO_SEI) -> FeedbackLido | None:
    """`None` para atividade que nao pede check-in (`multiesporte_pai` e `troca`): o cartao nao aparece.
    `recuperacao_hoje`: o `importado_em` da noite do treino hoje (ADR 0014, item 4b); omitido, a noite nao entra na conta.
    `clima_hoje`: a assinatura do clima hoje (#409); omitido, o clima nao entra na conta.
    `tipo_hoje`: o tipo da atividade hoje (#425); omitido, o tipo nao entra na conta.
    `transicao_hoje`: se a atividade e parte de uma transicao hoje (#510); omitido, nao entra na conta."""
    if not elegivel(a):
        return None
    if checkin is None:
        return FeedbackLido("sem_checkin", mensagem=MSG_SEM_CHECKIN if checkin_aberto else MSG_PRAZO_VENCIDO,
                            checkin_aberto=checkin_aberto)
    fb = checkin.feedback
    if fb is None:
        return FeedbackLido("pendente", mensagem=MSG_PENDENTE)
    if fb.estado == "sem_feedback":
        sem_provedor = fb.motivo == "provedor_nao_configurado"
        return FeedbackLido("indisponivel", mensagem=MSG_SEM_PROVEDOR if sem_provedor else MSG_INDISPONIVEL, motivo=fb.motivo)
    motivos = motivos_desatualizado(fb, checkin, versao_fatos, recuperacao_hoje, clima_hoje, tipo_hoje, transicao_hoje)
    if motivos:
        return FeedbackLido("desatualizado", mensagem=_mensagem_desatualizado(motivos))
    return FeedbackLido("pronto", texto=fb.texto, origem="teste" if fb.provedor == "falso" else "automatico")


def feedback_lido(session: Session, a: Atividade, hoje: date | None = None) -> FeedbackLido | None:
    """O estado com o que o banco diz hoje; a noite do treino so e lida quando ja ha feedback gravado (ADR 0014, item 4b)."""
    aberto = _checkin_aberto(a, a.checkin is not None, hoje)
    if a.checkin is None or a.checkin.feedback is None:
        return feedback_da_atividade(a, a.checkin, aberto)
    noite = importado_em_de_hoje(carregar_da_atividade(session, a), a)
    linha = session.scalars(select(ClimaAtividade).where(ClimaAtividade.atividade_id == a.id)).first()
    return feedback_da_atividade(a, a.checkin, aberto, recuperacao_hoje=noite, clima_hoje=assinatura_clima(a, linha), tipo_hoje=tipo_atual(a),
                                 transicao_hoje=transicao_atual(a))


def _mensagem_desatualizado(motivos: frozenset[str]) -> str:
    """A frase do check-in vale sempre que ele mudou (#396). A versao do pacote nao e acao de ninguem (#402): sozinha tem a frase
    curta; junto de outro motivo some e vale a frase do outro. Senao, a dos dados que chegaram: noite, clima, tipo (#409, #425)."""
    if "checkin" in motivos:
        return MSG_DESATUALIZADO
    motivos = motivos - {"versao"}
    if not motivos:
        return MSG_DESATUALIZADO_VERSAO
    if "transicao" in motivos and not ({"noite", "clima"} & motivos):
        return MSG_DESATUALIZADO_TREINO if "tipo" in motivos else MSG_DESATUALIZADO_TRANSICAO
    if "tipo" in motivos and not ({"noite", "clima"} & motivos):
        return MSG_DESATUALIZADO_TIPO
    if {"noite", "clima"} <= motivos:
        return MSG_DESATUALIZADO_NOITE_CLIMA
    return MSG_DESATUALIZADO_NOITE if "noite" in motivos else MSG_DESATUALIZADO_CLIMA
