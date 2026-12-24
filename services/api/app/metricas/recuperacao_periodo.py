"""`recuperacao_periodo@1`: sono, VFC e FC de repouso de um período (semana ou quinzena) contra o normal do atleta
(issue #892, adendo 3 da ADR 0019, seções 1 a 3).

Função pura: sem banco, sem rede, sem IA. Regra, exemplos e limites em docs/metricas/recuperacao-periodo.md. Qualquer
mudança de janela, mínimo, piso, limite, medida ou da regra do período exige subir ``VERSAO``.

Fórmulas e fontes (as mesmas da ``recuperacao@1`` e da ``linha_base@2``, ADR 0011; a conta robusta é a de
``linha_base.medida_robusta``, reaproveitada):
  valor do período = mediana das noites do período com valor (par: média das duas do meio; arredonda-se só no texto);
  normal = mediana das 28 noites que terminam na véspera da primeira segunda do período; MAD = mediana(|x_i - normal|);
  desvio = max(1,4826 x MAD, 0,05 x |normal|) ;  z = (valor do período - normal) / desvio.
  Mediana e MAD no lugar de média e desvio padrão: Leys, C. et al. (2013), J. Exp. Soc. Psychol. 49(4):764-766.
  Constante 1,4826: Rousseeuw, P. J. e Croux, C. (1993), JASA 88(424):1273-1283. (Citações ainda a conferir nos textos.)
  Escolhas nossas, sem artigo e sem calibração: mínimo de mais da metade das noites do período com valor (4 de 7, 8 de 14),
  mínimo de 14 noites com valor no normal, janela de 28 noites, piso de 0,05 e limite 2,0. Não é limiar clínico: "abaixo" e
  "acima" são direção, nunca bom ou ruim.
"""

from __future__ import annotations

import statistics
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta

from app.metricas.linha_base import TOLERANCIA_Z, medida_robusta
from app.metricas.recuperacao import ABAIXO, ACIMA, APRENDENDO, DENTRO, MEDIDAS, SEM_DADO, Noite

VERSAO = "recuperacao_periodo@1"

POUCAS_NOITES = "poucas_noites"  # estado da medida e do bloco
OK = "ok"  # estado do bloco

DIAS_POR_SEMANA = 7
SEMANAS_VALIDAS = (1, 2)  # semana ou quinzena (duas semanas juntas, um valor só)


@dataclass(frozen=True)
class Parametros:
    janela_noites: int = 28  # escolha nossa (mesma da recuperacao@1)
    minimo_normal: int = 14  # noites com valor no normal, por medida (mesma da recuperacao@1)
    limite_fora: float = 2.0  # |z| >= 2,0: abaixo ou acima
    piso_rel: float = 0.05
    mad_escala: float = 1.4826
    # Mínimo no período: mais da metade das noites (4 de 7, 8 de 14); escolha nossa, ver ``minimo_do_periodo``.


PADRAO = Parametros()
# TOLERANCIA_Z (#917, #920): constante única, vem da linha_base; o limite |z| = 2,0 compara com esta folga, por causa do ponto flutuante


@dataclass(frozen=True)
class MedidaPeriodo:
    chave: str  # sono | vfc | fc_repouso
    estado: str  # sem_dado | poucas_noites | aprendendo | dentro | abaixo | acima
    n: int  # noites do período com valor desta medida
    total: int  # noites do período (7 ou 14)
    minimo: int  # mínimo de noites com valor (4 ou 8)
    valor: float | None = None  # mediana do período; None em sem_dado e poucas_noites
    n_normal: int = 0  # noites do normal com valor desta medida
    mediana: float | None = None  # o normal; só em dentro, abaixo e acima
    desvio: float | None = None
    z: float | None = None
    valor_texto: str | None = None  # "7 h 3 min", "43 ms", "60 bpm"
    normal_texto: str | None = None
    diferenca_texto: str | None = None  # só em abaixo e acima: "1 h abaixo", "5 ms abaixo", "8 bpm acima"


@dataclass(frozen=True)
class RecuperacaoPeriodo:
    versao: str
    estado: str  # ok | poucas_noites | sem_dado
    total_noites: int
    medidas: tuple[MedidaPeriodo, ...]  # sempre as três, na ordem sono, vfc, fc_repouso


def minimo_do_periodo(total_noites: int) -> int:
    """Mais da metade das noites do período: 4 de 7, 8 de 14 (escolha nossa, adendo 3, seção 2)."""
    return total_noites // 2 + 1


def _arred(x: float) -> int:
    """Arredonda a meio para cima, depois de calcular (a mediana de número par de noites é a média das duas do meio)."""
    return int(x + 0.5)


def _hm(segundos: float) -> str:
    """Duração em minutos inteiros: "7 h 3 min", "6 h", "45 min" (igual ao ``_hm`` do ``fatos_treino``)."""
    h, m = divmod(_arred(segundos / 60), 60)
    return f"{h} h" if h and not m else f"{h} h {m} min" if h else f"{m} min"


def _texto(chave: str, valor: float) -> str:
    return _hm(valor) if chave == "sono" else f"{_arred(valor)} {'ms' if chave == 'vfc' else 'bpm'}"


def _diferenca(chave: str, valor: float, normal: float, estado: str) -> str:
    """A conta é entre os valores **arredondados** (minuto, ms, bpm), como no treino."""
    if chave == "sono":
        dif = _hm(abs(_arred(normal / 60) - _arred(valor / 60)) * 60)
    else:
        dif = f"{abs(_arred(normal) - _arred(valor))} {'ms' if chave == 'vfc' else 'bpm'}"
    return f"{dif} {'abaixo' if estado == ABAIXO else 'acima'}"


def _medida(chave: str, periodo: Sequence[float], normal: Sequence[float], total: int, minimo: int,
            p: Parametros) -> MedidaPeriodo:
    n = len(periodo)
    base = {"chave": chave, "n": n, "total": total, "minimo": minimo, "n_normal": len(normal)}
    if n == 0:
        return MedidaPeriodo(estado=SEM_DADO, **{**base, "n_normal": 0})
    if n < minimo:  # sem valor e sem comparação: o pacote traz só n e o total
        return MedidaPeriodo(estado=POUCAS_NOITES, **base)
    valor = statistics.median(periodo)
    if len(normal) < p.minimo_normal:
        return MedidaPeriodo(estado=APRENDENDO, valor=valor, valor_texto=_texto(chave, valor), **base)
    mediana, desvio = medida_robusta(normal, p)
    z = (valor - mediana) / desvio
    # O limite pertence ao estado (|z| >= 2,0). Com uma tolerância de ponto flutuante (#917): o piso 0,05 x 48 dá 2,4000000000000004 e
    # (52,8 - 48) / 2,4 sai 1,9999999999999984, que é 2,0 na conta exata. Tolerância 1e-9, muito abaixo de qualquer diferença real (valores de 1 min, 1 ms, 1 bpm).
    limite = p.limite_fora - TOLERANCIA_Z
    estado = ABAIXO if z <= -limite else ACIMA if z >= limite else DENTRO
    return MedidaPeriodo(
        estado=estado, valor=valor, mediana=mediana, desvio=desvio, z=z, valor_texto=_texto(chave, valor),
        normal_texto=_texto(chave, mediana),
        diferenca_texto=_diferenca(chave, valor, mediana, estado) if estado in (ABAIXO, ACIMA) else None, **base)


def recuperacao_periodo(primeira_segunda: date, semanas: int, noites: Sequence[Noite],
                        p: Parametros = PADRAO) -> RecuperacaoPeriodo:
    """Sono, VFC e FC de repouso do período, cada um contra o normal do próprio atleta (adendo 3 da ADR 0019).

    ``primeira_segunda`` é a segunda-feira que abre o período; ``semanas`` é 1 (semana, 7 noites) ou 2 (quinzena, 14
    noites, juntas). ``noites`` são as linhas de ``recuperacao_dia`` (``Noite.noite`` = data local de acordar); pode trazer
    mais do que o necessário, só entram as do período (``primeira_segunda`` até o domingo do fim) e as 28 que terminam
    na véspera de ``primeira_segunda`` (o período nunca entra no próprio normal; na quinzena as duas semanas ficam fora).
    A noite de domingo para segunda é do período seguinte: a de segunda é a data de acordar.

    Por medida (cada uma é independente): nenhuma noite com valor, ``sem_dado``; menos de ``minimo_do_periodo`` (4 de 7, 8
    de 14), ``poucas_noites`` (sem valor e sem comparação); normal com menos de 14 noites com valor, ``aprendendo`` (traz
    o valor); senão ``dentro``, ``abaixo`` ou ``acima`` pelo ``z`` (``|z| >= 2,0`` pertence a abaixo/acima).
    Bloco: ``ok`` se ao menos uma medida tem valor (aprendendo, dentro, abaixo ou acima); ``poucas_noites`` se há noites
    com valor mas nenhuma medida chega ao mínimo; ``sem_dado`` se nenhuma medida tem noite alguma (sem relógio, sem busca ou
    período anterior à primeira noite gravada).
    """
    if semanas not in SEMANAS_VALIDAS:
        raise ValueError(f"semanas deve ser 1 ou 2, veio {semanas}")
    if primeira_segunda.weekday() != 0:
        raise ValueError("primeira_segunda deve ser uma segunda-feira")
    total = DIAS_POR_SEMANA * semanas
    minimo = minimo_do_periodo(total)
    fim = primeira_segunda + timedelta(days=total - 1)
    desde = primeira_segunda - timedelta(days=p.janela_noites)
    vespera = primeira_segunda - timedelta(days=1)
    no_periodo = [n for n in noites if primeira_segunda <= n.noite <= fim]
    no_normal = [n for n in noites if desde <= n.noite <= vespera]
    medidas = []
    for chave in MEDIDAS:
        valores = [v for v in (n.valor(chave) for n in no_periodo) if v is not None]
        base = [v for v in (n.valor(chave) for n in no_normal) if v is not None]
        medidas.append(_medida(chave, valores, base, total, minimo, p))
    estados = {m.estado for m in medidas}
    if estados & {APRENDENDO, DENTRO, ABAIXO, ACIMA}:
        estado = OK
    elif POUCAS_NOITES in estados:
        estado = POUCAS_NOITES
    else:
        estado = SEM_DADO
    return RecuperacaoPeriodo(VERSAO, estado, total, tuple(medidas))
