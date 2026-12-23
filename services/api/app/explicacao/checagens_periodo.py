"""Checagens do texto da IA de semana e quinzena: `checagens_periodo@2` (issue #815; ADR 0019, item 7; adendo 25 da ADR 0004, "Regras da ciência").

Função pura: sem banco, sem rede, sem IA, sem log. Confere o texto contra o pacote `fatos_periodo@1` e devolve se foi aprovado e, se não, só os
**códigos** dos motivos (nunca o texto nem o termo que reprovou). **Reusa** as funções e as listas da `checagens_feedback` (`checagens.py`):
número só do pacote e com a unidade, número por extenso, diagnóstico, culpa, promessa, causa afirmada, conselho, quem fala, nome fora do pacote.
Mudar uma lista de lá sobe as duas versões (a regra da 0017). O rascunho do professor usa as mesmas peças no ramo de período da
`checagens_rascunho` (`checagens_rascunho.py`).

O que é só do período:
- **Forma:** 3 a 6 linhas, até 140 caracteres cada, até 900 no total, sem Markdown.
- **Sem elogio**, na IA e no rascunho: o pacote de período não traz fato que sustente um elogio.
- **Dor:** N é exatamente `checkins.atalhos.dor`. Com N, a frase "Você registrou dor em 1 treino." ou "em N treinos." (obrigatória no texto da IA,
  opcional no rascunho), sem parte do corpo e sem conselho; sem o atalho, nenhuma menção. Os outros atalhos também se leem de `checkins.atalhos`.
- **CTL, ATL e TSB:** siglas permitidas só com `forma.estado = ok` (lista local; `checagens.SIGLAS_PERMITIDAS` não muda). Com `poucos_dias` ou
  `sem_serie`, ou sem o bloco, reprovam (`nome_fora_do_pacote`). Quem cita o TSB traz o `tsb_texto` com o sinal ("-" vale no lugar de "−"),
  senão `numero_fora_do_pacote`; o "N acima/abaixo" do `diferenca_tsb_texto` também vale. "fadiga" continua reprovando por diagnóstico.
- **Ausência não é zero:** "0 pontos" ou "0 UA" só passa se o pacote traz esse zero medido; carga `null` não vira zero.
- **Datas:** o pacote não tem datas; "18/02" ou "2030-02-18" reprova (`numero_fora_do_pacote`).

Limitações: a checagem não pega o valor do CTL trocado com o do ATL (nem o TSB que não vem logo depois da sigla); "gostei" e outros elogios fora
da lista passam. Fonte: regra própria do projeto, sem artigo. Nota: docs/metricas/checagens-periodo.md.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from app.explicacao import checagens as fb

VERSAO = "checagens_periodo@2"
PREFIXO_DO_PACOTE = "fatos_periodo@"

LINHAS_MIN, LINHAS_MAX = 3, 6  # ADR 0019, item 7
LINHA_MAX_CARACTERES = 140
TEXTO_MAX_CARACTERES = 900

SIGLAS_DA_FORMA = frozenset({"CTL", "ATL", "TSB"})  # lista local: `checagens.SIGLAS_PERMITIDAS` não muda
MENOS = "−"

MOTIVOS = fb.MOTIVOS  # os mesmos códigos da `checagens_feedback`

_SIGLA = re.compile(r"(?<!\w)(?:CTL|ATL|TSB)(?!\w)", re.IGNORECASE)
_TSB = re.compile(r"(?<!\w)tsb(?!\w)[^\d\n]{0,30}?([+-])?(\d+,\d)(?:\s+(acima|abaixo)(?!\w))?")
_DATA = re.compile(r"\d{4}-\d{2}-\d{2}|(?<![\d,.])\d{1,2}/\d{1,2}(?:/\d{2,4})?(?![\d])")
_DOR = re.compile(r"(?<!\w)(dor|dores|doer|doi|doloroso|dolorosa|dolorido|dolorida)(?!\w)")


def e_periodo(pacote: Mapping[str, Any]) -> bool:
    return str(pacote.get("versao", "")).startswith(PREFIXO_DO_PACOTE)


def frase_dor(n: int) -> str:
    """A frase fixa do adendo 25 para o aluno: "Você registrou dor em 1 treino." / "em N treinos."."""
    return "Você registrou dor em 1 treino." if n == 1 else f"Você registrou dor em {n} treinos."


def _atalhos(pacote: Mapping[str, Any]) -> dict[str, int]:
    return {k: v for k, v in ((pacote.get("checkins") or {}).get("atalhos") or {}).items() if v}


def dor_do_pacote(pacote: Mapping[str, Any]) -> int:
    """N: exatamente `checkins.atalhos.dor` (0 sem o atalho)."""
    return int(_atalhos(pacote).get("dor", 0))


def forma_ok(pacote: Mapping[str, Any]) -> bool:
    return (pacote.get("forma") or {}).get("estado") == "ok"


def trocar_siglas(texto: str, pacote: Mapping[str, Any]) -> str:
    """Com `forma.estado = ok`, CTL, ATL e TSB não são nomes próprios (a lista da `checagens_feedback` só conhece FC, PSE, UA, VFC e °C);
    fora do `ok` ficam no texto e `checagens._nome_proprio` as reprova."""
    return _SIGLA.sub("x", texto) if forma_ok(pacote) else texto


def siglas(texto: str, pacote: Mapping[str, Any]) -> set[str]:
    """CTL, ATL e TSB com a forma fora do `ok` (ou sem o bloco `forma`): `nome_fora_do_pacote`, em qualquer caixa."""
    return {"nome_fora_do_pacote"} if not forma_ok(pacote) and _SIGLA.search(texto) else set()


def _normal(tsb: str | None) -> str | None:
    return None if tsb is None else tsb.replace(MENOS, "-")


def _tsb_com_sinal(pacote: Mapping[str, Any], texto: str) -> set[str]:
    """O número depois da sigla TSB é o `tsb_texto` com o sinal ("-" vale pelo "−"; zero é "0,0", sem sinal) ou a diferença do
    `diferenca_tsb_texto` ("4,0 abaixo"). Sem sinal, com o sinal trocado ou com outro valor: `numero_fora_do_pacote`."""
    forma = pacote.get("forma") or {}
    esperado = _normal(forma.get("tsb_texto"))
    diferenca = forma.get("diferenca_tsb_texto")
    t = texto.casefold().replace(MENOS, "-")
    for sinal, numero, direcao in _TSB.findall(t):
        if direcao and diferenca == f"{numero} {direcao}":
            continue
        if esperado is not None and f"{sinal}{numero}" == esperado:
            continue
        return {"numero_fora_do_pacote"}
    return set()


def _zero_de_ausencia(pacote: Mapping[str, Any], texto: str) -> set[str]:
    """Ausência não é zero: "0 pontos" ou "0 UA" só passa se o pacote traz esse zero (medido), com o mesmo texto e a mesma unidade."""
    pares: set[tuple[str, str]] = set()
    fb._coletar(pacote, pares, set())
    for numero, unidade in fb._numeros_do_texto(texto):
        if unidade in ("pontos", "ua") and float(numero.replace(".", "").replace(",", ".")) == 0 and (numero, unidade) not in pares:
            return {"numero_fora_do_pacote"}
    return set()


def numeros(pacote: Mapping[str, Any], texto: str, plano: str) -> set[str]:
    """`checagens._numeros` mais as regras do período: TSB com sinal, zero de ausência e data."""
    achados = fb._numeros(pacote, texto, plano) | _tsb_com_sinal(pacote, texto) | _zero_de_ausencia(pacote, texto)
    if _DATA.search(texto):
        achados.add("numero_fora_do_pacote")
    return achados


def dor_e_atalhos(plano: str, pacote: Mapping[str, Any], dor_obrigatoria: bool) -> set[str]:
    """Dor e atalhos a partir de `checkins.atalhos`. Com N maior que 0: se falar de dor, só a frase fixa, uma vez e sem parte do corpo
    (`dor_regra`); `dor_obrigatoria` (texto da IA) exige a frase. Sem o atalho: nenhuma menção (`dor_nao_marcada`)."""
    atalhos = _atalhos(pacote)
    n = dor_do_pacote(pacote)
    palavras = len(_DOR.findall(plano))
    corpo = fb._tem_termo(plano, fb.PARTES_DO_CORPO)
    motivos: set[str] = set()
    if n > 0:
        tem_frase = fb._plano(frase_dor(n)) in plano
        if corpo or (palavras and (palavras != 1 or not tem_frase)) or (dor_obrigatoria and not tem_frase):
            motivos.add("dor_regra")
    else:
        if palavras:
            motivos.add("dor_nao_marcada")
        if corpo:
            motivos.add("nome_fora_do_pacote")
    if fb._tem_termo(plano, fb.CLIMA_FORA_DO_PACOTE):
        motivos.add("nome_fora_do_pacote")
    for atalho, termos in fb.TERMOS_DO_ATALHO.items():
        if atalho not in atalhos and fb._tem_termo(plano, termos):
            motivos.add("atalho_nao_marcado")
    return motivos


def sem_elogio(plano: str, pacote: Mapping[str, Any]) -> set[str]:
    """Semana e quinzena não têm elogio, nem com a linha de base (que o pacote de período não traz)."""
    return {"elogio_sem_fato"} if fb._tem_termo(fb._mascarar_rotulos(plano, pacote), fb.ELOGIO) else set()


def forma(texto: str, linhas: list[str], pacote: Mapping[str, Any]) -> set[str]:
    """3 a 6 linhas de até 140 caracteres, 900 no total; o resto (Markdown, linha sem verbo, conclusão e número repetidos) é o da `checagens_feedback`."""
    motivos = fb._forma(texto, linhas, pacote) - {"forma_linhas", "forma_tamanho_linha"}
    if not LINHAS_MIN <= len(linhas) <= LINHAS_MAX:
        motivos.add("forma_linhas")
    if len(texto) > TEXTO_MAX_CARACTERES or any(len(x) > LINHA_MAX_CARACTERES for x in linhas):
        motivos.add("forma_tamanho_linha")
    return motivos


def checar_texto(pacote: Mapping[str, Any], texto: str) -> fb.Resultado:
    """Confere `texto` contra o pacote `fatos_periodo@1`. Aprovado só se **nenhuma** checagem reprovar.

    1. Todo número do texto está no pacote (valor ou `*_texto`), com a mesma unidade; nada por extenso, nada de data, o TSB com o sinal, zero só se medido.
    2. Nenhum termo de diagnóstico, culpa, promessa, causa, conselho nem de quem fala; **nenhum elogio**.
    3. Forma: 3 a 6 linhas de até 140 caracteres (900 no total), sem Markdown.
    4. Dor: com o atalho, a frase fixa (obrigatória) e nada mais de dor, sem parte do corpo; sem o atalho, nada. Só se cita atalho marcado.
    5. CTL, ATL e TSB só com `forma.estado = ok`. Nada que não vem do pacote: nome próprio (maiúscula fora de começo de frase que não seja sigla).
    """
    linhas = [x for x in texto.split("\n") if x.strip()]
    plano = fb._plano(texto)
    achados = (forma(texto, linhas, pacote) | fb._recuperacao(linhas, pacote) | fb._concordancia(plano)
               | fb._clima_estado(fb._mascarar_rotulos(plano, pacote), pacote) | numeros(pacote, texto, plano)
               | fb._linguagem(texto, plano, pacote) | sem_elogio(plano, pacote) | dor_e_atalhos(plano, pacote, True)
               | siglas(texto, pacote))
    if fb._nome_proprio(trocar_siglas(texto, pacote)):
        achados.add("nome_fora_do_pacote")
    motivos = tuple(m for m in MOTIVOS if m in achados)
    return fb.Resultado(aprovado=not motivos, motivos=motivos)


def checar(pacote: Mapping[str, Any], texto: str) -> str | None:
    """Forma injetável como a `checagens.checar`: ``None`` se aprovado; senão **um** código (o primeiro de MOTIVOS). Nunca o texto."""
    r = checar_texto(pacote, texto)
    return None if r.aprovado else r.motivos[0]
