"""Pacote de fatos `fatos_periodo@2` (issues #816 e #893; ADR 0019, item 6; adendo 25 da ADR 0004): a única coisa que o provedor de LLM recebe
sobre uma semana ou uma quinzena fechada. Serve ao rascunho do professor e ao "Gerar feedback da IA" do atleta.

Função pura: sem banco, sem rede, sem IA, sem relógio. Recebe o que o código **já calculou** (os treinos do período já com a `carga@2`, a
carga pela PSE, os estados da `linha_base@3`, a semana-padrão vigente e a forma da `serie_carga@2`) e devolve um dicionário com os
fatos e os textos prontos (`*_texto`), com as mesmas funções de texto que a API já usa. **Não faz conta nova, não afirma causa.** Quem monta a
entrada a partir do banco é a P1.6; quem decide o `pedido_grande_demais` é quem chama (o pacote nunca é cortado).

**Nunca entra no pacote:** datas (só "semana 1" e "semana 2"), nomes, ids, posição, arquivo, a observação do check-in (nem o fato de
existir), a mediana numérica, o MAD, o `z`, o desvio, a série das noites, a data de qualquer noite e os estágios do sono. A recuperação (sono, VFC e FC
de repouso do período, adendo 3 da ADR 0019) entra só pelo bloco `recuperacao`, de uma **lista fechada de campos** (ver `_recuperacao`). Por construção: a função lê
da entrada só os atributos listados nas dataclasses abaixo (como `fatos_treino`); o resto do objeto é ignorado.

**Blocos independentes** (ADR 0019, adendo 3, seção 7): cada bloco tem a sua função em `BLOCOS`, e a ordem das chaves é `ORDEM_DAS_CHAVES`. A
`recuperacao` (`fatos_periodo@2`) entra depois de `checkins`; os blocos existentes não mudaram.

Fonte: regra própria do projeto, sem artigo (ADR 0013, "Fontes"; ADR 0019, item 6). Mudar campo, unidade, estado ou o que fica de fora
exige subir ``VERSAO``. Campos, ordem das chaves e exemplos em docs/metricas/fatos-periodo.md.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

from app.llm.limites_feedback import PACOTE_MAX_CARACTERES
from app.metricas import recuperacao_periodo as rp
from app.metricas import serie_carga as sc
from app.servicos.carga_pse_leitura import duracao_pt, numero_pt
from app.servicos.carga_textos import numero_texto, tsb_texto
from app.servicos.distancia_texto import distancia_da_atividade

VERSAO = "fatos_periodo@2"
TIPOS_MAX = 3  # ADR 0019, item 6: entram os 3 tipos com mais treinos
SEMANA = "semana"
QUINZENA = "quinzena"
SEMANAS = {SEMANA: 1, QUINZENA: 2}

OK = "ok"
POUCOS_DIAS = "poucos_dias"
SEM_SERIE = "sem_serie"
SEM_SEMANA_PADRAO = "sem_semana_padrao"
SEM_DIFERENCA = "sem diferença"  # diferença zero depois de arredondar (decisão da #816; o adendo 25 só traz "acima" e "abaixo")

# Atalhos do check-in (ADR 0012, item 2): só estes vão ao pacote, como contagem. `dor` nunca como texto livre.
ATALHOS = ("dor", "cansaco", "sono_ruim", "calor", "trabalho_estresse")
_ESTADOS_DA_MEDIDA = ("dentro", "fora", "aprendendo")  # `sem_valor` não conta (não é medida)


@dataclass(frozen=True)
class MedidaNormal:
    """Uma métrica do treino na `linha_base@3`: `estado` e, em `fora`, o `diferenca_texto` da própria linha de base."""

    estado: str
    diferenca_texto: str | None = None


@dataclass(frozen=True)
class TreinoDoPeriodo:
    """Um treino do período. `semana` é 1 ou 2 (a data nunca entra). Em ordem cronológica na lista, para os textos saírem estáveis."""

    semana: int
    modalidade: str
    duracao_s: float
    distancia_m: float | None = None
    tipo: str | None = None  # `tipo_treino`; sem tipo o treino não entra em `normal` nem em `semana_padrao`
    carga: float | None = None  # `carga@2`, pontos; `None` = sem carga calculada
    carga_pse: float | None = None  # `carga_pse@1`, UA; `None` = sem check-in, sem PSE ou sem duração
    atalhos: Sequence[str] | None = None  # `None` = sem check-in; lista (talvez vazia) = com check-in
    medidas: Sequence[MedidaNormal] = ()


@dataclass(frozen=True)
class DiaDaForma:
    ctl: float
    atl: float
    tsb: float


@dataclass(frozen=True)
class FormaDoPeriodo:
    """A forma da `serie_carga@2` no domingo do período. Os números só valem em `ok`; `anterior` é o domingo anterior (ou `None`)."""

    estado: str  # ok | poucos_dias | sem_serie
    domingo: DiaDaForma | None = None
    anterior: DiaDaForma | None = None


@dataclass(frozen=True)
class EntradaDoPeriodo:
    escopo: str  # semana | quinzena
    treinos: Sequence[TreinoDoPeriodo]
    semana_padrao: Sequence[Sequence[str] | None]  # por semana: os tipos previstos (um por dia previsto, com repetição) ou `None`
    forma: FormaDoPeriodo | None = None  # `None` = como `sem_serie`
    recuperacao_periodo: rp.RecuperacaoPeriodo | None = None  # a `recuperacao_periodo@1`; `None` = sem o bloco (nada de recuperação vai ao pedido)


# ------------------------------------------------------------------ tipos que entram
def _ordem_dos_tipos(entrada: EntradaDoPeriodo) -> list[str]:
    """Os tipos do período (feitos ou previstos), do que tem mais treinos para o que tem menos; empate pelo nome."""
    feitos = Counter(t.tipo for t in entrada.treinos if t.tipo)
    previstos = {tipo for plano in entrada.semana_padrao if plano for tipo in plano}
    return sorted(set(feitos) | previstos, key=lambda tipo: (-feitos[tipo], tipo))


def _tipos_que_entram(entrada: EntradaDoPeriodo) -> tuple[list[str], int]:
    ordem = _ordem_dos_tipos(entrada)
    return ordem[:TIPOS_MAX], max(0, len(ordem) - TIPOS_MAX)


# ------------------------------------------------------------------ blocos
Contexto = tuple[EntradaDoPeriodo, list[str]]  # a entrada e os tipos que entram


def _soma(valores: Sequence[float | None]) -> float | None:
    """Ausência não é zero: sem nenhum valor, `None`."""
    presentes = [v for v in valores if v is not None]
    return float(sum(presentes)) if presentes else None


def _periodo(ctx: Contexto) -> dict[str, Any]:
    entrada, _ = ctx
    treinos = entrada.treinos
    modalidades = sorted({t.modalidade for t in treinos})

    def resumo(grupo: Sequence[TreinoDoPeriodo], modalidade: str | None) -> dict[str, Any]:
        distancia = _soma([t.distancia_m for t in grupo])
        return {"treinos": len(grupo), "duracao_texto": duracao_pt(sum(t.duracao_s for t in grupo) / 60),
                # a distância de modalidades diferentes não se soma: com mais de uma, o total vem `null`
                "distancia_texto": None if modalidade is None else distancia_da_atividade(modalidade, distancia)}

    total = resumo(treinos, modalidades[0] if len(modalidades) == 1 else None)
    por_modalidade = [{"modalidade": m, **resumo(g, m)}
                      for m, g in sorted(((m, [t for t in treinos if t.modalidade == m]) for m in modalidades),
                                         key=lambda x: (-len(x[1]), x[0]))]
    return {"escopo": entrada.escopo, "semanas": SEMANAS[entrada.escopo], "treinos": total["treinos"],
            "duracao_texto": total["duracao_texto"], "distancia_texto": total["distancia_texto"], "por_modalidade": por_modalidade}


def _semana_padrao(ctx: Contexto) -> list[dict[str, Any]]:
    entrada, entram = ctx
    saida = []
    for n, plano in enumerate(entrada.semana_padrao, start=1):
        if not plano:
            saida.append({"semana": n, "estado": SEM_SEMANA_PADRAO})  # sem `tipos`
            continue
        previstos = Counter(plano)
        feitos = Counter(t.tipo for t in entrada.treinos if t.semana == n and t.tipo)
        ordem = [tipo for tipo in dict.fromkeys(plano) if tipo in entram]  # a ordem da própria semana-padrão
        saida.append({"semana": n, "estado": OK,
                      "tipos": [{"tipo": tipo, "previsto": previstos[tipo], "feito": feitos[tipo]} for tipo in ordem]})
    return saida


def _normal(ctx: Contexto) -> list[dict[str, Any]]:
    """Conta medidas, não treinos. Treino sem tipo não entra; tipo sem nenhuma medida também não."""
    entrada, entram = ctx
    saida = []
    for tipo in entram:
        n = {"dentro": 0, "fora": 0, "aprendendo": 0}
        fora_textos: list[str] = []
        for t in (t for t in entrada.treinos if t.tipo == tipo):
            for m in t.medidas:
                if m.estado in _ESTADOS_DA_MEDIDA:
                    n[m.estado] += 1
                    if m.estado == "fora" and m.diferenca_texto:
                        fora_textos.append(m.diferenca_texto)
        if sum(n.values()):
            saida.append({"tipo": tipo, **n, "fora_textos": fora_textos})
    return saida


def _carga_da_semana(treinos: Sequence[TreinoDoPeriodo]) -> dict[str, Any]:
    """Carga e carga pela PSE em campos separados, nunca somadas entre si. `null` sem nenhum treino com o dado; o contador só
    existe quando maior que 0 e conta os treinos sem carga em **pontos** (adendo 25, ajuste 4)."""
    carga = _soma([t.carga for t in treinos])
    pse = _soma([t.carga_pse for t in treinos])
    entrada: dict[str, Any] = {"carga_texto": None if carga is None else f"{numero_texto(carga)} pontos",
                               "carga_pse_texto": None if pse is None else f"{numero_pt(pse)} UA"}
    sem_carga = sum(t.carga is None for t in treinos)
    if sem_carga > 0:
        entrada["treinos_sem_carga"] = sem_carga
    return entrada


def _carga(ctx: Contexto) -> dict[str, Any]:
    entrada, _ = ctx
    semanas = [_carga_da_semana([t for t in entrada.treinos if t.semana == n]) for n in range(1, SEMANAS[entrada.escopo] + 1)]
    if entrada.escopo == SEMANA:
        return semanas[0]
    return {"semanas": [{"semana": n, **s} for n, s in enumerate(semanas, start=1)]}


def diferenca_texto(atual: float, anterior: float) -> str:
    """"2,0 acima" / "8,0 abaixo" (1 casa, vírgula). Diferença zero **depois de arredondar** a 1 casa: "sem diferença" (decisão da #816)."""
    d = round(round(atual, 1) - round(anterior, 1), 1)
    if d == 0:
        return SEM_DIFERENCA
    return f"{numero_texto(abs(d))} {'acima' if d > 0 else 'abaixo'}"


def _forma(ctx: Contexto) -> dict[str, Any]:
    f = ctx[0].forma
    estado = SEM_SERIE if f is None else f.estado
    if estado not in (OK, POUCOS_DIAS, SEM_SERIE):
        raise ValueError(f"estado da forma desconhecido: {estado!r}")
    saida: dict[str, Any] = {"versao": sc.VERSAO, "estado": estado}
    if estado != OK:  # os números só saem em `ok`, mesmo que venham na entrada
        return saida
    d, a = f.domingo, f.anterior
    if d is None:
        raise ValueError("forma `ok` sem o domingo")
    saida.update(ctl_texto=numero_texto(d.ctl), atl_texto=numero_texto(d.atl), tsb_texto=tsb_texto(d.tsb),
                 # sem o domingo anterior na série (primeira semana depois do aprendizado): a diferença não existe, `null`
                 diferenca_ctl_texto=None if a is None else diferenca_texto(d.ctl, a.ctl),
                 diferenca_atl_texto=None if a is None else diferenca_texto(d.atl, a.atl),
                 diferenca_tsb_texto=None if a is None else diferenca_texto(d.tsb, a.tsb))
    return saida


def _checkins(ctx: Contexto) -> dict[str, Any]:
    """Quantos treinos têm check-in e quantos não, e a contagem dos atalhos. Nunca a observação, nem o fato de existir."""
    treinos = ctx[0].treinos
    contagem = Counter(a for t in treinos for a in set(t.atalhos or ()) if a in ATALHOS)
    return {"com": sum(t.atalhos is not None for t in treinos), "sem": sum(t.atalhos is None for t in treinos),
            "atalhos": {a: contagem[a] for a in sorted(contagem)}}


# Campos que a recuperação leva ao pedido, em lista fechada: nunca `valor`, `mediana`, `desvio`, `z` nem data (adendo 3, seção 1).
CAMPOS_DA_MEDIDA = ("medida", "estado", "n", "total", "valor_texto", "normal_texto", "diferenca_texto")


def _recuperacao(ctx: Contexto) -> dict[str, Any] | None:
    """Sono, VFC e FC de repouso do período (adendo 3 da ADR 0019). Por medida só `CAMPOS_DA_MEDIDA`: o estado, `n` (noites com valor), `total`
    (noites do período) e os `*_texto` que o estado comporta; campo sem texto é omitido. A medida `sem_dado` **não aparece** (citá-la é proibido);
    `poucas_noites` traz só `n` e `total` (sem valor nem comparação); `aprendendo` traz o `valor_texto`; `dentro`, o `valor_texto` e o `normal_texto`;
    `abaixo` e `acima`, também a `diferenca_texto`. Bloco `sem_dado` (calculado, sem nenhuma noite): `{"estado": "sem_dado", "medidas": []}`.
    **Sem a entrada (`None`) o bloco não existe**: nem a chave vai ao pedido (é assim que a recuperação fica de fora até a P4 ligá-la)."""
    r = ctx[0].recuperacao_periodo
    if r is None:
        return None
    if r.estado == rp.SEM_DADO:
        return {"estado": rp.SEM_DADO, "medidas": []}
    medidas = []
    for m in r.medidas:
        if m.estado == rp.SEM_DADO:
            continue
        bruto = {"medida": m.chave, "estado": m.estado, "n": m.n, "total": m.total, "valor_texto": m.valor_texto,
                 "normal_texto": m.normal_texto, "diferenca_texto": m.diferenca_texto}
        medidas.append({c: bruto[c] for c in CAMPOS_DA_MEDIDA if bruto[c] is not None})
    return {"estado": r.estado, "medidas": medidas}


# Cada bloco com a sua função; a ordem das chaves do pacote é a desta lista.
BLOCOS: tuple[tuple[str, Callable[[Contexto], Any]], ...] = (
    ("periodo", _periodo),
    ("semana_padrao", _semana_padrao),
    ("normal", _normal),
    ("carga", _carga),
    ("forma", _forma),
    ("checkins", _checkins),
    ("recuperacao", _recuperacao),
)
ORDEM_DAS_CHAVES = ("versao", *(nome for nome, _ in BLOCOS), "tipos_omitidos")


def _validar(entrada: EntradaDoPeriodo) -> None:
    if entrada.escopo not in SEMANAS:
        raise ValueError("escopo deve ser semana ou quinzena")
    n = SEMANAS[entrada.escopo]
    if len(entrada.semana_padrao) != n:
        raise ValueError("a semana-padrão precisa de uma entrada por semana do período")
    if entrada.recuperacao_periodo is not None and entrada.recuperacao_periodo.total_noites != rp.DIAS_POR_SEMANA * n:
        raise ValueError("a recuperação precisa ser do mesmo escopo do período (7 noites na semana, 14 na quinzena)")
    if any(not 1 <= t.semana <= n for t in entrada.treinos):
        raise ValueError("treino fora das semanas do período")


def fatos_periodo(entrada: EntradaDoPeriodo) -> dict[str, Any] | None:
    """O pacote `fatos_periodo@1`, ou ``None`` quando o período não tem treino (não há resumo, ADR 0019, item 6).

    Chaves na ordem de ``ORDEM_DAS_CHAVES``; `tipos_omitidos` só quando maior que 0. Nada é alterado na entrada."""
    _validar(entrada)
    if not entrada.treinos:
        return None
    entram, omitidos = _tipos_que_entram(entrada)
    ctx: Contexto = (entrada, entram)
    pacote: dict[str, Any] = {"versao": VERSAO, **{nome: v for nome, funcao in BLOCOS if (v := funcao(ctx)) is not None}}
    if omitidos > 0:
        pacote["tipos_omitidos"] = omitidos
    return pacote


# ------------------------------------------------------------------ tamanho
def compacto(pacote: dict[str, Any]) -> str:
    """O JSON compacto que vai ao provedor e é medido contra o teto."""
    return json.dumps(pacote, ensure_ascii=False, separators=(",", ":"))


def tamanho(pacote: dict[str, Any]) -> int:
    return len(compacto(pacote))


def cabe(pacote: dict[str, Any]) -> bool:
    """Dentro do teto de 3.500 caracteres. Se não cabe, quem chama responde `pedido_grande_demais`; o pacote nunca é cortado."""
    return tamanho(pacote) <= PACOTE_MAX_CARACTERES


__all__ = ["ATALHOS", "CAMPOS_DA_MEDIDA", "BLOCOS", "ORDEM_DAS_CHAVES", "VERSAO", "DiaDaForma", "EntradaDoPeriodo", "FormaDoPeriodo",
           "MedidaNormal", "TreinoDoPeriodo", "cabe", "compacto", "diferenca_texto", "fatos_periodo", "tamanho"]
