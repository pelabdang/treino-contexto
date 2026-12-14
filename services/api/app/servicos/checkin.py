"""Check-in pos-treino: prazo, elegibilidade e gravacao (issue #296, ADR 0012, itens 3 a 5).

Dado pessoal e de saude (a observacao e o mais sensivel): nenhum valor do check-in vai para log, para excecao ou para saida de
comando; so ids e contagens. O que muda de decisao de produto (prazo e quais treinos pedem check-in) fica em constantes aqui,
aguardando o "A confirmar" 1 e 2 do Angelo.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import delete, or_, select
from sqlalchemy.dialects.postgresql import insert as _insert_pg
from sqlalchemy.dialects.sqlite import insert as _insert_sqlite
from sqlalchemy.orm import Session

from app.db.models import CHECKIN_ATALHOS, CHECKIN_VERSAO, Atividade, CheckinSugestaoGarmin, CheckinTreino, FeedbackTreino
from app.servicos.fuso import FUSO_PADRAO, data_local, inicio_local

# --- Parametros de produto, faceis de mudar (ADR 0012, "A confirmar" 1 e 2) -------------------------------------------
PRAZO_DIAS = 7  # a janela RECENTE (#727): o Inicio pergunta so dos ultimos 7 dias e o check-in fora dela e `tardio`. Criar o check-in NAO tem mais prazo
SUBTIPOS_SEM_CHECKIN = frozenset({"multiesporte_pai", "troca"})  # o pai repete as partes e a troca nao e treino
# -----------------------------------------------------------------------------------------------------------------------

_INSERT = {"postgresql": _insert_pg, "sqlite": _insert_sqlite}

PSE_ANCORA = {0: "repouso", 1: "muito leve", 2: "leve", 3: "moderado", 4: "um pouco difícil", 5: "difícil",
              7: "muito difícil", 10: "máximo"}  # 6, 8 e 9 ficam so com o numero (ADR 0012, item 2)
SENSACAO_TEXTO = {1: "muito mal", 2: "mal", 3: "normal", 4: "bem", 5: "muito bem"}
ATALHO_TEXTO = {"dor": "Dor", "cansaco": "Cansaço", "sono_ruim": "Sono ruim", "calor": "Calor",
                "trabalho_estresse": "Trabalho ou estresse"}
assert tuple(ATALHO_TEXTO) == CHECKIN_ATALHOS


@dataclass(frozen=True)
class DadosCheckin:
    pse: int
    sensacao: int
    nada_a_relatar: bool
    atalhos: tuple[str, ...]
    texto: str | None  # ja aparado; vazio vira None


def hoje_local() -> date:
    """Hoje no calendario de `America/Sao_Paulo` (relogio injetavel nos testes)."""
    return datetime.now(FUSO_PADRAO).date()


def dias_ate_hoje(dia: date, hoje: date, dias: int) -> bool:
    """A janela `[hoje - dias, hoje]` da ADR 0012 (item 3): `data_local >= hoje - dias`. Uma funcao so, usada pela criacao
    (`PRAZO_DIAS`) e, na #298, pela lista de pendentes."""
    return dia >= hoje - timedelta(days=dias)


def elegivel(a: Atividade) -> bool:
    return a.subtipo not in SUBTIPOS_SEM_CHECKIN


def recente(a: Atividade, hoje: date | None = None) -> bool:
    """O treino esta na janela recente (`PRAZO_DIAS`, por data local)? Nao decide mais se da para fazer o check-in (#727): so o que o Inicio pergunta."""
    return dias_ate_hoje(data_local(a.inicio, a.fuso_min), hoje or hoje_local(), PRAZO_DIAS)


def checkin_tardio(a: Atividade, tem_checkin: bool, hoje: date | None = None) -> bool:
    """Sem check-in e fora da janela recente: o app mostra a linha de apoio "Este treino foi em 12/10. Responda pelo que voce lembra."."""
    return elegivel(a) and not tem_checkin and not recente(a, hoje)


def checkin_tardio_texto(a: Atividade) -> str:
    return f"Este treino foi em {data_local(a.inicio, a.fuso_min):%d/%m}. Responda pelo que você lembra."


def registrado_tardio(a: Atividade, registrado_em: datetime) -> bool:
    """O check-in foi registrado mais de `PRAZO_DIAS` depois do dia do treino (data local de Sao Paulo): a marca "Registrado depois"."""
    quando = _utc(registrado_em).astimezone(FUSO_PADRAO).date()
    return (quando - data_local(a.inicio, a.fuso_min)).days > PRAZO_DIAS


def _buscar(session: Session, atividade_id: int) -> CheckinTreino | None:
    return session.scalars(select(CheckinTreino).where(CheckinTreino.atividade_id == atividade_id)).first()


def checkin_da_atividade(session: Session, atividade_id: int) -> CheckinTreino | None:
    return _buscar(session, atividade_id)


def gravar_checkin(session: Session, a: Atividade, d: DadosCheckin) -> CheckinTreino:
    """Cria ou substitui o check-in da atividade (um por atividade) e faz commit.

    Busca a linha; se nao ha, `INSERT ... ON CONFLICT DO NOTHING` em `atividade_id` (por dialeto), nova busca (acha a
    linha de um `PUT` simultaneo) e `UPDATE` de tudo, menos `id` e `registrado_em`. Sem savepoint: o `SAVEPOINT` do pysqlite
    commita a transacao externa no `RELEASE` (mesma decisao do upsert da semana-padrao, ADR 0011).
    """
    agora = datetime.now(timezone.utc)
    campos = {c: c in d.atalhos for c in CHECKIN_ATALHOS}
    linha = _buscar(session, a.id)
    if linha is None:
        dialeto = session.get_bind().dialect.name
        if dialeto not in _INSERT:
            raise RuntimeError(f"upsert do check-in sem suporte no banco {dialeto}")
        session.execute(
            _INSERT[dialeto](CheckinTreino)
            .values(atividade_id=a.id, pse=d.pse, sensacao=d.sensacao, nada_a_relatar=d.nada_a_relatar, texto=d.texto,
                    versao=CHECKIN_VERSAO, registrado_em=agora, atualizado_em=agora, **campos)
            .on_conflict_do_nothing(index_elements=["atividade_id"])
        )
        linha = _buscar(session, a.id)
        if linha is None:
            raise RuntimeError("check-in nao encontrado depois do INSERT")
    linha.pse, linha.sensacao, linha.nada_a_relatar, linha.texto = d.pse, d.sensacao, d.nada_a_relatar, d.texto
    for c, v in campos.items():
        setattr(linha, c, v)
    linha.versao, linha.atualizado_em = CHECKIN_VERSAO, agora
    session.commit()
    session.refresh(linha)
    return linha


def apagar_checkin(session: Session, atividade_id: int) -> bool:
    """Remove a linha (nao so limpa campos). Idempotente: devolve se havia."""
    linha = _buscar(session, atividade_id)
    if linha is None:
        return False
    session.delete(linha)
    session.commit()
    return True


def apagar_checkins_e_feedbacks_do_atleta(session: Session, atleta_id: int) -> tuple[int, int]:
    """Apaga todos os check-ins das atividades do atleta e os feedbacks deles (LGPD). Devolve so as contagens.

    O banco NAO apaga o feedback junto do check-in (a FK de `checkin_id` nao tem `ON DELETE`, ADR 0019, item 8): ele e apagado
    antes, aqui. So sai o feedback gerado a partir de um check-in; o gerado sem check-in fica.
    """
    checkins = select(CheckinTreino.id).where(
        CheckinTreino.atividade_id.in_(select(Atividade.id).where(Atividade.atleta_id == atleta_id)))
    feedbacks = session.execute(
        delete(FeedbackTreino).where(FeedbackTreino.checkin_id.in_(checkins))
        .execution_options(synchronize_session=False)
    ).rowcount
    n = session.execute(
        delete(CheckinTreino)
        .where(CheckinTreino.atividade_id.in_(select(Atividade.id).where(Atividade.atleta_id == atleta_id)))
        .execution_options(synchronize_session=False)
    ).rowcount
    session.commit()
    return n, feedbacks


def apagar_sugestoes_garmin_do_atleta(session: Session, atleta_id: int) -> int:
    """Apaga as sugestoes do Garmin (PSE e sensacao lidas do FIT) das atividades do atleta. Devolve so a contagem (adendo 2 da ADR 0012)."""
    n = session.execute(
        delete(CheckinSugestaoGarmin)
        .where(CheckinSugestaoGarmin.atividade_id.in_(select(Atividade.id).where(Atividade.atleta_id == atleta_id)))
        .execution_options(synchronize_session=False)
    ).rowcount
    session.commit()
    return n


def apagar_checkins_do_atleta(session: Session, atleta_id: int) -> int:
    """Apaga todos os check-ins (e os feedbacks deles) das atividades do atleta. O atleta e as atividades ficam."""
    return apagar_checkins_e_feedbacks_do_atleta(session, atleta_id)[0]


def duracao_hms(duracao_s: float) -> str:
    """h:mm:ss, segundos arredondados com meio para cima (adendo 2 da ADR 0004)."""
    total = int(duracao_s + 0.5)
    h, resto = divmod(total, 3600)
    m, s = divmod(resto, 60)
    return f"{h}:{m:02d}:{s:02d}"


def checkin_aberto(a: Atividade, tem_checkin: bool, hoje: date | None = None) -> bool:
    """O app deve oferecer o check-in? Falso so em `multiesporte_pai`/`troca`; verdadeiro em todo treino elegivel, de qualquer idade
    (#727: o prazo de 7 dias acabou; `hoje` fica na assinatura por compatibilidade). A API aceita o mesmo."""
    return elegivel(a)


def _utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def pse_sugerida(session: Session, a: Atividade) -> int | None:
    """Numa parte de multiesporte, a PSE do check-in da parte anterior do mesmo multiesporte, se houver (ADR 0012, item 4;
    pedido do desenho da tela, #295). A parte e uma atividade elegivel que comeca dentro do intervalo do `multiesporte_pai`
    do atleta (`inicio` ate `inicio + duracao_s`); a anterior e a elegivel de `inicio` imediatamente menor no mesmo pai.
    Fora de multiesporte, ou sem check-in na anterior: `None`."""
    if not elegivel(a):
        return None
    pais = session.scalars(select(Atividade).where(
        Atividade.atleta_id == a.atleta_id, Atividade.subtipo == "multiesporte_pai", Atividade.inicio <= a.inicio)
        .order_by(Atividade.inicio.desc())).all()
    for pai in pais:
        if _utc(a.inicio) > _utc(pai.inicio) + timedelta(seconds=pai.duracao_s):
            continue
        anterior = session.scalars(select(Atividade).where(
            Atividade.atleta_id == a.atleta_id, Atividade.id != a.id, Atividade.inicio >= pai.inicio, Atividade.inicio < a.inicio,
            or_(Atividade.subtipo.is_(None), Atividade.subtipo.not_in(tuple(SUBTIPOS_SEM_CHECKIN))))
            .order_by(Atividade.inicio.desc(), Atividade.id.desc())).first()
        if anterior is None:
            return None
        c = _buscar(session, anterior.id)
        return None if c is None else c.pse
    return None


def e_parte_de_multiesporte(session: Session, a: Atividade) -> bool:
    """A atividade comeca dentro do intervalo de um `multiesporte_pai` do atleta (a mesma regra de `pse_sugerida`)."""
    pais = session.scalars(select(Atividade).where(
        Atividade.atleta_id == a.atleta_id, Atividade.id != a.id, Atividade.subtipo == "multiesporte_pai", Atividade.inicio <= a.inicio))
    return any(_utc(a.inicio) <= _utc(p.inicio) + timedelta(seconds=p.duracao_s) for p in pais)


def sugestao_garmin(session: Session, a: Atividade, tem_checkin: bool) -> CheckinSugestaoGarmin | None:
    """A sugestao do Garmin gravada (ADR 0012, adendo 2, itens 6.2 e 6.5), so enquanto nao ha check-in e a atividade e elegivel
    (fora de multiesporte pai, troca e parte). Com check-in, inelegivel ou sem linha: `None`. Dado de saude: so do proprio atleta."""
    if tem_checkin or not elegivel(a) or e_parte_de_multiesporte(session, a):
        return None
    return session.scalar(select(CheckinSugestaoGarmin).where(CheckinSugestaoGarmin.atividade_id == a.id))


TITULO_MODALIDADE = {"corrida": "Corrida", "natacao": "Natação", "ciclismo": "Ciclismo", "outra": "Treino"}


def titulo(a: Atividade) -> str:
    """"Corrida, 45 min": modalidade e minutos arredondados. Nao e dado de saude."""
    return f"{TITULO_MODALIDADE.get(a.modalidade, 'Treino')}, {int(a.duracao_s / 60 + 0.5)} min"


_NOME_DO_TREINO = {"corrida": ("a", "corrida"), "natacao": ("a", "natação"), "ciclismo": ("o", "ciclismo")}
_DIA_DA_SEMANA = ("segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo")


def pergunta_do_checkin(a: Atividade, hoje: date | None = None) -> str:
    """A pergunta pronta do check-in com a data relativa: "Como foi a natação de ontem?", "Como foi a corrida de terça?".

    Hoje e ontem por extenso; de 2 a 6 dias atras, o dia da semana; antes disso, "do dia 12/03" (o dia da semana ja se repetiu)."""
    hoje = hoje or hoje_local()
    dia = inicio_local(a.inicio, a.fuso_min).date()
    artigo, nome = _NOME_DO_TREINO.get(a.modalidade, ("o", "treino"))
    atras = (hoje - dia).days
    if atras <= 0:
        quando = "de hoje"
    elif atras == 1:
        quando = "de ontem"
    elif atras <= 6:
        quando = f"de {_DIA_DA_SEMANA[dia.weekday()]}"
    else:
        quando = f"do dia {dia:%d/%m}"
    return f"Como foi {artigo} {nome} {quando}?"


def pendentes(session: Session, atleta_id: int, dias: int, hoje: date | None = None) -> list[Atividade]:
    """Atividades elegiveis do atleta SEM check-in com data local em `[hoje - dias, hoje]`, mais recentes primeiro.
    `atividade LEFT JOIN checkin_treino WHERE checkin_treino.id IS NULL`, com `subtipo IS NULL OR subtipo NOT IN (...)`
    (um `NOT IN` solto excluiria os subtipos nulos). A data local nao sai em SQL: filtra-se por `inicio` com um dia de folga
    e confere-se a data local em Python."""
    hoje = hoje or hoje_local()
    corte = hoje - timedelta(days=dias + 1)
    linhas = session.scalars(
        select(Atividade)
        .outerjoin(CheckinTreino, CheckinTreino.atividade_id == Atividade.id)
        .where(
            Atividade.atleta_id == atleta_id, CheckinTreino.id.is_(None),
            or_(Atividade.subtipo.is_(None), Atividade.subtipo.not_in(tuple(SUBTIPOS_SEM_CHECKIN))),
            Atividade.inicio >= datetime(corte.year, corte.month, corte.day, tzinfo=timezone.utc),
        )
        .order_by(Atividade.inicio.desc(), Atividade.id.desc())
    ).all()
    return [a for a in linhas if dias_ate_hoje(data_local(a.inicio, a.fuso_min), hoje, dias) and data_local(a.inicio, a.fuso_min) <= hoje]
