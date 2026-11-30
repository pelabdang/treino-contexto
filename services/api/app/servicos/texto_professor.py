"""Textos prontos em forma NEUTRA para as rotas do professor (#723, ficha do aluno; ADR 0018, item 6).

Os servicos do atleta escrevem para o atleta ("Seu condicionamento está em 40", "dentro do seu normal", "Você registrou dor neste treino.").
O professor reusa esses servicos (mesmos numeros, mesma conta), mas nao pode ler segunda pessoa sobre o aluno. Aqui o texto sai neutro
("O condicionamento do aluno está em 40", "dentro do normal do aluno", "O aluno registrou dor neste treino.") **so nas rotas do professor**:
os textos do atleta nao mudam e nenhum calculo muda.

Regras (so palavras, sem tocar em numero): `Você` vira `O aluno`; `seu/sua/seus/suas X` vira `o/a/os/as X do aluno`, com a preposicao
quando ha (`do seu normal` vira `do normal do aluno`, `no seu perfil` vira `no perfil do aluno`). Nao mexe no que o aluno ESCREVEU
(`observacao_texto` e o `texto` do check-in) nem o texto do feedback (da IA ou escrito pelo professor): sao textos escritos por alguem e
uma reescrita automatica poderia mudar o sentido; saem como foram escritos. Decisao do Theo, #724.
"""

from __future__ import annotations

import re
from typing import Any

# O que alguem escreveu nao se reescreve.
CAMPOS_DO_ALUNO = frozenset({"observacao_texto"})
_TEXTOS_ESCRITOS = (("checkin", "texto"), ("feedback", "texto"))  # o texto do check-in e o do feedback: de quem os escreveu

_GENERO = {"seu": ("o",), "sua": ("a",), "seus": ("os",), "suas": ("as",)}

# preposicao/artigo opcional + possessivo + palavra: "do seu normal", "o seu histórico", "sua fadiga" (a palavra e a coisa possuida)
# adjetivo antes do substantivo: "seus últimos dias" -> "os últimos dias do aluno" (a coisa possuida sao as duas palavras)
_ANTES = r"(?:últim[oa]s?|primeir[oa]s?|outr[oa]s?|mesm[oa]s?|próxim[oa]s?)"
_POSSESSIVO = re.compile(
    rf"\b(?:(do|da|dos|das|no|na|nos|nas|ao|à|o|a|os|as) )?(seu|sua|seus|suas) ((?:{_ANTES} )?[\wÀ-ÿ-]+)", re.IGNORECASE)
_VOCE = re.compile(r"\bVocê\b")


def _inicio_de_frase(texto: str, pos: int) -> bool:
    antes = texto[:pos].rstrip()
    return antes == "" or antes[-1] in ".!?"


def _neutro_da_frase(frase: str) -> str:
    """O primeiro possessivo da frase vira "do aluno"; os seguintes so perdem o possessivo (o sujeito ja esta dito e a frase nao incha):
    "Sua fadiga (4) esta acima do seu condicionamento (3)" -> "A fadiga do aluno (4) esta acima do condicionamento (3)"."""
    # A frase da forma ("Sua fadiga (4) esta acima do seu condicionamento (3): ...") ja diz de quem fala (e o 140 do Resumo e curto): sem "do aluno".
    n = 1 if frase.startswith("Sua fadiga (") else 0

    def troca(m: re.Match[str]) -> str:
        nonlocal n
        prep, poss, palavra = m.group(1), m.group(2).lower(), m.group(3)
        artigo = _GENERO[poss][0]
        n += 1
        if n == 1:
            saida = f"{prep} {palavra} do aluno" if prep else f"{artigo} {palavra} do aluno"
            if not prep and (_inicio_de_frase(frase, m.start()) or m.group(2)[0].isupper()):
                saida = saida[0].upper() + saida[1:]
            elif prep and prep[0].isupper():
                saida = saida[0].upper() + saida[1:]
            return saida
        # a partir do segundo: sem possessivo ("do seu normal" -> "do normal"; "seus ultimos dias" -> "os ultimos dias")
        saida = f"{prep} {palavra}" if prep else f"{artigo} {palavra}"
        if _inicio_de_frase(frase, m.start()) or (prep is None and m.group(2)[0].isupper()) or (prep and prep[0].isupper()):
            saida = saida[0].upper() + saida[1:]
        return saida

    return _POSSESSIVO.sub(troca, frase)


def neutro(texto: str) -> str:
    """O mesmo texto em forma neutra para o professor. Sem possessivo nem "Você", devolve igual."""
    texto = _VOCE.sub("O aluno", texto)
    frases = re.split(r"(?<=[.!?]) ", texto)
    return " ".join(_neutro_da_frase(f) for f in frases)


def neutralizar(valor: Any, caminho: tuple[str, ...] = ()) -> Any:
    """Aplica `neutro` a todo texto de um corpo JSON (dict, lista, str), menos o que o aluno escreveu."""
    if isinstance(valor, str):
        return valor if caminho[-1:] and caminho[-1] in CAMPOS_DO_ALUNO or caminho[-2:] in _TEXTOS_ESCRITOS else neutro(valor)
    if isinstance(valor, list):
        return [neutralizar(v, caminho) for v in valor]
    if isinstance(valor, dict):
        return {k: neutralizar(v, (*caminho, k)) for k, v in valor.items()}
    return valor
