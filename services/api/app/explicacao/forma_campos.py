"""Leitor de campos da linha de feedback (Meta 21, P5, #932): função pura, sem banco, sem rede, sem log, só `re` e a stdlib.

Lê UMA linha (ou um parágrafo) como sequência de campos (rótulo, medida, valor, contagem, direção, comparação, ausência) e devolve o que
reconheceu, o que sobrou sem ser campo e o que o pacote não sustenta. Desenho: ADR 0013, adendo 7 (seções 2 a 5); tabela de sinônimos na seção 5.
Fonte: regra própria do projeto, sem artigo. AINDA NÃO ESTÁ LIGADO às checagens (a ligação é a P6, #933): nenhuma checagem nem versão muda.

Leitura em quatro passos (adendo 7, seção 2): (1) normaliza (minúsculo, sem acento, índices preservados); (2) segmenta: cada rótulo abre um
grupo que vai até o próximo rótulo ou o fim da frase, e os valores do grupo são conferidos contra a medida do rótulo; (3) confere cada campo
contra o pacote da MESMA medida; (4) resto: as palavras fora dos campos e do conectivo (lista fechada) são a `sobra`.

Os dois códigos novos de reprovação são definidos aqui (adendo 7, seção 3):
- `forma_sobra_fora_dos_campos`: linha sem verbo, com rótulo, em que sobra palavra de conteúdo ("Pace: 5:44/km, bem lento").
- `forma_campo_nao_sustentado`: valor, contagem, direção, comparação, período ou ausência que o pacote não sustenta (valor de outra medida,
  `esforço 11`, `n de T` que não bate, direção contra o estado, "Nenhuma carga" com carga no pacote, medida fora do pacote).
O código `forma_sem_verbo` NÃO é daqui: segue sendo da checagem de hoje (adendo 7, seção 3, último parágrafo).
"""

import re
import unicodedata
from dataclasses import dataclass, field

VERSAO = "forma_campos@2"
SOBRA_FORA_DOS_CAMPOS = "forma_sobra_fora_dos_campos"
CAMPO_NAO_SUSTENTADO = "forma_campo_nao_sustentado"
MOTIVOS = (SOBRA_FORA_DOS_CAMPOS, CAMPO_NAO_SUSTENTADO)


@dataclass(frozen=True)
class Campo:
    tipo: str  # rotulo | valor | contagem | direcao | comparacao | ausencia | periodo | parentese
    medida: str | None  # a medida do grupo (ou do rótulo); None se o campo está fora de qualquer grupo
    texto: str  # o trecho da linha, como foi escrito
    inicio: int
    fim: int
    sustentado: bool | None = None  # None: o campo não tem o que conferir (só rótulo presente, conectivo, grupo ausente)


@dataclass(frozen=True)
class Leitura:
    campos: tuple[Campo, ...]
    sobra: tuple[str, ...]  # palavras de conteúdo fora dos campos e do conectivo, como escritas
    motivos: tuple[str, ...]  # subconjunto de MOTIVOS, sem repetição
    tem_rotulo: bool
    tem_verbo: bool  # verbo de ligação da lista fechada (informativo: a checagem de hoje decide com as listas dela)
    linha_de_campos: bool  # tem rótulo e nada sobra
    aprova_sem_verbo: bool  # as cinco condições da seção 3 (ou "há poucos dias de histórico" sustentado): passa sem verbo

    def nao_sustentados(self) -> tuple[Campo, ...]:
        return tuple(c for c in self.campos if c.sustentado is False)


# --------------------------------------------------------------------------------------------------------------------------------------
# Tabelas (adendo 7, seção 5; mudar qualquer uma sobe a versão)
# --------------------------------------------------------------------------------------------------------------------------------------
_B = r"(?<![a-z0-9])"
_E = r"(?![a-z0-9])"
_ROTULOS = (  # (regex, medida); do mais longo para o mais curto
    (r"carga\s+por\s+hora", "carga_por_hora"),
    (r"carga\s+pela\s+pse", "carga_ua"),
    (r"(?<![\d,.])(?<![\d,.]\s)ua\s+pela\s+pse", "carga_ua"),  # "UA pela PSE" como rótulo; depois de número é só a unidade
    (r"carga\s+em\s+pontos", "carga_pontos"),
    (r"carga\s+em\s+ua", "carga_ua"),
    (r"carga", "carga"),  # "Carga" sozinha resolve pela unidade (pontos ou UA)
    (r"fc\s+(?:do|no|de)\s+melhor\s+tiro", "fc_melhor_tiro"),  # @2 (#952): o rótulo do intervalado, antes de "pace" e "FC média"
    (r"pace\s+do\s+melhor\s+tiro|melhor\s+pace|melhor\s+tiro", "melhor_pace"),
    (r"pace(?:\s+medio)?", "pace"),
    (r"fc\s+media", "fc_media"),
    (r"fc\s+(?:de\s+|em\s+)?repouso", "fc_repouso"),
    (r"vfc", "vfc"),
    (r"sono(?!\s+ruim)|dormiu|dormiram", "sono"),  # "sono ruim" é atalho do check-in, não a medida
    (r"esforco", "esforco"),
    (r"sensacao(?!\s+termica)", "sensacao"),  # "sensação térmica" é do clima, não do check-in
    (r"ctl", "ctl"),
    (r"atl", "atl"),
    (r"tsb", "tsb"),
    (r"forma", "forma"),
    *((rf"(?:(?<=^)|(?<=[;.]\s)|(?<=[;.]))(?:(?:os|as|nos|nas|dos|das)\s+)?{plural}(?=\s*:|\s+previsto)", f"tipo:{tipo}") for plural, tipo in (  # @2 (#952): todos os tipos da semana padrão, não só "Leves"
        (r"leves?", "leve"), (r"moderados?", "moderado"), (r"longos?", "longo"), (r"intervalados?", "intervalado"), (r"fartleks?", "fartlek"))),
)
_ROTULO_RE = tuple((re.compile(_B + r + _E), m) for r, m in _ROTULOS)
_RECUPERACAO = frozenset({"sono", "vfc", "fc_repouso"})
_CARGAS = frozenset({"carga", "carga_pontos", "carga_ua", "carga_por_hora"})

# Conectivo: lista fechada e curta, sem palavra de conteúdo (nada de adjetivo, advérbio nem verbo de opinião). Entrar aqui sobe a versão.
_CONECTIVOS = frozenset({
    "a", "as", "o", "os", "um", "uma", "de", "da", "do", "das", "dos", "em", "na", "no", "nas", "nos", "e", "com", "sobre", "nesta", "neste",
    "nessa", "nesse", "pela", "pelo", "por", "ao", "seu", "sua", "seus", "suas",
    "pse", "ua", "pontos", "bpm", "ms", "km", "min",
    "h", "m", "hora", "normal", "mediana", "historico", "dado",
})
_VERBOS = frozenset({  # os verbos de ligação de `checagens.VERBOS`, sem importar o módulo (o leitor é isolado)
    "e", "sao", "era", "eram", "foi", "foram", "esta", "estao", "esteve", "estiveram", "tem", "tem", "teve", "tiveram", "houve", "fica", "ficam",
    "ficou", "ficaram", "marcou", "marcaram", "registrou", "registraram", "aparece", "aparecem", "apareceu", "apareceram", "soma", "somam",
    "somou", "somaram", "vale", "valem", "durou", "duraram", "fez", "fizeram", "corresponde", "equivale", "representa", "manteve",
    "mantiveram", "ocorreu", "ocorreram", "aconteceu", "ficando", "existe", "existem", "consta", "constam", "falta", "faltam", "traz", "trazem",
    "possui", "possuem", "inclui", "incluem", "contem", "indica", "indicam", "dormiu", "dormiram",
})
_PRETERITO = re.compile(r"^[a-z]{3,}(ou|eu|iu|aram|eram|iram)$")
# O que a checagem de hoje aceita sem verbo na lista (`_ABERTURA_DESCRITIVA`, "Sem ...", "Não há ...", "Ainda aprendendo ..."): conta como verbo aqui,
# para que "sobra" só reprove a linha que o caminho de hoje também reprovaria. "Nenhuma ..." NÃO entra: é a frase que a leitura por campos resolve.
_ABERTURA = re.compile(r"^(?:sem\s|nao\s+(?:ha|consta)|.*aprendendo|(?:natacao|ciclismo|corrida|treino\b[^,]*)\b.* com fc media de \d+ bpm\.?$)")
_ABRE = frozenset({"sobre", "a", "o", "as", "os", "no", "na", "nos", "nas"})

_NUM = r"[+-]?\d{1,3}(?:\.\d{3})+(?:,\d+)?|[+-]?\d+(?:,\d+)?"
_VALOR = re.compile(
    r"(?<![\w.,:/])(?:\d+\s?h(?:\s?\d+\s?min)?(?![a-z0-9])|\d+:\d\d/km|"
    rf"(?:{_NUM})(?:\s?(?:pontos/h|pontos|ua|bpm|ms|km/h|km|min|m|°c|s/km)(?![a-z0-9/])|%)?)"
)
_C_DE = re.compile(r"(?<![\w.,:/])(\d+)\s+de\s+(\d+)(?:\s+(noites?|treinos?|semanas?|dias?))?(?:\s+com\s+dado)?" + _E)
_C_UNID = re.compile(r"(?<![\w.,:/])(\d+)\s+(treinos?|noites?|semanas?)(?:\s+leves?)?(?:\s+com\s+dado)?" + _E)
_C_PREVFEITO = re.compile(_B + r"(previsto|feito)\s+(\d+)" + _E)
_C_SEMANA_N = re.compile(_B + r"semanas?\s+(\d+)" + _E)
_PERIODO = re.compile(_B + r"nest[ae]\s+(semana|quinzena|treino)" + _E)
_POR_NOITE = re.compile(_B + r"por\s+noite" + _E)
_DIRECAO = re.compile(_B + r"(?:(abaixo|acima|dentro|fora)(?:\s+d[oa]\s+(?:seu\s+|sua\s+)?normal)?|perto\s+d[ao]\s+mediana)" + _E)
_COMPARACAO = re.compile(_B + r"(mediana|normal)" + _E)
_AMBOS = re.compile(_B + r"(?:ambos|ambas)" + _E)
_HISTORICO = re.compile(_B + r"(?:(ha)\s+)?(?:so\s+)?poucos\s+dias\s+de\s+(?:historico|dado)s?(?:\s+para\s+calcular\s+a\s+forma)?" + _E)
_SEM_COMPARACAO = re.compile(
    _B + r"(?:(?:ainda\s+)?(?:nao\s+ha|sem)\s+comparacao(?:\s+com\s+(?:o|a)\s+(?:seu\s+|sua\s+)?(?:normal|historico|mediana))?"
    r"|ainda\s+sem\s+(?:o\s+)?(?:seu\s+)?normal(?:\s+para\s+comparar)?)" + _E)
_SEM_DADO_DA_NOITE = re.compile(_B + r"sem\s+dado\s+de\s+sono,\s*vfc\s+e\s+fc\s+de\s+repouso\s+da\s+noite\s+anterior" + _E)
_NADA_A_RELATAR = re.compile(_B + r"nada\s+a\s+relatar" + _E)
_APRENDENDO = re.compile(_B + r"aprendendo" + _E)
_QUANTIFICADOR = re.compile(_B + r"(?:nao\s+ha|nao\s+constam?|nenhum[a]?|sem)" + _E)
_PARENTESE = re.compile(r"\s*\(([^)]*)\)")
_FIM_DE_FRASE = re.compile(r"[.!?](?=\s|$)")
_ATALHOS_COMUNS = ("dor", "cansaco", "calor")


def _plano(s: str) -> str:
    """Minúsculo e sem acento, com o MESMO comprimento do original (os índices dos campos valem para a linha escrita)."""
    return "".join("-" if c in "−–" else unicodedata.normalize("NFD", c)[0].lower() for c in s)  # "−" do TSB vale como "-"


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", _plano(s)).strip()


# --------------------------------------------------------------------------------------------------------------------------------------
# O pacote lido por medida: o que cada medida diz, no formato do `fatos_treino` e do `fatos_periodo`
# --------------------------------------------------------------------------------------------------------------------------------------
@dataclass
class _Medida:
    textos: set[str]  # valor, normal/mediana e diferença da PRÓPRIA medida (já normalizados)
    estado: str | None = None  # dentro | fora | abaixo | acima | aprendendo | poucas_noites | sem_dado | None
    pares: set[tuple[int, int]] | None = None  # (n, T) da própria medida
    contagens: set[int] | None = None  # "N noites"/"N treinos" que a medida sustenta
    comparacao: bool = False  # a medida traz com o que comparar (normal ou mediana)
    ausente: bool = False  # o pacote DIZ que a medida não tem valor
    unidade_par: str | None = None  # unidade que o "n de T" da medida admite ("noite" na recuperação, "treino" na linha de base)
    valores: set[str] | None = None  # o valor da medida (o primeiro número do grupo); None: só `textos`
    comparacoes: set[str] | None = None  # o normal ou a mediana ("normal de 52 bpm", "mediana de 5:48/km")
    diferencas: set[str] | None = None  # a diferença ("8 bpm" de "8 bpm acima", "26 s/km" de "26 s/km mais lento")
    diferenca: str | None = None  # a diferença da linha de base ("11 bpm acima", "26 s/km mais lento"), sem acento
    parentese: set[str] | None = None  # texto entre parênteses permitido depois do valor (esforço, sensação)


@dataclass
class _Mundo:
    medidas: dict[str, _Medida]
    contexto: set[str]  # duração, distância, temperatura: valores sem rótulo de medida, conferidos contra o pacote
    treinos: set[int]  # "N treinos" genérico
    sem_carga: set[int]
    atalhos: dict[str, int]
    semanas: set[int]
    n_semanas: int
    escopo: str | None
    ha_pouco_historico: bool  # o pacote diz "poucos dias de histórico" (forma, aprendendo ou poucas noites)
    sem_comparacao: bool  # o pacote não traz com o que comparar (sem tipo, sem linha de base, aprendendo)
    nada_a_relatar: bool | None
    pares_por_tipo: dict[str, set[tuple[int, int]]]
    pares_gerais: set[tuple[int, int]]
    rec_sem_dado: bool = False  # o bloco da recuperação diz `sem_dado` (a frase fixa "Sem dado de sono, VFC e FC de repouso da noite anterior.")
    por_semana: dict[int, set[str]] = field(default_factory=dict)  # texto de carga de cada semana ("semana 1", "semana 2")
    eh_periodo: bool = False
    com_checkin: set[int] = field(default_factory=set)  # "2 treinos com check-in"
    sem_checkin: set[int] = field(default_factory=set)  # "1 treino sem check-in"


def _papeis(medida: "_Medida", x: dict) -> None:
    medida.valores, medida.comparacoes, medida.diferencas = _textos(x.get("valor_texto")), _textos(x.get("normal_texto")), _textos(x.get("diferenca_texto"))


def _sem_direcao(t: str) -> str:
    return re.sub(r"\s+(?:abaixo|acima|(?:mais|menos)\s+[a-z]+)$", "", t)  # "5 ms abaixo", "26 s/km mais lento"


def _textos(*vals) -> set[str]:
    saida: set[str] = set()
    for v in vals:
        if isinstance(v, str) and v:
            n = _norm(v)
            saida.add(n)
            saida.add(_sem_direcao(n))
    return saida


def _temp(v) -> str | None:
    if v is None:
        return None
    return f"{int(v) if float(v) == int(v) else str(v).replace('.', ',')} °C"


def _mundo_treino(p: dict) -> _Mundo:
    m: dict[str, _Medida] = {}
    treino = p.get("treino") or {}
    lb = p.get("linha_base") or {}
    mets = {x.get("chave"): x for x in lb.get("metricas") or []}
    minimo = lb.get("minimo_treinos")

    def metrica(chave: str) -> _Medida | None:
        x = mets.get(chave)
        if not x:
            return None
        n = x.get("n")
        md = _Medida(_textos(x.get("valor_texto"), x.get("mediana_texto"), x.get("diferenca_texto")), x.get("estado"),
                     {(n, minimo)} if n is not None and minimo is not None else None, {n} if n is not None else None,
                     bool(x.get("mediana_texto")), unidade_par="treino", diferenca=_norm(x.get("diferenca_texto") or ""),
                     ausente=x.get("estado") in ("sem_valor", "sem_dado"))
        md.valores, md.comparacoes, md.diferencas = _textos(x.get("valor_texto")), _textos(x.get("mediana_texto")), _textos(x.get("diferenca_texto"))
        return md

    for chave, med in (("pace_medio", "pace"), ("fc_media", "fc_media"), ("carga_hora", "carga_por_hora")):
        x = metrica(chave)
        if x:
            m[med] = x
    for chave in mets:  # as outras medidas da linha de base (melhor pace, FC do melhor tiro...) não têm rótulo, mas valem para a comparação sem grupo
        if chave not in ("pace_medio", "fc_media", "carga_hora"):
            m[chave if chave in ("melhor_pace", "fc_melhor_tiro") else f"linha_base:{chave}"] = metrica(chave)
    if treino.get("fc_media_bpm") is not None:
        fc = _textos(f"{treino['fc_media_bpm']} bpm")
        if "fc_media" in m:
            m["fc_media"].textos |= fc
            m["fc_media"].valores = (m["fc_media"].valores or set()) | fc
        else:
            m["fc_media"] = _Medida(fc)
    for chave, campo in (("carga_pontos", "carga"), ("carga_ua", "carga_pse")):
        c = p.get(campo)
        if c is not None:
            ok = c.get("estado") == "calculada" and c.get("valor_texto")
            m[chave] = _Medida(_textos(c.get("valor_texto")), ausente=not ok)
    ck = p.get("checkin")
    if ck and ck.get("pse") is not None:
        m["esforco"] = _Medida(_textos(str(ck["pse"])), parentese=_textos(ck.get("pse_texto")))
    if ck and ck.get("sensacao_nivel") is not None:
        m["sensacao"] = _Medida(_textos(str(ck["sensacao_nivel"])), parentese=_textos(ck.get("sensacao_texto")))
    rec = p.get("recuperacao")
    for x in (rec or {}).get("medidas") or []:
        n = x.get("n")
        minimo_noites = (rec or {}).get("minimo_noites")
        m[x["chave"]] = _Medida(_textos(x.get("valor_texto"), x.get("normal_texto"), x.get("diferenca_texto")), x.get("estado"),
                                {(n, minimo_noites)} if n is not None and minimo_noites is not None else None, {n} if n is not None else None, True, unidade_par="noite")
        _papeis(m[x["chave"]], x)
    clima = p.get("clima") or {}
    contexto = _textos(treino.get("duracao_texto"), treino.get("distancia_texto"), _temp(clima.get("temperatura_c")),
                       _temp(clima.get("sensacao_termica_c")),
                       f"{clima['umidade_pct']}%" if clima.get("umidade_pct") is not None else None,
                       f"{clima['vento_kmh']} km/h" if clima.get("vento_kmh") is not None else None)
    ns = {x.get("n") for x in mets.values() if x.get("n") is not None}
    if minimo is not None:
        ns.add(minimo)
    aprendendo = any(x.get("estado") == "aprendendo" for x in [*mets.values(), *((rec or {}).get("medidas") or [])])
    pares = {pr for x in m.values() for pr in (x.pares or ())}
    return _Mundo(m, contexto, ns, set(), {}, {lb["janela_semanas"]} if lb.get("janela_semanas") else set(), 0, None,
                  aprendendo, aprendendo or lb.get("estado") != "ok" or not mets, (ck or {}).get("nada_a_relatar"), set(), pares,
                  rec_sem_dado=(rec or {}).get("estado") == "sem_dado")


def _mundo_periodo(p: dict) -> _Mundo:
    m: dict[str, _Medida] = {}
    per = p.get("periodo") or {}
    carga = p.get("carga") or {}
    semanas = carga.get("semanas") or [carga]
    pontos = [s.get("carga_texto") for s in semanas]
    uas = [s.get("carga_pse_texto") for s in semanas]
    sem_carga = {s["treinos_sem_carga"] for s in semanas if s.get("treinos_sem_carga") is not None}
    m["carga_pontos"] = _Medida(_textos(*pontos), ausente=any(t is None for t in pontos) or bool(sem_carga))
    m["carga_ua"] = _Medida(_textos(*uas), ausente=any(t is None for t in uas))
    forma = p.get("forma") or {}
    ok = forma.get("estado") == "ok"
    for k in ("ctl", "atl", "tsb"):
        m[k] = _Medida(_textos(forma.get(f"{k}_texto"), forma.get(f"diferenca_{k}_texto")), ausente=not ok)
        m[k].valores, m[k].comparacoes, m[k].diferencas = _textos(forma.get(f"{k}_texto")), set(), _textos(forma.get(f"diferenca_{k}_texto"))
    m["forma"] = _Medida(set(), ausente=not ok)
    for k in ("ctl", "atl", "tsb"):
        m[k].diferenca = _norm(forma.get(f"diferenca_{k}_texto") or "")
    pares_por_tipo: dict[str, set[tuple[int, int]]] = {}
    pares_gerais: set[tuple[int, int]] = set()
    for s in p.get("semana_padrao") or []:
        for t in s.get("tipos") or []:
            pr = (t.get("previsto"), t.get("feito"))
            pares_gerais.add(pr)
            pares_por_tipo.setdefault(t.get("tipo"), set()).add(pr)
    for tipo, prs in pares_por_tipo.items():
        m[f"tipo:{tipo}"] = _Medida(set(), ausente=not prs)
    rec = p.get("recuperacao")
    poucas = False
    aprendendo = False
    pares: set[tuple[int, int]] = set()
    for x in (rec or {}).get("medidas") or []:
        n, total = x.get("n"), x.get("total")
        poucas = poucas or x.get("estado") in ("poucas_noites", "aprendendo")
        pr = {(n, total)} if n is not None and total is not None else None
        pares |= pr or set()
        m[x["medida"]] = _Medida(_textos(x.get("valor_texto"), x.get("normal_texto"), x.get("diferenca_texto")), x.get("estado"), pr,
                                 {n} if n is not None else None, bool(x.get("normal_texto")),
                                 ausente=x.get("estado") in ("poucas_noites", "sem_dado"), unidade_par="noite")
        _papeis(m[x["medida"]], x)
    mods = per.get("por_modalidade") or []
    ck = p.get("checkins") or {}
    treinos = {v for v in [per.get("treinos"), *(x.get("treinos") for x in mods),
                           (ck["com"] + ck["sem"]) if "com" in ck and "sem" in ck else None] if v is not None}
    contexto = _textos(per.get("duracao_texto"), per.get("distancia_texto"), *(x.get("duracao_texto") for x in mods),
                       *(x.get("distancia_texto") for x in mods))
    semanas_n = per.get("semanas") or 0
    por_semana = {s["semana"]: _textos(s.get("carga_texto"), s.get("carga_pse_texto")) for s in carga.get("semanas") or [] if "semana" in s}
    return _Mundo(m, contexto, treinos, sem_carga | ({per["treinos"]} if not any(pontos) and per.get("treinos") else set()),
                  {k: v for k, v in (ck.get("atalhos") or {}).items()}, {semanas_n} if semanas_n else set(),
                  max(semanas_n, len(carga.get("semanas") or [])), per.get("escopo"),
                  (not ok) or poucas, True, None, pares_por_tipo, pares_gerais | pares, por_semana=por_semana, eh_periodo=True,
                  com_checkin={ck["com"]} if "com" in ck else set(), sem_checkin={ck["sem"]} if "sem" in ck else set(),
                  rec_sem_dado=(rec or {}).get("estado") == "sem_dado")


def _mundo(pacote: dict) -> _Mundo:
    return _mundo_periodo(pacote) if str(pacote.get("versao", "")).startswith("fatos_periodo") else _mundo_treino(pacote)


# --------------------------------------------------------------------------------------------------------------------------------------
# A leitura
# --------------------------------------------------------------------------------------------------------------------------------------
@dataclass
class _Marca:
    ini: int
    fim: int
    tipo: str
    dados: tuple = ()


def ler_linha(pacote: dict, linha: str) -> Leitura:
    """Lê a linha como campos e confere cada um contra o pacote da mesma medida. Pura: o mesmo par (pacote, linha) dá sempre a mesma leitura."""
    p = _plano(linha)
    mundo = _mundo(pacote)
    usados = [False] * len(p)
    marcas: list[_Marca] = []

    def livre(m: re.Match) -> bool:
        return not any(usados[m.start():m.end()])

    def reivindicar(m: re.Match, tipo: str, dados: tuple = ()) -> _Marca:
        for k in range(m.start(), m.end()):
            usados[k] = True
        marca = _Marca(m.start(), m.end(), tipo, dados)
        marcas.append(marca)
        return marca

    # 1) ausências e expressões fixas
    haver_historico = False
    for m in _HISTORICO.finditer(p):
        if livre(m):
            haver_historico = haver_historico or bool(m.group(1))
            reivindicar(m, "ausencia", ("historico",))
    for m in _SEM_DADO_DA_NOITE.finditer(p):
        if livre(m):
            reivindicar(m, "ausencia", ("sem_dado_da_noite",))
    for m in _SEM_COMPARACAO.finditer(p):
        if livre(m):
            reivindicar(m, "ausencia", ("comparacao",))
    for m in _NADA_A_RELATAR.finditer(p):
        if livre(m):
            reivindicar(m, "ausencia", ("nada_a_relatar",))
    for m in _APRENDENDO.finditer(p):
        if livre(m):
            reivindicar(m, "ausencia", ("aprendendo",))
    # 2) rótulos
    for rx, medida in _ROTULO_RE:
        for m in rx.finditer(p):
            if livre(m):
                reivindicar(m, "rotulo", (medida,))
    for m in _QUANTIFICADOR.finditer(p):
        if livre(m):
            reivindicar(m, "ausencia", ("quantificador",))
    marcas.sort(key=lambda x: x.ini)
    fins = [m.end() - 1 for m in _FIM_DE_FRASE.finditer(p)]

    def grupo_marca(pos: int) -> _Marca | None:
        ant = [x for x in marcas if x.tipo == "rotulo" and x.fim <= pos]
        if not ant:
            return None
        ult = max(ant, key=lambda x: x.ini)
        return None if any(ult.fim <= f < pos for f in fins) else ult

    def grupo_em(pos: int) -> str | None:
        gm = grupo_marca(pos)
        return gm.dados[0] if gm else None

    # 3) direção, período, contagens, valores, comparação
    for m in _DIRECAO.finditer(p):
        if livre(m):
            reivindicar(m, "direcao", (m.group(1) or "dentro",))
    for m in _PERIODO.finditer(p):
        if livre(m):
            reivindicar(m, "periodo", (m.group(1),))
    for m in _POR_NOITE.finditer(p):
        if livre(m):
            reivindicar(m, "unidade")
    for m in _C_DE.finditer(p):
        if livre(m):
            reivindicar(m, "contagem", ("de", int(m.group(1)), int(m.group(2)), (m.group(3) or "").rstrip("s")))
    for m in _C_UNID.finditer(p):
        if livre(m):
            reivindicar(m, "contagem", ("unid", int(m.group(1)), m.group(2).rstrip("s") if m.group(2) != "semanas" else "semana"))
    for m in _C_PREVFEITO.finditer(p):
        if livre(m):
            reivindicar(m, "contagem", (m.group(1), int(m.group(2))))
    for m in _C_SEMANA_N.finditer(p):
        if livre(m):
            reivindicar(m, "contagem", ("semana_n", int(m.group(1))))
    for m in _VALOR.finditer(p):
        if livre(m):
            reivindicar(m, "valor", (_norm(m.group(0)),))
            g = grupo_em(m.start())
            if g in ("esforco", "sensacao"):
                mp = _PARENTESE.match(p, m.end())
                if mp and not any(usados[mp.start():mp.end()]):
                    reivindicar(mp, "parentese", (_norm(mp.group(1)),))
    for m in _COMPARACAO.finditer(p):
        if livre(m):
            reivindicar(m, "comparacao", (m.group(1),))
    ambos = [m for m in _AMBOS.finditer(p) if livre(m)]
    for m in ambos:
        reivindicar(m, "ambos")
    marcas.sort(key=lambda x: x.ini)

    # 4) conferência campo a campo
    campos: list[Campo] = []
    nao_sust = False

    def med(nome: str | None) -> _Medida | None:
        if nome is None:
            return None
        if nome == "carga":
            ms = [mundo.medidas[k] for k in ("carga_pontos", "carga_ua", "carga_por_hora") if k in mundo.medidas]
            if not ms:
                return None
            uniao = set().union(*(x.textos for x in ms))
            return _Medida(uniao, valores=uniao, comparacoes=set(), diferencas=set(), ausente=all(x.ausente for x in ms))
        return mundo.medidas.get(nome)

    def novo(marca: _Marca, medida: str | None, ok: bool | None) -> None:
        nonlocal nao_sust
        if ok is False:
            nao_sust = True
        campos.append(Campo(marca.tipo, medida, linha[marca.ini:marca.fim], marca.ini, marca.fim, ok))

    rotulos_vistos: set[tuple[str, int]] = set()
    alvo_negado: set[int] = set()  # índices dos rótulos que uma ausência nega ("Nenhuma carga")
    for i, mc in enumerate(marcas):
        if mc.tipo == "ausencia" and mc.dados[0] == "quantificador" and i + 1 < len(marcas) and marcas[i + 1].tipo == "rotulo":
            alvo_negado.add(i + 1)

    direcoes: list[tuple[_Marca, str | None]] = []
    for i, mc in enumerate(marcas):
        gm = grupo_marca(mc.ini) if mc.tipo != "rotulo" else None
        g = None if gm is None or marcas.index(gm) in alvo_negado else gm.dados[0]  # depois de "Nenhuma carga ..." não há grupo
        x = med(g)
        if mc.tipo == "rotulo":
            medida = mc.dados[0]
            if i in alvo_negado:
                depois_de_contagem = i > 1 and marcas[i - 2].tipo == "contagem"  # "1 treino sem carga": a contagem é conferida à parte
                ausente_ok = _ausencia_sustentada(mundo, medida, depois_de_contagem)
                novo(mc, medida, ausente_ok)
                continue
            frase = max([f for f in fins if f < mc.ini], default=-1)
            repetido = (medida, frase) in rotulos_vistos  # "noites de sono" depois de "Sono:": o mesmo rótulo duas vezes na frase
            rotulos_vistos.add((medida, frase))
            novo(mc, medida, med(medida) is not None and not repetido)  # rótulo de medida fora do pacote reprova
        elif mc.tipo == "ausencia":
            tipo = mc.dados[0]
            if tipo == "quantificador":
                alvo = marcas[i + 1].dados[0] if i + 1 < len(marcas) and marcas[i + 1].tipo == "rotulo" else None
                novo(mc, alvo, None if alvo is None else _ausencia_sustentada(mundo, alvo, i > 0 and marcas[i - 1].tipo == "contagem"))
            elif tipo == "historico":
                novo(mc, "historico", mundo.ha_pouco_historico)
            elif tipo == "sem_dado_da_noite":
                novo(mc, "recuperacao", mundo.rec_sem_dado)
            elif tipo == "aprendendo":
                novo(mc, "aprendendo", mundo.ha_pouco_historico)
            elif tipo == "comparacao":
                ok = mundo.sem_comparacao or (x is not None and (x.estado in ("aprendendo", "poucas_noites") or not x.comparacao))
                novo(mc, g or "comparacao", bool(ok))
            else:  # nada_a_relatar
                novo(mc, "checkin", mundo.nada_a_relatar is not False)
        elif mc.tipo == "periodo":
            novo(mc, g, mc.dados[0] == "treino" or mundo.escopo is None or mc.dados[0] == mundo.escopo)  # "neste treino" vale nos dois pacotes
        elif mc.tipo == "valor":
            texto = mc.dados[0]
            if g is None:
                # "A mediana é 5:48/km" (sem rótulo): o valor depois de "mediana de"/"normal de" tem de ser a comparação de alguma medida do pacote
                sem_grupo = _papel(i, marcas, p) == "comparacao"
                novo(mc, None, any(texto in (y.comparacoes or ()) for y in mundo.medidas.values()) if sem_grupo else None)
            elif x is None:
                novo(mc, g, False)
            else:
                papel = _papel(i, marcas, p)
                aceitos = {"comparacao": x.comparacoes, "diferenca": x.diferencas}.get(papel, x.valores)  # o normal só depois de "normal de", a diferença só antes da direção
                if aceitos is None:
                    aceitos = x.textos
                ok = texto in aceitos or (g not in _RECUPERACAO and g not in ("ctl", "atl", "tsb", "forma") and texto in mundo.contexto)
                mais = re.match(r"\s+((?:mais|menos)\s+[a-z]+)", p[mc.fim:]) if papel == "diferenca" else None
                if ok and mais and x.diferenca:  # #954: "19 s/km mais rápido" não é "19 s/km mais lento": a palavra depois do número é a do pacote
                    ok = _norm(f"{texto} {mais.group(1)}") == x.diferenca
                novo(mc, g, ok)
        elif mc.tipo == "parentese":
            novo(mc, g, x is not None and x.parentese is not None and mc.dados[0] in x.parentese)
        elif mc.tipo == "direcao":
            direcoes.append((mc, g))
        elif mc.tipo == "comparacao":
            if g is None:
                novo(mc, None, None)
            elif x is None:
                novo(mc, g, False)
            else:
                # "normal" e "mediana" só valem em medida que traz com o que comparar; "mediana de 5 noites" é a mediana das noites, vale na recuperação
                novo(mc, g, bool(x.comparacao) or (mc.dados[0] == "mediana" and g in _RECUPERACAO))
        elif mc.tipo == "contagem":
            ok = _contagem_ok(mc, p, g, x, mundo)
            if mc.dados[0] == "semana_n" and ok:
                ok = _semana_ok(i, marcas, p, mundo)
            novo(mc, g, ok)
        elif mc.tipo in ("ambos", "unidade"):
            novo(mc, None, None)

    # direções (depois dos grupos, por causa de "ambos/ambas", que distribui a direção aos rótulos anteriores da linha)
    rot = [m for m in marcas if m.tipo == "rotulo"]
    for mc, g in direcoes:
        alvos = [g]
        if ambos and g is not None:
            alvos = [r.dados[0] for r in rot if r.ini <= mc.ini]
        oks = []
        for a in alvos:
            x = med(a)
            oks.append(None if a is None else (x is not None and _direcao_ok(x, mc.dados[0])))
        ok = None if all(o is None for o in oks) else all(o for o in oks if o is not None)
        novo(mc, g, ok)
    campos.sort(key=lambda c: c.inicio)

    # previsto/feito da linha "Leves" (par na mesma linha da semana padrão)
    pf = {c.texto.split()[0].lower(): c for c in campos if c.tipo == "contagem" and re.match(r"(previsto|feito)\b", _plano(c.texto))}
    if len(pf) == 2:
        pv, fe = (int(re.search(r"\d+", pf[k].texto).group()) for k in ("previsto", "feito"))
        tipos = [c.medida for c in campos if c.tipo == "rotulo" and (c.medida or "").startswith("tipo:")]
        pares = mundo.pares_por_tipo.get(tipos[0].split(":", 1)[1], set()) if tipos else mundo.pares_gerais  # "Longos: previsto 1, feito 1": o par do tipo dito
        if (pv, fe) not in pares:
            for k in pf:
                nao_sust = True
                campos[campos.index(pf[k])] = Campo("contagem", pf[k].medida, pf[k].texto, pf[k].inicio, pf[k].fim, False)

    # 5) resto: a sobra
    sobra = []
    for m in re.finditer(r"[a-z]+", p):
        if not any(usados[m.start():m.end()]) and m.group(0) not in _CONECTIVOS and m.group(0) not in _VERBOS:
            sobra.append(linha[m.start():m.end()])
    tem_verbo = bool(re.search(
        r"(?<![a-z])(?:sao|era|eram|foi|foram|esta|estao|esteve|estiveram|tem|teve|tiveram|houve|fica|ficam|ficou|ficaram|marcou|marcaram|registrou|"
        r"registraram|aparece|aparecem|apareceu|apareceram|soma|somam|somou|somaram|vale|valem|durou|duraram|fez|fizeram|corresponde|equivale|"
        r"representa|manteve|mantiveram|ocorreu|ocorreram|aconteceu|ficando|existe|existem|consta|constam|falta|faltam|traz|trazem|possui|"
        r"possuem|inclui|incluem|contem|indica|indicam|dormiu|dormiram)(?![a-z])", p)
        or any(_PRETERITO.match(t) for t in re.findall(r"[a-z]+", p)) or haver_historico or re.search(r"(?<![a-z])ha\s+\d", p)
        or re.search(r"(?<![a-z])nao\s+(?:ha|consta)(?![a-z])", p)
        or _ABERTURA.search(p.strip()))  # frases curtas que a checagem de hoje já aceita sem verbo (ver `_ABERTURA`)
    tem_rotulo = any(c.tipo == "rotulo" for c in campos)
    linha_de_campos = tem_rotulo and not sobra
    primeira = campos[0] if campos else None
    prefixo = re.findall(r"[a-z]+", p[:primeira.inicio]) if primeira else []
    abre = primeira is not None and (primeira.tipo in ("rotulo",) or (primeira.tipo == "ausencia" and primeira.medida not in ("historico",))) \
        and all(t in _ABRE for t in prefixo)

    motivos = []
    if sobra and ((not tem_verbo and tem_rotulo) or haver_historico):  # "Há poucos dias de histórico" aceita só a cauda fixa "para calcular a forma"
        motivos.append(SOBRA_FORA_DOS_CAMPOS)
    if nao_sust:
        motivos.append(CAMPO_NAO_SUSTENTADO)
    aprova = not motivos and ((linha_de_campos and abre) or haver_historico)
    return Leitura(tuple(campos), tuple(sobra), tuple(motivos), tem_rotulo, tem_verbo, linha_de_campos, aprova)


def _direcao_ok(x: _Medida, direcao: str) -> bool:
    if x.estado is None and x.diferenca:  # CTL, ATL e TSB: a direção está na diferença do pacote ("4,0 acima")
        return direcao in x.diferenca
    if x.estado in ("aprendendo", "poucas_noites", None):
        return False
    if x.estado == direcao:
        return True
    # linha de base: o estado é "fora" e a direção está na diferença ("11 bpm acima da mediana", "26 s/km mais lento")
    return x.estado == "fora" and direcao in ("acima", "abaixo") and bool(x.diferenca) and direcao in x.diferenca


def _ausencia_sustentada(mundo: _Mundo, medida: str, depois_de_contagem: bool = False) -> bool:
    """O pacote DIZ a ausência daquela medida (sem_dado, carga nula, aprendendo, poucas_noites, forma sem série)."""
    if medida == "carga":
        # "Nenhuma carga" sem unidade só vale se NENHUMA das duas existe; "N treinos sem carga" vale se alguma falta (a contagem é conferida à parte)
        cs = [mundo.medidas[k].ausente for k in ("carga_pontos", "carga_ua") if k in mundo.medidas]
        return bool(cs) and (any(cs) if depois_de_contagem else all(cs))
    x = mundo.medidas.get(medida)
    if x is None:  # medida que o pacote nem traz (pace na esteira): dizer que não há é dizer o que o pacote diz; a recuperação é checada à parte
        return medida not in _RECUPERACAO
    return x.ausente


def _papel(i: int, marcas: list[_Marca], p: str) -> str:
    """O papel do valor na frase: "normal de 52 bpm" é a comparação, "8 bpm acima" é a diferença, o resto é o valor da medida."""
    mc = marcas[i]
    ant = marcas[i - 1] if i > 0 else None
    if ant is not None and ant.tipo in ("direcao", "comparacao") and re.search(r"(?:normal|mediana)$", p[ant.ini:ant.fim])             and re.fullmatch(r"\s*(?:(?:de|do|da|e|foi|era)\s*)?", p[ant.fim:mc.ini]):
        return "comparacao"
    seg = marcas[i + 1] if i + 1 < len(marcas) else None
    if seg is not None and seg.tipo == "direcao" and re.fullmatch(r"\s*", p[mc.fim:seg.ini]):
        return "diferenca"
    if re.match(r"\s+(?:mais|menos)\s+[a-z]+", p[mc.fim:]):
        return "diferenca"
    return "valor"


def _semana_ok(i: int, marcas: list[_Marca], p: str, mundo: _Mundo) -> bool:
    """"semana N" não se repete na linha e, ligada a um valor de carga, vale o texto DAQUELA semana ("semana 1 e semana 2" não vira "semana 2 e semana 2")."""
    mc = marcas[i]
    n = mc.dados[1]
    if any(m.tipo == "contagem" and m.dados[0] == "semana_n" and m.dados[1] == n for m in marcas[:i]):
        return False
    textos = mundo.por_semana.get(n)
    if textos is None:
        return True
    ant = marcas[i - 1] if i > 0 else None
    if ant is not None and ant.tipo == "valor" and re.fullmatch(r"\s*(?:na|da|de|em)?\s*", p[ant.fim:mc.ini]):
        return ant.dados[0] in textos  # "460 UA na semana 1": o valor é o da semana dita
    inicio_de_frase = re.fullmatch(r"\W*(?:na|em|d[ao])?\W*", p[max(0, p.rfind(".", 0, mc.ini) + 1):mc.ini]) is not None
    if inicio_de_frase:  # "Na semana 1, a carga foi 75,5 pontos": os valores de carga até o fim da frase são os da semana dita
        for m in marcas[i + 1:]:
            if m.tipo == "contagem" and m.dados[0] == "semana_n":
                break
            if m.tipo == "valor" and p[mc.fim:m.ini].find(".") == -1 and m.dados[0] not in textos and m.dados[0] not in mundo.contexto:
                return False
    return True


def _contagem_ok(mc: _Marca, p: str, g: str | None, x: _Medida | None, mundo: _Mundo) -> bool | None:
    tipo = mc.dados[0]
    if tipo == "semana_n":
        return 1 <= mc.dados[1] <= max(mundo.n_semanas, 1)
    if tipo in ("previsto", "feito"):
        return None  # conferidos em par, no fim da leitura
    if tipo == "de":
        par = (mc.dados[1], mc.dados[2])
        if g is None:
            return par in mundo.pares_gerais
        if x is not None and mc.dados[3] and mc.dados[3] != x.unidade_par:
            return False  # "3 de 7 treinos" no lugar de "3 de 7 noites" (e o contrário)
        return x is not None and x.pares is not None and par in x.pares
    n, unidade = mc.dados[1], mc.dados[2]
    if unidade in ("noite",):
        if g is None:
            return any(n in (y.contagens or ()) for y in mundo.medidas.values() if y.pares)
        if x is not None and x.estado == "poucas_noites":
            return False  # com poucas noites a contagem só vale como "n de T" (a frase fixa da recuperação), nunca "N noites" sozinho
        return x is not None and n in (x.contagens or ())
    if unidade == "semana":
        return n in mundo.semanas or n == mundo.n_semanas
    # treinos
    janela = p[max(0, mc.ini - 28):mc.ini]
    for chave, qtd in mundo.atalhos.items():
        if _plano(chave) in janela:
            return n == qtd
    if any(a in janela for a in _ATALHOS_COMUNS):
        return False
    if re.match(r"\s+com\s+check", p[mc.fim:mc.fim + 14]):
        return n in mundo.com_checkin
    if re.match(r"\s+sem\s+check", p[mc.fim:mc.fim + 14]):
        return n in mundo.sem_checkin
    if re.match(r"\s+sem\s+carga", p[mc.fim:mc.fim + 12]):
        return n in mundo.sem_carga
    if g is not None and x is not None and (g in _RECUPERACAO):
        return False
    if g is not None and x is not None and x.contagens is not None and g not in _CARGAS:
        return n in x.contagens
    return n in mundo.treinos


def ler_texto(pacote: dict, texto: str) -> tuple[Leitura, ...]:
    """Uma leitura por linha do texto (as linhas vazias são ignoradas)."""
    return tuple(ler_linha(pacote, linha) for linha in texto.split("\n") if linha.strip())
