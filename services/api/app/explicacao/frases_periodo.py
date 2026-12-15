"""`resumo_periodo.frases` (issue #817; adendo 25 da ADR 0004, tabela das frases): as frases neutras que o professor vê na tela de escrever.

Função pura: sem banco, sem rede, sem IA. Monta as frases **por código** a partir do mesmo pacote `fatos_periodo@1` que vai à IA: só os `*_texto`
e as contagens que o pacote já traz, nenhuma conta nova. As frases são do professor sobre o aluno, **sem segunda pessoa** ("O aluno registrou dor
em 2 treinos."), sem datas, nomes nem causa. Ordem da tabela, até 90 caracteres cada; bloco sem dado não gera frase; o que passa de 90 vira duas
frases, **sem cortar**. Frases aprovadas pela Lia (comentário no #770). Nota: docs/metricas/fatos-periodo.md.

Fonte: regra própria do projeto, sem artigo.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

FRASE_MAX_CARACTERES = 90
ESTADO_OK, POUCOS_DIAS = "ok", "poucos_dias"
SEM_TREINOS = {"semana": "Sem treinos nesta semana.", "quinzena": "Sem treinos nesta quinzena."}

_MODALIDADE = {"corrida": "Corrida", "natacao": "Natação", "ciclismo": "Ciclismo"}
_ATALHO = {"cansaco": "Cansaço", "sono_ruim": "Sono ruim", "calor": "Calor", "trabalho_estresse": "Trabalho ou estresse"}


def sem_treinos_texto(escopo: str) -> str:
    return SEM_TREINOS[escopo]


def _treinos(n: int) -> str:
    return "1 treino" if n == 1 else f"{n} treinos"


def _lista(partes: Sequence[str]) -> str:
    """"a, b e c" (ou "a e b")."""
    partes = [p for p in partes if p]
    return partes[0] if len(partes) == 1 else ", ".join(partes[:-1]) + " e " + partes[-1]


def _empacotar(prefixo: str, itens: Sequence[str]) -> list[str]:
    """`prefixo` + itens separados por vírgula, até 90 por frase; o que não cabe vai para outra frase com o mesmo prefixo (nada é cortado)."""
    frases: list[str] = []
    atual: list[str] = []
    for item in itens:
        if atual and len(f"{prefixo} {', '.join([*atual, item])}.") > FRASE_MAX_CARACTERES:
            frases.append(f"{prefixo} {', '.join(atual)}.")
            atual = []
        atual.append(item)
    if atual:
        frases.append(f"{prefixo} {', '.join(atual)}.")
    return frases


def _totais(p: Mapping[str, Any]) -> list[str]:
    per = p["periodo"]
    return [f"{_lista([_treinos(per['treinos']), per['duracao_texto'], per.get('distancia_texto') or ''])}."]


def _modalidades(p: Mapping[str, Any]) -> list[str]:
    mods = p["periodo"]["por_modalidade"]
    if len(mods) < 2:
        return []
    return [f"{_MODALIDADE.get(m['modalidade'], m['modalidade'].capitalize())}: "
            f"{_lista([_treinos(m['treinos']), m['duracao_texto'], m.get('distancia_texto') or ''])}." for m in mods]


def _semana_padrao(p: Mapping[str, Any]) -> list[str]:
    frases: list[str] = []
    for s in p["semana_padrao"]:
        if s["estado"] != "ok":
            frases.append(f"Semana {s['semana']}: sem semana-padrão.")
        else:
            frases += _empacotar(f"Semana {s['semana']}, feito/previsto:", [f"{t['tipo']} {t['feito']}/{t['previsto']}" for t in s["tipos"]])
    return frases


def _normal(p: Mapping[str, Any]) -> list[str]:
    return [f"{n['tipo'].capitalize()}, medidas: {n['dentro']} no normal, {n['fora']} fora, {n['aprendendo']} aprendendo." for n in p["normal"]]


def _fora_do_normal(p: Mapping[str, Any]) -> list[str]:
    return [f"{n['tipo'].capitalize()}, fora do normal: {t}." for n in p["normal"] for t in n["fora_textos"]]


def _semanas_da_carga(p: Mapping[str, Any]) -> list[tuple[str, Mapping[str, Any]]]:
    """(prefixo, entrada): na semana sem prefixo; na quinzena "Semana N," antes."""
    carga = p["carga"]
    if "semanas" in carga:
        return [(f"Semana {s['semana']}, ", s) for s in carga["semanas"]]
    return [("", carga)]


def _carga(p: Mapping[str, Any]) -> list[str]:
    frases = []
    for prefixo, c in _semanas_da_carga(p):
        for rotulo, chave in (("carga", "carga_texto"), ("carga pela PSE", "carga_pse_texto")):
            if c.get(chave) is not None:
                texto = f"{prefixo}{rotulo}: {c[chave]}."
                frases.append(texto if prefixo else texto[0].upper() + texto[1:])
    return frases


def _sem_carga(p: Mapping[str, Any]) -> list[str]:
    frases = []
    for prefixo, c in _semanas_da_carga(p):
        n = c.get("treinos_sem_carga", 0)
        if n > 0:
            frases.append(f"{prefixo}{_treinos(n)} sem carga calculada." if prefixo else f"{_treinos(n)} sem carga calculada.")
    return frases


def _forma(p: Mapping[str, Any]) -> list[str]:
    f = p["forma"]
    if f["estado"] != ESTADO_OK:
        return []
    return [f"Condicionamento (CTL) {f['ctl_texto']}, fadiga (ATL) {f['atl_texto']}, forma (TSB) {f['tsb_texto']}."]


def _diferenca(p: Mapping[str, Any]) -> list[str]:
    f = p["forma"]
    if f["estado"] != ESTADO_OK:
        return []
    # Na quinzena o `anterior` é o domingo anterior à quinzena (#756, #847); na semana, o domingo anterior à semana.
    ref = "do domingo anterior à quinzena" if p["periodo"]["escopo"] == "quinzena" else "do domingo anterior"
    frases = []
    for sigla, chave in (("CTL", "diferenca_ctl_texto"), ("ATL", "diferenca_atl_texto"), ("TSB", "diferenca_tsb_texto")):
        d = f.get(chave)
        if d is not None:
            frases.append(f"{sigla}: {d} {ref}.")
    return frases


def _forma_sem_numero(p: Mapping[str, Any]) -> list[str]:
    return ["Forma: poucos dias de histórico."] if p["forma"]["estado"] == POUCOS_DIAS else []  # `sem_serie`: nenhuma frase


def _checkins(p: Mapping[str, Any]) -> list[str]:
    c = p["checkins"]
    total = c["com"] + c["sem"]
    return [f"Check-in em {c['com']} de {_treinos(total)}."] if total else []


def _atalhos(p: Mapping[str, Any]) -> list[str]:
    return [f"{_ATALHO.get(a, a.capitalize())} marcado em {_treinos(n)}." for a, n in sorted(p["checkins"]["atalhos"].items()) if a != "dor" and n > 0]


def _dor(p: Mapping[str, Any]) -> list[str]:
    n = p["checkins"]["atalhos"].get("dor", 0)
    return [f"O aluno registrou dor em {_treinos(n)}."] if n > 0 else []


def _omitidos(p: Mapping[str, Any]) -> list[str]:
    n = p.get("tipos_omitidos", 0)
    return [f"Há mais {n} {'tipo' if n == 1 else 'tipos'} de treino fora deste resumo."] if n > 0 else []


# A ordem da tabela do adendo 25 (14 blocos).
BLOCOS = (_totais, _modalidades, _semana_padrao, _normal, _fora_do_normal, _carga, _sem_carga, _forma, _diferenca, _forma_sem_numero,
          _checkins, _atalhos, _dor, _omitidos)


def frases_do_periodo(pacote: Mapping[str, Any]) -> list[str]:
    """As frases do `fatos_periodo@1`, na ordem da tabela."""
    return [f for bloco in BLOCOS for f in bloco(pacote)]


def resumo_periodo(pacote: Mapping[str, Any] | None, escopo: str) -> dict[str, Any]:
    """`{frases, sem_treinos_texto}` do contrato. Sem pacote (período sem treino): `frases = []` e a frase "Sem treinos nesta semana." (ou quinzena)."""
    if pacote is None:
        return {"frases": [], "sem_treinos_texto": sem_treinos_texto(escopo)}
    return {"frases": frases_do_periodo(pacote), "sem_treinos_texto": None}
