"""Recuperação do período a partir do banco: `recuperacao_dia` -> `recuperacao_periodo@1` (issue #895, P4 da Meta 20; ADR 0019, adendo 3,
seções 1 a 3).

Lê as noites do atleta (e só dele) numa única consulta, da data `primeira segunda - 28` ao domingo do fim do período: as 28 noites do
"normal" (que terminam na véspera da primeira segunda; o período nunca entra no próprio normal) e as 7 (semana) ou 14 (quinzena) do período.
A noite é a **data local de acordar** (ADR 0014, item 2): a de domingo para segunda é do período seguinte. **Sem migração**: é a
`recuperacao_dia` que já existe. A conta é toda da função pura `recuperacao_periodo`; aqui nada é recalculado nem gravado.

Dado de saúde: este módulo só devolve o resultado da função pura (que o pacote reduz a estado, `n`, total e `*_texto`); nenhuma noite, data
ou valor sai daqui para log, mensagem de erro ou resposta. A exclusão da conta já apaga a `recuperacao_dia`.
"""

from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.metricas import recuperacao as rc
from app.metricas import recuperacao_periodo as rp
from app.servicos import periodo as per
from app.servicos.recuperacao_banco import noites_do_atleta


def janela_de_leitura(escopo: str, inicio: date) -> tuple[date, date]:
    """`(primeira noite lida, última noite lida)`: 28 noites antes da primeira segunda e até o domingo do fim do período."""
    return inicio - timedelta(days=rp.PADRAO.janela_noites), per.Periodo(escopo, inicio).fim


def recuperacao_do_periodo(session: Session, atleta_id: int, escopo: str, inicio: date) -> rp.RecuperacaoPeriodo:
    """A `recuperacao_periodo@1` do atleta no período (`inicio` é a segunda-feira; quem chama já validou a chave e o acesso).

    Atleta sem nenhuma noite (sem relógio, sem busca, período anterior à primeira noite): bloco `sem_dado`, nunca erro."""
    desde, ate = janela_de_leitura(escopo, inicio)
    noites = [rc.Noite(n.noite, n.sono_s, n.vfc_ms, n.fc_repouso_bpm)
              for n in noites_do_atleta(session, atleta_id, desde, ate).values()]
    return rp.recuperacao_periodo(inicio, len(per.semanas_do_periodo(escopo, inicio)), noites)
