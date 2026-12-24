"""Checagens do texto da IA de semana e quinzena: `checagens_periodo@5` (issue #815; ADR 0019, item 7; adendo 25 da ADR 0004, "Regras da ciência").

Função pura: sem banco, sem rede, sem IA, sem log. Confere o texto contra o pacote `fatos_periodo@1` e devolve se foi aprovado e, se não, só os
**códigos** dos motivos (nunca o texto nem o termo que reprovou). **Reusa** as funções e as listas da `checagens_feedback` (`checagens.py`):
número só do pacote e com a unidade, número por extenso, diagnóstico, culpa, promessa, causa afirmada, conselho, quem fala, nome fora do pacote.
Mudar uma lista de lá sobe as duas versões (a regra da 0017). O rascunho do professor usa as mesmas peças no ramo de período da
`checagens_rascunho` (`checagens_rascunho.py`).

O que é só do período:
- **Forma:** 3 a 6 linhas, até 140 caracteres cada, até 900 no total, sem Markdown. **`@4` (#916):** com o bloco `recuperacao`, o teto de linhas é 6 mais o
  número de medidas do bloco (cada medida tem a sua linha, regra do adendo 3; a rodada da #901 reprovou 2 de 4 por 7 linhas). O teto de 140 por linha e de 900 no total não mudou.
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

VERSAO = "checagens_periodo@5"
PREFIXO_DO_PACOTE = "fatos_periodo@"

LINHAS_MIN, LINHAS_MAX = 3, 6  # ADR 0019, item 7
LINHA_MAX_CARACTERES = 140
TEXTO_MAX_CARACTERES = 900

SIGLAS_DA_FORMA = frozenset({"CTL", "ATL", "TSB"})  # lista local: `checagens.SIGLAS_PERMITIDAS` não muda
MENOS = "−"

# Os códigos da `checagens_feedback` mais os dois da recuperação do período (`@3`, #894, adendo 3 da ADR 0019, seção 4, itens 5 e 7).
MOTIVOS = (*fb.MOTIVOS, "recuperacao_outra_comparacao", "recuperacao_comenta_falta")

_SIGLA = re.compile(r"(?<!\w)(?:CTL|ATL|TSB)(?!\w)", re.IGNORECASE)
_TSB = re.compile(r"(?<!\w)tsb(?!\w)[^\d\n]{0,30}?([+-])?(\d+,\d)(?:\s+(acima|abaixo)(?!\w))?")
_DATA = re.compile(r"\d{4}-\d{2}-\d{2}|(?<![\d,.])\d{1,2}/\d{1,2}(?:/\d{2,4})?(?![\d])")
_LINHA_DE_RECUPERACAO = re.compile(r"\s*(sono|vfc|fc de repouso):")
_DOR = re.compile(r"(?<!\w)(dor|dores|doer|doi|doloroso|dolorosa|dolorido|dolorida)(?!\w)")


# `@4` (#916): palavras comuns que o texto de período escreve com inicial maiúscula como rótulo ("Sono:", "Recuperação:", "Forma:"); não são nome próprio.
_ROTULOS_COMUNS = re.compile(r"(?<![\w-])(Sono|Recuperação|Forma|Carga|Treinos?|Semanas?|Quinzena|Dor|Check-ins?)(?![\w-])")
_RECUPERACAO_SUBSTANTIVO = re.compile(r"(?<!\w)recuperacao(?!\w)")


def sem_rotulos_comuns(texto: str) -> str:
    """`@4`: a inicial minúscula nos rótulos comuns, para a regra de nome próprio (maiúscula fora do começo de frase) não ler "; Sono: ..." como nome."""
    return _ROTULOS_COMUNS.sub(lambda m: m.group(1)[0].lower() + m.group(1)[1:], texto)


def plano_para_linguagem(plano: str) -> str:
    """`@4`: "recuperação" é o substantivo da seção (e está na lista de conselho do feedback de treino, onde significa "foque na recuperação"). No período
    o substantivo sozinho não é conselho; o conselho de verdade ("priorize", "descanse", "recomendo") segue reprovando."""
    return _RECUPERACAO_SUBSTANTIVO.sub("rec", plano)


_JULGA_A_RECUPERACAO = ("boa recuperacao", "ma recuperacao", "recuperacao boa", "recuperacao ruim", "bem recuperado", "mal recuperado", "recuperado")


def recuperacao_sem_medida(plano: str, pacote: Mapping[str, Any]) -> set[str]:
    """`@4`: "recuperação" deixou de ser conselho (ver `plano_para_linguagem`); em troca, fora das frases de sono, VFC e FC de repouso ela não pode julgar
    ("boa recuperação") nem aparecer sem medida no pacote (`recuperacao_sem_pacote`)."""
    achados: set[str] = set()
    if fb._tem_termo(plano, _JULGA_A_RECUPERACAO):
        achados.add("linguagem_julgamento")
    if _RECUPERACAO_SUBSTANTIVO.search(plano) and not ((pacote.get("recuperacao") or {}).get("medidas")):
        achados.add("recuperacao_sem_pacote")
    return achados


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
    # A linha da recuperação no formato do adendo 3 ("Sono: 7 h 3 min por noite (...), dentro do normal de 7 h 15 min.", a frase fixa de poucas
    # noites) é um rótulo seguido de valores, sem verbo, por desenho: não reprova por `forma_sem_verbo` (`@3`, #894). As outras linhas, sim.
    if "forma_sem_verbo" in motivos and all(fb._tem_verbo(x) or _LINHA_DE_RECUPERACAO.match(fb._plano(rotulo_fc_repouso(x))) for x in linhas):
        motivos.discard("forma_sem_verbo")
    if not LINHAS_MIN <= len(linhas) <= LINHAS_MAX + len((pacote.get("recuperacao") or {}).get("medidas") or []):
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
    achados = (forma(texto, linhas, pacote) | recuperacao(linhas, pacote) | fb._concordancia(plano)
               | fb._clima_estado(fb._mascarar_rotulos(plano, pacote), pacote) | numeros(pacote, texto, plano)
               | fb._linguagem(texto, plano_para_linguagem(plano), pacote) | sem_elogio(plano, pacote) | dor_e_atalhos(plano, pacote, True)
               | siglas(texto, pacote) | recuperacao_sem_medida(plano, pacote))
    if fb._nome_proprio(sem_rotulos_comuns(trocar_siglas(texto, pacote))):
        achados.add("nome_fora_do_pacote")
    motivos = tuple(m for m in MOTIVOS if m in achados)
    return fb.Resultado(aprovado=not motivos, motivos=motivos)


def checar(pacote: Mapping[str, Any], texto: str) -> str | None:
    """Forma injetável como a `checagens.checar`: ``None`` se aprovado; senão **um** código (o primeiro de MOTIVOS). Nunca o texto."""
    r = checar_texto(pacote, texto)
    return None if r.aprovado else r.motivos[0]


# ------------------------------------------------------------------ recuperação do período (`@3`, #894; adendo 3 da ADR 0019, seção 4)
# Todas as listas abaixo valem só nas frases que falam de sono, VFC ou FC de repouso (as demais frases do texto não são tocadas), comparadas sem
# acento e sem diferença de maiúscula, como palavra inteira. Escolha nossa, sem artigo. Mudar uma lista sobe `VERSAO`.
REC_JULGAMENTO_PERIODO = (
    "boa recuperacao", "ma recuperacao", "recuperacao boa", "recuperacao ruim", "ruim", "ruins", "boa", "bom", "otimo", "otima", "excelente",
    "preocupante", "ideal", "insuficiente", "saudavel", "fadiga", "estresse", "doenca", "overtraining", "sobretreino", "melhor", "pior",
    "mal dormido", "mal dormiu", "dormiu mal", "dormiu bem", "noite ruim", "noite boa", "sono ruim", "sono bom", "bem recuperado", "mal recuperado",
    "recuperado", "descansado", "cansado", "vfc baixa", "vfc alta", "fc de repouso alta", "fc de repouso baixa",
)
REC_CAUSA_PERIODO = (
    "por causa", "porque", "explica", "explicam", "explicou", "reflexo", "reflete", "refletiu", "consequencia", "por isso", "devido", "efeito",
    "influenciou", "influencia", "afetou", "impactou", "pesou", "contribuiu", "resultado de", "gracas a", "se deve", "pois", "ja que",
)
# Uma noite só ou um dia: o período não tem datas, dias da semana nem noite individual.
REC_OUTRO_DIA_PERIODO = (
    "ontem", "anteontem", "hoje", "noite anterior", "ultima noite", "na noite", "numa noite", "uma noite", "essa noite", "esta noite", "dormiu",
    "dormiram", "segunda", "terca", "quarta", "quinta", "sexta", "sabado", "domingo", "segunda-feira", "terca-feira", "quarta-feira",
    "quinta-feira", "sexta-feira", "fim de semana",
)
REC_OUTRA_COMPARACAO = (
    "semana passada", "semana anterior", "quinzena passada", "quinzena anterior", "periodo anterior", "mes passado", "em relacao a",
    "em relacao ao", "comparado com", "comparada com", "comparado a", "melhorou", "piorou", "subiu", "caiu", "aumentou", "diminuiu", "cresceu",
    "recuperou", "mais que", "menos que", "mais do que", "menos do que", "tendencia",
)
REC_COMENTA_FALTA = (
    "dormiu pouco", "pouco sono", "nao usou", "sem usar", "esqueceu", "nao colocou", "relogio", "aparelho", "nao dormiu", "como so", "so houve",
    "houve so", "poucas noites", "dados insuficientes", "falta de dado", "faltaram", "faltou",
)
# Vocabulário de outra medida na mesma frase: a recuperação não divide a frase com o resultado do treino nem com a carga (o "reflexo" é causa).
REC_MISTURA_PERIODO = (
    *fb.REC_MISTURA, "treino", "treinos", "corrida", "corridas", "natacao", "ciclismo", "longo", "longos", "leve", "leves", "intervalado",
    "intervalados", "ctl", "atl", "tsb", "forma", "check-in", "checkin", "dor", "tipo", "tipos",
)
_MEDIDA_DA_PALAVRA = {"fc de repouso": "fc_repouso", "vfc": "vfc", "sono": "sono", "dormiu": "sono", "dormiram": "sono"}
_ROTULO = {"sono": "Sono", "vfc": "VFC", "fc_repouso": "FC de repouso"}
_UNIDADES = {"sono": ("h", "min"), "vfc": ("ms",), "fc_repouso": ("bpm",)}
_COMPARACAO_DO_PERIODO = re.compile(r"(?<!\w)(abaixo|acima|dentro) d[oa] (?:seu )?normal(?!\w)")
_NUMERO_COM_UNIDADE = re.compile(r"(?<![\w,.])(\d+(?:,\d+)?)\s?(h|min|ms|bpm)(?!\w)")
_NOITES = re.compile(r"(?<![\w,.])(\d+)(?: de (\d+))? noites?(?!\w)")  # `@4`: "N de T noites" confere os dois números


_FC_REPOUSO_VARIANTE = re.compile(r"(?<!\w)fc\s+(?:de\s+|em\s+)?repouso(?!\w)", re.IGNORECASE)


def rotulo_fc_repouso(linha: str) -> str:
    """`@5` (#924): "FC repouso" e "FC em repouso" valem como "FC de repouso" (a mesma medida) para as regras da recuperação; sem isso a frase
    escapava da conferência de número e direção (rodada da #923). Só a leitura; o texto original segue para a forma (tamanho de linha)."""
    return _FC_REPOUSO_VARIANTE.sub("FC de repouso", linha)


def frase_poucas_noites(medida: str, n: int, total: int, escopo: str) -> str:
    """A frase fixa de `poucas_noites` (adendo 3, seção 2): "Sono: 3 de 7 noites com dado nesta semana; sem comparação com o normal."."""
    return f"{_ROTULO[medida]}: {n} de {total} noites com dado nesta {'quinzena' if escopo == 'quinzena' else 'semana'}; sem comparação com o normal."


def frase_poucas_noites_cortada(medida: str, n: int, total: int, escopo: str) -> str:
    """`@5` (#924): a frase fixa cortada antes do "; sem comparação com o normal" ("Sono: 3 de 7 noites com dado nesta semana."). Passa só assim: n e total
    do pacote, sem valor, direção, comparação nem comentário; qualquer palavra ou número a mais cai nas regras de sempre."""
    return frase_poucas_noites(medida, n, total, escopo).split(";")[0] + "."


def _numeros_do_texto_da_medida(m: Mapping[str, Any]) -> set[tuple[str, str]]:
    achados: set[tuple[str, str]] = set()
    for chave in ("valor_texto", "normal_texto", "diferenca_texto"):
        achados |= set(_NUMERO_COM_UNIDADE.findall(m.get(chave) or ""))
    return achados


def _separar_no_ponto_e_virgula(frase: str, pacote: Mapping[str, Any]) -> list[str]:
    """`@4` (#916): o ";" separa a parte que fala de sono, VFC ou FC de repouso da que não fala ("...26,00 km; Sono: ..."), para a medida não dividir a frase
    com o treino. O ";" que continua a mesma medida (a frase pronta de `poucas_noites`, "...; sem comparação com o normal"; "...; não usou o relógio")
    não separa: o que vem depois dele segue na frase da medida e é conferido com ela."""
    partes = re.split(r";\s+", frase)
    saida = [partes[0]]
    for parte in partes[1:]:
        if fb._e_linha_rec(parte, pacote) and not fb._e_linha_rec(saida[-1], pacote):
            saida.append(parte)
        else:
            saida[-1] += "; " + parte
    return saida


def _poucas_noites_tolerada(mascarada: str, medidas: Mapping[str, Mapping[str, Any]]) -> bool:
    """`@4` (#916): a frase de `poucas_noites` com outras palavras, desde que diga só o que a frase pronta diz: UMA medida (a que está em `poucas_noites`),
    "N de T noites" com o `n` e o `total` do pacote, "sem comparação com o normal", nenhum outro número e nenhuma direção (abaixo, acima, dentro). O modelo
    reescreveu a frase pronta na rodada da #901; a proteção (nada de valor, de comparação nem de comentário sobre a falta) fica nas outras regras."""
    chaves = {_MEDIDA_DA_PALAVRA[m.group(1)] for m in fb._MEDIDA_NA_FRASE.finditer(mascarada)}
    if len(chaves) != 1:
        return False
    m = medidas.get(next(iter(chaves)))
    if m is None or m.get("estado") != "poucas_noites":
        return False
    if not re.search(rf"(?<![\w,.]){m['n']} de {m['total']} noites?(?!\w)", mascarada) or "sem comparacao com o normal" not in mascarada:
        return False
    numeros = re.findall(r"\d+(?:,\d+)?", mascarada)
    return sorted(numeros) == sorted([str(m["n"]), str(m["total"])]) and not fb._COMPARACAO.search(mascarada)


def recuperacao(linhas: list[str], pacote: Mapping[str, Any]) -> set[str]:
    """Sono, VFC e FC de repouso do período no texto (adendo 3 da ADR 0019, seção 4; `checagens_periodo@5`). Só as frases que falam das
    três medidas são tocadas; o pacote é o bloco `recuperacao` do `fatos_periodo@2` (`medidas[]` com `medida`, `estado`, `n`, `total`, `*_texto`).

    1. Sem o bloco, ou com ele `sem_dado`, ou medida que o bloco não traz (`sem_dado`): citar reprova (`recuperacao_sem_pacote`).
    2. Causa, julgamento (e termo clínico), outra comparação, uma noite ou um dia, comentar a falta e outra medida na mesma frase: um código cada.
    3. Número e direção do pacote: o valor, o normal e a diferença são os `*_texto` **da própria medida** (a duração do sono não pode ser dita
       como VFC) e a contagem de noites é `n` ou `total`; a direção só "abaixo/acima/dentro do normal" e igual ao estado; `aprendendo` e
       `poucas_noites` não comparam. `poucas_noites` só pela frase fixa; `aprendendo` diz que ainda não há o normal.
    A frase fixa de `poucas_noites` é conferida palavra por palavra e vale uma vez por medida. **`@4` (#916):** a frase de `poucas_noites` com outras
    palavras também passa se tiver só uma medida, o "N de T noites" do pacote, "sem comparação com o normal" e nenhum outro número nem direção
    (`_poucas_noites_tolerada`); o ";" separa a parte da medida da parte do treino (`_separar_no_ponto_e_virgula`), para a medida não dividir a frase com o treino."""
    bloco = pacote.get("recuperacao") or {}
    medidas = {m.get("medida"): m for m in bloco.get("medidas") or []}
    escopo = (pacote.get("periodo") or {}).get("escopo", "semana")
    fixas = {fb._plano(f(c, m["n"], m["total"], escopo)).rstrip("."): c
             for c, m in medidas.items() if m.get("estado") == "poucas_noites" for f in (frase_poucas_noites, frase_poucas_noites_cortada)}
    motivos: set[str] = set()
    citou_aprendendo = False
    linhas = [rotulo_fc_repouso(x) for x in linhas]
    frases = [y for linha in linhas for x in re.split(r"(?<=[.!?])\s+", linha) for y in _separar_no_ponto_e_virgula(x, pacote) if y.strip()]
    for frase in frases:
        plano = fb._plano(frase)
        if not fb._e_linha_rec(frase, pacote):
            continue
        sem_ponto = plano.strip().rstrip(".")
        if sem_ponto in fixas:
            medida_fixa = fixas[sem_ponto]  # a frase fixa (inteira ou cortada, `@5`) vale uma vez por medida; o que sobra dela é conferido abaixo
            fixas = {k: v for k, v in fixas.items() if v != medida_fixa}
            continue
        mascarada = fb._mascarar_rotulos(plano, pacote)
        if not medidas:
            motivos.add("recuperacao_sem_pacote")  # sem recuperação no pacote, sem recuperação no texto
            continue
        tolerada = _poucas_noites_tolerada(mascarada, medidas)
        if fb._tem_termo(mascarada, REC_CAUSA_PERIODO):
            motivos.add("linguagem_causa")
        if fb._tem_termo(mascarada, REC_JULGAMENTO_PERIODO):
            motivos.add("linguagem_julgamento")
        if fb._tem_termo(mascarada, REC_OUTRO_DIA_PERIODO) or _DATA.search(frase):
            motivos.add("recuperacao_outro_dia")
        if fb._tem_termo(mascarada, REC_OUTRA_COMPARACAO):
            motivos.add("recuperacao_outra_comparacao")
        if fb._tem_termo(mascarada, tuple(t for t in REC_COMENTA_FALTA if not (tolerada and t == "poucas noites"))):
            motivos.add("recuperacao_comenta_falta")
        sobra = mascarada.replace("fc de repouso", " ")
        if fb._tem_termo(sobra, REC_MISTURA_PERIODO) or re.search(r"\d\s?°\s?c|/km|pontos|\bua\b", sobra):
            motivos.add("recuperacao_mistura")
        if len(fb._COMPARACAO.findall(mascarada)) != len(_COMPARACAO_DO_PERIODO.findall(mascarada)):
            motivos.add("recuperacao_forma")  # só "abaixo/acima/dentro do normal"
        if tolerada:
            continue  # a frase de `poucas_noites` dita com outras palavras: só n, total e "sem comparação com o normal" (as demais regras já rodaram)
        marcas = list(fb._MEDIDA_NA_FRASE.finditer(mascarada))
        for i, mt in enumerate(marcas):
            fim = marcas[i + 1].start() if i + 1 < len(marcas) else len(mascarada)
            trecho = mascarada[mt.start():fim]
            chave = _MEDIDA_DA_PALAVRA[mt.group(1)]
            m = medidas.get(chave)
            if m is None:  # medida sem_dado (ou fora do pacote): nem se cita
                motivos.add("recuperacao_sem_pacote")
                continue
            estado = m.get("estado")
            achadas = set(fb._COMPARACAO.findall(trecho))
            if estado in ("abaixo", "acima", "dentro"):
                if achadas - {estado}:
                    motivos.add("recuperacao_forma")  # direção invertida
            else:  # aprendendo e poucas_noites não comparam; poucas_noites nem tem o que dizer fora da frase fixa
                if achadas or estado == "poucas_noites":
                    motivos.add("recuperacao_forma")
            citou_aprendendo = citou_aprendendo or estado == "aprendendo"
            permitidos = _numeros_do_texto_da_medida(m)
            for numero, unidade in _NUMERO_COM_UNIDADE.findall(trecho):
                if unidade not in _UNIDADES[chave]:
                    motivos.add("recuperacao_mistura")  # a duração do sono dita como VFC, a VFC em bpm...
                elif (numero, unidade) not in permitidos:
                    motivos.add("numero_fora_do_pacote")
            if any(int(n) not in (m.get("n"), m.get("total")) for par in _NOITES.findall(trecho) for n in par if n):  # "3 de 7 noites": os dois números
                motivos.add("numero_fora_do_pacote")
    if citou_aprendendo and not re.search(r"aprendendo|sem o normal|sem normal", fb._plano(" ".join(linhas))):
        motivos.add("recuperacao_sem_aprendendo")  # citou medida aprendendo: tem de dizer que ainda não há o normal
    return motivos
