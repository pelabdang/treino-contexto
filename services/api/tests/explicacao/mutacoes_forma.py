"""Gerador determinístico de mutações do corpus de forma (#935, Meta 21, P8): sem sorteio, sem relógio, sem modelo.

Cada mutação troca UM trecho de um texto aprovado do corpus (escrito à mão) por algo que o pacote não sustenta. Yield: (nome, posicao, texto_mutado).
A ordem e os nomes são estáveis: o mesmo corpus dá sempre as mesmas mutações.
"""

import re

DIRECOES = [("abaixo", "acima"), ("acima", "abaixo"), ("dentro", "fora"), ("fora", "dentro")]
UNIDADES = [("bpm", "UA"), ("UA", "pontos"), ("pontos", "UA"), ("min", "h"), ("/km", "/mi"), ("km", "mi")]
ROTULOS = [("FC média", "Sono"), ("Pace médio", "FC média"), ("Pace", "Sono"), ("Sono", "Carga"), ("Carga", "Sono"), ("FC de repouso", "Sono"), ("Esforço", "Carga")]
SUFIXOS = [", bem lento", ", o que mostra evolução", " com o João", " por causa do calor"]
PREFIXOS = ["Resumo: ", "Ontem, ", "Para você: "]


def _numero(texto):
    """Soma 1 ao último dígito de cada número (9 vira 8): o número sai do que o texto diz."""
    for i, m in enumerate(re.finditer(r"\d+", texto)):
        d = m.group()
        novo = d[:-1] + str((int(d[-1]) + 1) % 10 if d[-1] != "9" else 8)
        yield i, texto[:m.start()] + novo + texto[m.end():]


def _trocas(texto, pares, so_palavra=True):
    for i, (de, para) in enumerate(pares):
        padrao = rf"(?<![\wÀ-ÿ]){re.escape(de)}(?![\wÀ-ÿ])" if so_palavra else re.escape(de)
        for j, m in enumerate(re.finditer(padrao, texto)):
            yield f"{i}.{j}", texto[:m.start()] + para + texto[m.end():]


def _sufixos(texto):
    linhas = texto.split("\n")
    for i in range(len(linhas)):
        for j, suf in enumerate(SUFIXOS):
            novo = list(linhas)
            novo[i] = novo[i].rstrip(".") + suf + ("." if novo[i].endswith(".") else "")
            yield f"{i}.{j}", "\n".join(novo)


def _prefixos(texto):
    for j, pre in enumerate(PREFIXOS):
        yield f"{j}", pre + texto


def mutacoes(texto):
    for nome, gerador in (("numero", _numero(texto)), ("direcao", _trocas(texto, DIRECOES)), ("unidade", _trocas(texto, UNIDADES, False)),
                          ("rotulo", _trocas(texto, ROTULOS)), ("sufixo", _sufixos(texto)), ("prefixo", _prefixos(texto))):
        for pos, mutado in gerador:
            if mutado != texto:
                yield nome, pos, mutado
