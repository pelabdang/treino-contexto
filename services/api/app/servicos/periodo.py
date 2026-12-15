"""Período fechado dos resumos semanal e quinzenal (ADR 0019, item 6; adendo 25 da ADR 0004; #814).

Funções puras: sem banco, sem rede, sem IA, sem relógio. O "hoje" entra sempre como argumento e é a data local do
atleta (`carga_leitura.hoje_do_atleta`, ADR 0003).

- Semana: segunda a domingo, fechada quando `domingo < hoje`.
- Quinzena: duas semanas fechadas seguidas, escolhida pelo fim; a chave é a segunda da primeira semana.
- Janela: as 12 semanas anteriores à semana em curso (a 12ª segunda para trás); a quinzena só vale com as duas
  semanas dentro da janela.
- Atividade entra no período pela data local dela (`fuso.data_local`, com o `fuso_min` da própria atividade), por isso
  o período devolve datas locais e não instantes: a semana do horário de verão não tem 168 horas fixas.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta

from app.servicos.fuso import data_local

SEMANA = "semana"
QUINZENA = "quinzena"
ESCOPOS = (SEMANA, QUINZENA)
JANELA_SEMANAS = 12

FECHADA = "fechada"
EM_CURSO = "em_curso"
FORA_DA_JANELA = "fora_da_janela"
CHAVE_INVALIDA = "chave_invalida"

PERIODO_INVALIDO = "periodo_invalido"
ALVO_INVALIDO = "alvo_invalido"

_SEMANAS_DO_ESCOPO = {SEMANA: 1, QUINZENA: 2}
# O formato do ano é a proposta do adendo 25 ("Semana de 17/11/25 a 23/11/25"); a Lia confere na #773 e muda só estas constantes.
_FORMATO_SEM_ANO = "%d/%m"
_FORMATO_COM_ANO = "%d/%m/%y"
_ROTULO = {SEMANA: "Semana", QUINZENA: "Quinzena"}


@dataclass(frozen=True)
class Semana:
    segunda: date
    domingo: date


@dataclass(frozen=True)
class Periodo:
    escopo: str
    inicio: date  # a chave: segunda-feira da primeira semana

    @property
    def semanas(self) -> list[Semana]:
        return semanas_do_periodo(self.escopo, self.inicio)

    @property
    def fim(self) -> date:
        return self.semanas[-1].domingo


class ErroDePeriodo(ValueError):
    """Erro de contrato da rota. `tipo` é o `detail[0].type` do `422`; a mensagem não repete o que foi enviado."""

    def __init__(self, tipo: str, msg: str):
        super().__init__(msg)
        self.tipo = tipo
        self.msg = msg

    def detalhe(self) -> list[dict]:
        return [{"loc": [], "msg": self.msg, "type": self.tipo}]


def _n_semanas(escopo: str) -> int:
    """Semanas do escopo; `treino` ou escopo desconhecido não é período: `alvo_invalido` (422), nunca `KeyError` (500)."""
    try:
        return _SEMANAS_DO_ESCOPO[escopo]
    except KeyError:
        raise ErroDePeriodo(ALVO_INVALIDO, "alvo inválido") from None


def segunda_da_semana(dia: date) -> date:
    return dia - timedelta(days=dia.weekday())


def semanas_do_periodo(escopo: str, inicio: date) -> list[Semana]:
    """As semanas do período, da primeira para a última, com as datas locais de início (segunda) e fim (domingo)."""
    n = _n_semanas(escopo)
    return [Semana(inicio + timedelta(days=7 * i), inicio + timedelta(days=7 * i + 6)) for i in range(n)]


def primeira_segunda_da_janela(hoje: date) -> date:
    """A 12ª segunda para trás a partir da semana em curso (hoje 15/03/2030 -> 17/12/2029)."""
    return segunda_da_semana(hoje) - timedelta(weeks=JANELA_SEMANAS)


def estado_do_periodo(escopo: str, inicio: date, hoje: date) -> str:
    """`chave_invalida` (não é segunda), `em_curso` (alguma semana com `domingo >= hoje`), `fora_da_janela` ou `fechada`."""
    if inicio.weekday() != 0:
        return CHAVE_INVALIDA
    if semanas_do_periodo(escopo, inicio)[-1].domingo >= hoje:
        return EM_CURSO
    if inicio < primeira_segunda_da_janela(hoje):
        return FORA_DA_JANELA
    return FECHADA


def periodos_fechados(escopo: str, hoje: date) -> list[Periodo]:
    """Os períodos fechados da janela, o mais recente primeiro (a quinzena só com as duas semanas dentro da janela)."""
    if escopo not in _SEMANAS_DO_ESCOPO:
        return []  # treino (adendo 25: `periodos[] = []`) ou escopo desconhecido: nenhum período
    ultima = segunda_da_semana(hoje) - timedelta(weeks=1)
    primeira = primeira_segunda_da_janela(hoje)
    n = _SEMANAS_DO_ESCOPO[escopo]
    inicio = ultima - timedelta(weeks=n - 1)
    saida: list[Periodo] = []
    while inicio >= primeira:
        saida.append(Periodo(escopo, inicio))
        inicio -= timedelta(weeks=1)
    return saida


def ultimo_periodo_fechado(escopo: str, hoje: date) -> Periodo | None:
    """O período do `GET` sem `periodo_inicio`: a última semana fechada, ou a quinzena que termina nela. `None` para `treino` ou escopo desconhecido."""
    lista = periodos_fechados(escopo, hoje)
    return lista[0] if lista else None


def data_no_periodo(dia: date, escopo: str, inicio: date) -> bool:
    return inicio <= dia <= semanas_do_periodo(escopo, inicio)[-1].domingo


def semana_da_data(dia: date, escopo: str, inicio: date) -> int | None:
    """Número da semana (1 ou 2) do período em que a data local cai; `None` fora dele."""
    for n, s in enumerate(semanas_do_periodo(escopo, inicio), start=1):
        if s.segunda <= dia <= s.domingo:
            return n
    return None


def atividade_no_periodo(inicio_utc: datetime, fuso_min: int | None, escopo: str, inicio: date) -> bool:
    """A atividade é do período pela data local dela, no fuso dela (ADR 0003): vale na troca do horário de verão."""
    return data_no_periodo(data_local(inicio_utc, fuso_min), escopo, inicio)


def periodo_texto(escopo: str, inicio: date, hoje: date) -> str:
    """"Semana de 17/11 a 23/11"; com o ano ("17/11/25") quando alguma data do período não é do ano de `hoje`."""
    fim = semanas_do_periodo(escopo, inicio)[-1].domingo
    formato = _FORMATO_SEM_ANO if inicio.year == hoje.year and fim.year == hoje.year else _FORMATO_COM_ANO
    return f"{_ROTULO[escopo]} de {inicio.strftime(formato)} a {fim.strftime(formato)}"


def alvo_texto(escopo: str, inicio: date, hoje: date) -> str:
    """O `alvo_texto` de um período é o próprio `periodo_texto` (o do treino, "Corrida · ter, 25/11", não nasce aqui)."""
    return periodo_texto(escopo, inicio, hoje)


def validar_alvo(escopo: str | None, atividade_id: int | None, periodo_inicio: date | None) -> None:
    """`alvo_invalido`: o alvo é `treino` + `atividade_id`, ou `semana`/`quinzena` + `periodo_inicio`; incompleto ou misturado não vale."""
    if escopo == "treino":
        ok = atividade_id is not None and periodo_inicio is None
    elif escopo in ESCOPOS:
        ok = periodo_inicio is not None and atividade_id is None
    else:
        ok = False
    if not ok:
        raise ErroDePeriodo(ALVO_INVALIDO, "alvo inválido")


def validar_periodo(escopo: str, inicio: date, hoje: date, permitir_fora_da_janela: bool = False) -> Periodo:
    """`periodo_invalido`: não começa na segunda, está em curso ou fora da janela. `permitir_fora_da_janela` é o `GET` do
    professor com texto dele guardado (a rota decide); em curso e fora da segunda nunca passam."""
    estado = estado_do_periodo(escopo, inicio, hoje)
    if estado == CHAVE_INVALIDA:
        raise ErroDePeriodo(PERIODO_INVALIDO, "o período deve começar numa segunda-feira")
    if estado == EM_CURSO:
        raise ErroDePeriodo(PERIODO_INVALIDO, "o período ainda não terminou")
    if estado == FORA_DA_JANELA and not permitir_fora_da_janela:
        raise ErroDePeriodo(PERIODO_INVALIDO, "o período está fora das últimas 12 semanas")
    return Periodo(escopo, inicio)
