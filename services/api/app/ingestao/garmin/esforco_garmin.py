"""Regra `esforco_garmin@1` (adendo 2 da ADR 0012, item 3): esforco e sensacao do Garmin viram PSE e sensacao do check-in.

Funcoes puras, sem banco, sem log e sem erro por formato. Cada campo e independente. Sem arredondar e sem aproximar:
o que nao esta na escala exata e "fora da escala" e nao vira sugestao. O valor entra so como entrada; nada daqui o imprime.

- Esforco (`workout_rpe`, Borg CR10 vezes 10): inteiro multiplo de 10 entre 10 e 100 -> `pse = valor / 10`. `0` e ausente.
- Sensacao (`workout_feel`): 0, 25, 50, 75 ou 100 -> `sensacao = valor / 25 + 1`.
- Texto, booleano, NaN, infinito, `None`: ausente. Qualquer outro numero: fora da escala.
"""

from __future__ import annotations

import math
from typing import Literal

VERSAO = "esforco_garmin@1"
ORIGEM_FIT = "fit"

Estado = Literal["valido", "ausente", "fora_da_escala"]


def _numero(valor) -> float | None:
    """O valor como numero finito, ou `None` (texto, booleano, NaN, infinito, ausente)."""
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        return None
    if isinstance(valor, float) and not math.isfinite(valor):
        return None
    try:
        return float(valor)
    except OverflowError:  # inteiro com mais de 308 digitos: nunca erro por formato
        return None


def converter_esforco(valor) -> tuple[int | None, Estado]:
    """`(pse, estado)`: `pse` so quando o estado e `valido`."""
    n = _numero(valor)
    if n is None or n == 0:
        return None, "ausente"
    if n == int(n) and n % 10 == 0 and 10 <= n <= 100:
        return int(n) // 10, "valido"
    return None, "fora_da_escala"


def converter_sensacao(valor) -> tuple[int | None, Estado]:
    """`(sensacao, estado)`: `sensacao` so quando o estado e `valido`."""
    n = _numero(valor)
    if n is None:
        return None, "ausente"
    if n == int(n) and n % 25 == 0 and 0 <= n <= 100:
        return int(n) // 25 + 1, "valido"
    return None, "fora_da_escala"
