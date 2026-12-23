"""Checagens do rascunho do professor, de treino e de periodo: `checagens_rascunho@3` (ADR 0019, itens 2A e 7; ADR 0004, adendo 25).

Funcao pura, sobre as funcoes e listas da `checagens_feedback` (mudar uma lista de la sobe as duas versoes): sem banco, rede, IA ou log.
Menos estrita onde o texto e do professor (primeira pessoa e "professor" liberados, linhas livres) e igual onde a IA poderia inventar.
O resultado so traz CODIGOS, nunca o texto, o termo ou o nome que reprovou. Nota: docs/metricas/checagens-rascunho.md.

**Periodo (semana e quinzena, #815):** o pacote `fatos_periodo@1` leva ao ramo de periodo (`_checar_periodo`): ate 1.000 caracteres, sem Markdown nem
emoji, o resto como no treino (copia de exemplo, nome de exemplo). Sem elogio; dor e atalhos lidos de `checkins.atalhos` (a frase da dor e opcional);
CTL, ATL e TSB so com `forma.estado = ok`, com o sinal do `tsb_texto`. As pecas do periodo estao em `checagens_periodo`; a regra do treino nao muda,
por isso a versao fica `@1` (nenhuma lista compartilhada mudou).

Fonte: regra propria do projeto, sem artigo (ADR 0019).
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from app.explicacao import checagens as fb
from app.explicacao import checagens_periodo as cp
from app.llm import prompt_rascunho

VERSAO = "checagens_rascunho@3"

TEXTO_MAX_CARACTERES = 700  # treino (ADR 0019, item 5)
TEXTO_MAX_CARACTERES_PERIODO = 1000  # semana e quinzena (ADR 0019, item 5)
COPIA_PALAVRAS = 8  # palavras seguidas iguais a um exemplo (ADR 0019, item 7)
FRASE_SEM_CHECKIN = "Sem check-in neste treino."  # a unica mencao permitida sem check-in, uma vez (item 2A)

MOTIVOS = (
    "numero_fora_do_pacote", "numero_por_extenso", "unidade_trocada",
    "linguagem_diagnostico", "linguagem_culpa", "linguagem_promessa", "linguagem_causa", "linguagem_conselho", "linguagem_julgamento",
    "elogio_sem_fato", "forma_vazio", "forma_tamanho", "forma_markdown", "forma_emoji", "copia_de_exemplo",
    "dor_regra", "dor_nao_marcada", "atalho_nao_marcado", "nome_fora_do_pacote",
    "recuperacao_mistura", "recuperacao_forma", "recuperacao_outro_dia", "recuperacao_sem_pacote", "clima_estado",
    "checkin_inexistente_citado",
    # checagens_rascunho@2 (#894): a recuperacao do periodo (adendo 3 da ADR 0019, secao 4)
    "recuperacao_outra_comparacao", "recuperacao_comenta_falta", "recuperacao_sem_aprendendo",
)

# Plural da prescricao que a ADR 0019 (item 7) cita: o "treine" ja esta na lista da `checagens_feedback`.
CONSELHO_DO_RASCUNHO = ("treinem",)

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
inclusive portanto logo finalmente resumo parabens otimo otima excelente contudo entretanto todavia novamente legal comparando
ademais felizmente curiosamente basicamente inicialmente atualmente enquanto quando como apesar embora ate durante desta deste dessa desse
""".split())

# Palavras comuns que abrem frase de professor antes de um verbo ("Treino saiu firme"): nao sao nome. Sem acento, minusculas.
_COMUNS = _ABERTURAS | frozenset("""
voce voces ele ela tudo nada isso isto esse essa este esta aquele aquela seu sua seus suas meu minha que quem cada todo toda todos todas
dois duas tres treinos corridas pedais nado giro bike piscina sessao prova rodagem tiro tiros ritmo pace volume percurso parte bloco
serie series distancia tempo frequencia esforco sensacao carga check checkin temperatura clima umidade vento calor dia noite sono final fim
comeco inicio meio metade aquecimento desaquecimento subida descida ultimo ultima primeira segunda constancia execucao regularidade
consistencia cadencia velocidade respiracao tecnica postura foco trabalho proposta plano objetivo meta resultado numero media mediana
normal semanas intervalados longos pessoal atleta aluno aluna professor treinador show bora top massa feito atencao obs observacao
""".split())

# O que costuma vir depois de um nome que abre a frase ("Fulano mandou", "Fulano esta"), alem do passado em -ou, -eu, -iu e plurais.
_VERBOS_DE_NOME = frozenset("fez foi esta vai tem teve veio vem deu viu quis pode anda segue continua estava ficou".split())
_ENTRE_NOME_E_VERBO = frozenset("tambem ja hoje ontem nao so ainda".split())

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


def _parece_sujeito(depois: str) -> bool:
    """O que vem logo apos a palavra que abre a frase e o que se escreve apos um nome: "!", ":", travessao ou um verbo."""
    if re.match(r"\s*[!:—–]|\s+-\s", depois):
        return True
    m = re.match(r"\s+([\wÀ-ÿ]+)(?:\s+([\wÀ-ÿ]+))?", depois)
    if m is None:
        return False
    primeira, segunda = (fb._plano(x or "") for x in m.groups())
    verbo = segunda if primeira in _ENTRE_NOME_E_VERBO else primeira
    return verbo in _VERBOS_DE_NOME or fb._PRETERITO.match(verbo) is not None


def _proprios_dos_exemplos(exemplos: Sequence[str]) -> set[str]:
    """Os nomes proprios que os exemplos mostram: maiuscula no meio da frase, vocativo na abertura, ou palavra que abre a frase como
    sujeito ("Fulano mandou bem") e nao e palavra comum nem aparece em minuscula nos exemplos ou no prompt."""
    minusculas = {fb._plano(p) for texto in (*exemplos, prompt_rascunho.TEXTO) for p in re.findall(r"(?<![\wÀ-ÿ-])[a-zà-ÿ]+", texto)}
    achados: set[str] = set()
    for exemplo in exemplos:
        achados |= _vocativos(exemplo)
        for m in _MAIUSCULA.finditer(exemplo):
            if not _inicio_de_frase(exemplo, m.start()):
                achados.add(m.group(0))
            elif fb._plano(m.group(0)) not in _COMUNS | minusculas and _parece_sujeito(exemplo[m.end() :]):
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
    if fb._tem_termo(m, CONSELHO_DO_RASCUNHO):
        motivos.add("linguagem_conselho")
    if any(re.search(p, m) for p in fb.CAUSA_PADROES):
        motivos.add("linguagem_causa")
    if fb._tem_termo(m, fb.ELOGIO) and not fb._elogio_sustentado(pacote):
        motivos.add("elogio_sem_fato")
    return motivos


def _recuperacao(linhas: list[str], pacote: Mapping[str, Any]) -> set[str]:
    """As regras da recuperacao da `checagens_feedback` (a IA nao pode inverter nem inventar a comparacao, citar medida sem dado ou outros
    dias, nem ligar a noite a outra medida), SEM exigir a expressao "noite anterior" nem a frase do `aprendendo`."""
    achados = fb._recuperacao(linhas, pacote)
    ha_linha = any(fb._e_linha_rec(x, pacote) for x in linhas)
    if ha_linha and (pacote.get("recuperacao") or {}).get("estado") == "ok":
        achados = fb._recuperacao([*linhas, "noite anterior"], pacote)  # so a expressao deixa de ser exigida
    return achados - {"recuperacao_sem_aprendendo"}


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
    """A lista daqui SOMADA a regra do feedback da IA (ADR 0019, 2A: "as mesmas regras"), que tambem pega o relato atribuido ao aluno."""
    if not fb.sem_checkin(pacote):
        return set()
    resto = fb._plano(texto).replace(fb._plano(FRASE_SEM_CHECKIN), " ", 1)
    achados = {"checkin_inexistente_citado"} if _DO_CHECKIN.search(resto) else set()
    return achados | fb.checkin_inexistente_citado(pacote, texto)


def _checar_periodo(pacote: Mapping[str, Any], texto: str, exemplos: Sequence[str], nomes: Iterable[str]) -> fb.Resultado:
    """O rascunho de uma SEMANA ou QUINZENA contra o `fatos_periodo@1` e os exemplos do pedido. A IA nao elogia nem prescreve; o professor fala em primeira pessoa."""
    plano = fb._plano(texto)
    linhas = [x for x in texto.split("\n") if x.strip()]
    achados = (cp.numeros(pacote, texto, plano) | _linguagem(cp.plano_para_linguagem(plano), pacote) | cp.sem_elogio(plano, pacote) | cp.recuperacao(linhas, pacote)
               | cp.dor_e_atalhos(plano, pacote, False) | fb._clima_estado(fb._mascarar_rotulos(plano, pacote), pacote) | cp.siglas(texto, pacote) | cp.recuperacao_sem_medida(plano, pacote))
    if not texto.strip():
        achados.add("forma_vazio")
    if len(texto) > TEXTO_MAX_CARACTERES_PERIODO:
        achados.add("forma_tamanho")
    if re.search(r"[*`]|__", texto) or any(re.match(r"\s*(#|>|[-•]\s|\d+[.)]\s)", x) for x in linhas):
        achados.add("forma_markdown")
    if fb._emoji(texto):
        achados.add("forma_emoji")
    if copia_de_exemplo(texto, exemplos):
        achados.add("copia_de_exemplo")
    # CTL, ATL e TSB (so com a forma `ok`) nao sao nomes proprios, nem no texto nem nos exemplos
    if _nome_fora_do_pacote(cp.sem_rotulos_comuns(cp.trocar_siglas(texto, pacote)), [cp.trocar_siglas(e, pacote) for e in exemplos], nomes):
        achados.add("nome_fora_do_pacote")
    motivos = tuple(m for m in MOTIVOS if m in achados)
    return fb.Resultado(aprovado=not motivos, motivos=motivos)


def checar_texto(pacote: Mapping[str, Any], texto: str, exemplos: Sequence[str] = (), nomes: Iterable[str] = ()) -> fb.Resultado:
    """Confere o rascunho de um TREINO (pacote `fatos_treino`) ou de um PERIODO (pacote `fatos_periodo`) contra o pacote de fatos e os
    exemplos que foram no pedido. Aprovado so sem nenhum motivo."""
    if cp.e_periodo(pacote):
        return _checar_periodo(pacote, texto, exemplos, nomes)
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
