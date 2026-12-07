"""Checagens do rascunho do professor, so de treino: `checagens_rascunho@1` (ADR 0019, itens 2A e 7; ADR 0004, adendo 25).

Funcao pura, sobre as funcoes e listas da `checagens_feedback` (mudar uma lista de la sobe as duas versoes): sem banco, rede, IA ou log.
Menos estrita onde o texto e do professor (primeira pessoa e "professor" liberados, linhas livres) e igual onde a IA poderia inventar.
O resultado so traz CODIGOS, nunca o texto, o termo ou o nome que reprovou. Nota: docs/metricas/checagens-rascunho.md.

Fonte: regra propria do projeto, sem artigo (ADR 0019).
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from app.explicacao import checagens as fb

VERSAO = "checagens_rascunho@1"

TEXTO_MAX_CARACTERES = 700  # treino (ADR 0019, item 5)
COPIA_PALAVRAS = 8  # palavras seguidas iguais a um exemplo (ADR 0019, item 7)
FRASE_SEM_CHECKIN = "Sem check-in neste treino."  # a unica mencao permitida sem check-in, uma vez (item 2A)

MOTIVOS = (
    "numero_fora_do_pacote", "numero_por_extenso", "unidade_trocada",
    "linguagem_diagnostico", "linguagem_culpa", "linguagem_promessa", "linguagem_causa", "linguagem_conselho", "linguagem_julgamento",
    "elogio_sem_fato", "forma_vazio", "forma_tamanho", "forma_markdown", "forma_emoji", "copia_de_exemplo",
    "dor_regra", "dor_nao_marcada", "atalho_nao_marcado", "nome_fora_do_pacote", "recuperacao_sem_pacote", "clima_estado",
    "checkin_inexistente_citado",
)

_DOR = r"(?<!\w)(dor|dores|doer|doi|doloroso|dolorosa|dolorido|dolorida)(?!\w)"
# Sem check-in: o que so existiria no check-in. "sensacao termica" e do clima e passa.
_DO_CHECKIN = re.compile(
    r"(?<!\w)(esforco|esforcos|sensacao(?! termica)|sensacoes|sentiu|sentindo|pse|ua|cansaco|cansado|cansada|sono ruim|calor|"
    r"estresse|nada a relatar|check-?in|atalho|atalhos|dor|dores|doer|doi|doloroso|dolorosa|dolorido|dolorida)(?!\w)"
)

# Palavras comuns que podem abrir uma frase seguidas de virgula sem serem um vocativo ("Hoje, ..."). Sem acento, minusculas.
_ABERTURAS = frozenset("""
a o as os um uma hoje ontem agora alem assim ainda alias entao enfim depois antes aqui ali sobre quanto olhando resumindo bom boa bem
sim nao por de em no na nos nas neste nesta nesse nessa com sem porem mas primeiro segundo tambem ja so obrigado obrigada valeu oi ola
beleza certo ok geral corrida natacao ciclismo pedal treino leve moderado longo longao intervalado fartlek semana quinzena sobretudo
inclusive portanto logo finalmente resumo parabens otimo otima excelente
""".split())

_MAIUSCULA = re.compile(r"[A-ZÀ-Ý][\wÀ-ÿ-]*")


def _palavras(texto: str) -> list[str]:
    plano = "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c)).casefold()
    return re.findall(r"\w+", plano)


def copia_de_exemplo(texto: str, exemplos: Iterable[str], n: int = COPIA_PALAVRAS) -> bool:
    """`n` palavras seguidas iguais (sem acento, maiuscula nem pontuacao) a um trecho de algum exemplo do pedido."""
    do_texto = _palavras(texto)
    trechos = {tuple(do_texto[i : i + n]) for i in range(len(do_texto) - n + 1)}
    for exemplo in exemplos:
        p = _palavras(exemplo)
        if any(tuple(p[i : i + n]) in trechos for i in range(len(p) - n + 1)):
            return True
    return False


def _inicio_de_frase(texto: str, pos: int) -> bool:
    antes = texto[:pos].rstrip(" *_#>-•`\t\"'(")
    return antes == "" or antes[-1] in ".!?:\n"


def _vocativos(texto: str) -> set[str]:
    """Palavras com maiuscula que abrem frase e vem seguidas de virgula, fora das aberturas comuns ("Fulano, vi o seu treino")."""
    achados = set()
    for m in _MAIUSCULA.finditer(texto):
        if _inicio_de_frase(texto, m.start()) and texto[m.end() : m.end() + 1] == "," and fb._plano(m.group(0)) not in _ABERTURAS:
            achados.add(m.group(0))
    return achados


def _proprios_dos_exemplos(exemplos: Iterable[str]) -> set[str]:
    """Os nomes proprios que os exemplos mostram: maiuscula no meio da frase, ou vocativo na abertura."""
    achados: set[str] = set()
    for exemplo in exemplos:
        achados |= _vocativos(exemplo)
        for m in _MAIUSCULA.finditer(exemplo):
            if not _inicio_de_frase(exemplo, m.start()):
                achados.add(m.group(0))
    return {fb._plano(x) for x in achados if x not in fb.SIGLAS_PERMITIDAS} - _ABERTURAS


def _nome_fora_do_pacote(texto: str, exemplos: Sequence[str], nomes: Iterable[str]) -> bool:
    """A heuristica da `checagens_feedback` (maiuscula fora do comeco de frase) nao ve o nome que ABRE a frase. Aqui tambem reprova:
    o vocativo na abertura; a palavra com maiuscula que um exemplo usa como nome proprio; e a que e parte do nome de uma pessoa
    conhecida (`nomes`: o chamador passa os do professor e dos alunos dele; eles nao vao ao provedor)."""
    if fb._nome_proprio(texto) or _vocativos(texto):
        return True
    proibidos = _proprios_dos_exemplos(exemplos)
    proibidos |= {p for nome in nomes for p in _palavras(nome) if len(p) >= 3} - _ABERTURAS
    return any(m.group(0) not in fb.SIGLAS_PERMITIDAS and fb._plano(m.group(0)) in proibidos for m in _MAIUSCULA.finditer(texto))


def _linguagem(plano: str, pacote: Mapping[str, Any]) -> set[str]:
    """As listas da `checagens_feedback` sem a de quem fala (o professor fala)."""
    m = fb._mascarar_rotulos(plano, pacote)
    motivos: set[str] = set()
    for codigo, lista in (("linguagem_diagnostico", fb.DIAGNOSTICO), ("linguagem_culpa", fb.CULPA), ("linguagem_promessa", fb.PROMESSA),
                          ("linguagem_causa", fb.CAUSA), ("linguagem_conselho", fb.CONSELHO)):
        if fb._tem_termo(m, lista):
            motivos.add(codigo)
    if any(re.search(p, m) for p in fb.CAUSA_PADROES):
        motivos.add("linguagem_causa")
    if fb._tem_termo(m, fb.ELOGIO) and not fb._elogio_sustentado(pacote):
        motivos.add("elogio_sem_fato")
    return motivos


def _recuperacao(linhas: list[str], pacote: Mapping[str, Any]) -> set[str]:
    """Das regras da recuperacao da `checagens_feedback`, o julgamento, a causa e o dado que o pacote nao traz; a forma da linha e do professor."""
    return fb._recuperacao(linhas, pacote) & {"linguagem_julgamento", "linguagem_causa", "recuperacao_sem_pacote"}


def _dor_e_atalhos(plano: str, pacote: Mapping[str, Any]) -> set[str]:
    """Como na `checagens_feedback`, mas a frase da dor e OPCIONAL: se falar de dor com o atalho marcado, e so ela e sem parte do corpo."""
    motivos = fb._dor_e_atalhos(plano, pacote)
    if "dor" in ((pacote.get("checkin") or {}).get("atalhos") or []):
        motivos.discard("dor_regra")
        n = len(re.findall(_DOR, plano))
        if fb._tem_termo(plano, fb.PARTES_DO_CORPO) or (n and (n != 1 or fb._plano(fb.FRASE_DOR) not in plano)):
            motivos.add("dor_regra")
    return motivos


def _sem_checkin(texto: str, pacote: Mapping[str, Any]) -> set[str]:
    if (pacote.get("checkin") or {}).get("estado") != "sem_checkin":
        return set()
    resto = fb._plano(texto).replace(fb._plano(FRASE_SEM_CHECKIN), " ", 1)
    return {"checkin_inexistente_citado"} if _DO_CHECKIN.search(resto) else set()


def checar_texto(pacote: Mapping[str, Any], texto: str, exemplos: Sequence[str] = (), nomes: Iterable[str] = ()) -> fb.Resultado:
    """Confere o rascunho de um TREINO contra o pacote de fatos e os exemplos que foram no pedido. Aprovado so sem nenhum motivo."""
    plano = fb._plano(texto)
    linhas = [x for x in texto.split("\n") if x.strip()]
    achados = (fb._numeros(pacote, texto, plano) | _linguagem(plano, pacote) | _recuperacao(linhas, pacote) | _dor_e_atalhos(plano, pacote)
               | fb._clima_estado(fb._mascarar_rotulos(plano, pacote), pacote) | _sem_checkin(texto, pacote))
    if not texto.strip():
        achados.add("forma_vazio")
    if len(texto) > TEXTO_MAX_CARACTERES:
        achados.add("forma_tamanho")
    if re.search(r"[*`]|__", texto) or any(re.match(r"\s*(#|>|[-•]\s|\d+[.)]\s)", x) for x in linhas):
        achados.add("forma_markdown")
    if fb._emoji(texto):
        achados.add("forma_emoji")
    if copia_de_exemplo(texto, exemplos):
        achados.add("copia_de_exemplo")
    if _nome_fora_do_pacote(texto, exemplos, nomes):
        achados.add("nome_fora_do_pacote")
    motivos = tuple(m for m in MOTIVOS if m in achados)
    return fb.Resultado(aprovado=not motivos, motivos=motivos)
