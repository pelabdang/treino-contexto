"""Oráculo de referência do rascunho, do botão da IA e dos resumos (issue #757, ADR 0019). Só para testes: sem rede, sem IA.

**Não é a implementação do produto** (essa é das issues #754, #755 e #756). É a regra da ADR escrita do jeito mais curto, para (1) conferir
que os valores à mão das fixtures fecham e (2) provar que o oráculo REPROVA quem erra. A seleção usa o filtro real `atletas_do_professor`
e os desfazeres reais (`conexoes_vivas.desfazer`, `exclusao.excluir_atleta`). Quando a API existir, os testes dela passam a própria
montagem do pedido para `rodar_cenario` no lugar de `montar_de_referencia`.

Fonte: regra própria do projeto, sem artigo (ADR 0019, itens 3, 5, 6 e 7; os tetos e as 8 palavras são números nossos).
"""

from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter
from collections.abc import Callable
from datetime import date, datetime, timedelta
from pathlib import Path

from app.db.models import Assessoria, Atleta, Conta, Professor, VinculoProfessorAtleta
from app.llm.camada import ProvedorFalso, Redator
from app.servicos import conexoes_vivas, consentimento, exclusao
from app.servicos.professor import atletas_do_professor
from sqlalchemy import select

PASTA = Path(__file__).parents[1] / "fixtures" / "feedback_professor"
EXEMPLOS_MAX = 10  # ADR 0019, item 5
EXEMPLO_MAX_CARACTERES = 500
COPIA_PALAVRAS = 8  # ADR 0019, item 7
JANELA_SEMANAS = 12  # ADR 0019, item 6


def carregar(nome: str) -> dict:
    return json.loads((PASTA / f"{nome}.json").read_text(encoding="utf-8"))


def momento(iso: str) -> datetime:
    return datetime.fromisoformat(iso)


# ------------------------------------------------------------------ corte e cópia
def cortar_exemplo(texto: str, maximo: int = EXEMPLO_MAX_CARACTERES) -> str:
    """No fim da última frase inteira que caiba; sem frase, na última palavra; sem reticências."""
    if len(texto) <= maximo:
        return texto
    frases = [m.end() for m in re.finditer(r"[.!?](?=\s|$)", texto) if m.end() <= maximo]
    if frases:
        return texto[: frases[-1]]
    return texto[: maximo + 1].rsplit(" ", 1)[0]


def _palavras(texto: str) -> list[str]:
    plano = "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c)).casefold()
    return re.findall(r"\w+", plano)


def copia_de_exemplo(texto: str, exemplos: list[str], n: int = COPIA_PALAVRAS) -> bool:
    """`n` palavras seguidas iguais (sem acento, sem maiúscula, sem pontuação) a um trecho de algum exemplo."""
    do_texto = _palavras(texto)
    trechos = {tuple(do_texto[i : i + n]) for i in range(len(do_texto) - n + 1)}
    for exemplo in exemplos:
        p = _palavras(exemplo)
        if any(tuple(p[i : i + n]) in trechos for i in range(len(p) - n + 1)):
            return True
    return False


# ------------------------------------------------------------------ provedor que grava
class ProvedorQueGrava(ProvedorFalso):
    """O provedor falso, guardando TUDO que iria ao provedor, por `completar` e por `conversar`."""

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.pedidos: list[str] = []

    def completar(self, sistema: str, usuario: str, timeout_s: float) -> str:
        self.pedidos.append(sistema + "\n" + usuario)
        return super().completar(sistema, usuario, timeout_s)

    def conversar(self, mensagens, ferramentas, timeout_s: float):
        self.pedidos.append(json.dumps([mensagens, ferramentas], ensure_ascii=False))
        return super().conversar(mensagens, ferramentas, timeout_s)


def redator(provedor: ProvedorFalso) -> Redator:
    return Redator(provedor, "falso", "falso")


# ------------------------------------------------------------------ banco sintético e passos
def semear(session, dados: dict, criacao_invertida: bool = False) -> dict:
    """Professores, alunos e vínculos das fixtures. Devolve o mundo: ids do banco por apelido e os feedbacks (ainda sem tabela, #753)."""
    assessoria = Assessoria(nome="Assessoria Fixture Feedback")
    session.add(assessoria)
    session.flush()
    professores, alunos = {}, {}
    ordem = (lambda d: list(d.items())[::-1]) if criacao_invertida else (lambda d: list(d.items()))
    for apelido, nome in ordem(dados["professores"]):
        p = Professor(assessoria_id=assessoria.id, nome=nome)
        session.add(p)
        session.flush()
        professores[apelido] = p.id
    for apelido, aluno in ordem(dados["alunos"]):
        a = Atleta(assessoria_id=assessoria.id, nome=aluno["nome"])
        session.add(a)
        session.flush()
        alunos[apelido] = a.id
        session.add(Conta(email=f"aluno-{apelido}@fixture.invalid", senha_hash="x", atleta_id=a.id))
        session.add(VinculoProfessorAtleta(
            professor_id=professores[aluno["professor"]], atleta_id=a.id,
            consentimento_em=momento(dados["consentimento_inicial"]), termo_versao=consentimento.TERMO_VIGENTE))
    session.commit()
    feedbacks = [dict(f) for f in dados["feedbacks"]]
    return {"professores": professores, "alunos": alunos, "donos": dados["alunos"],
            "feedbacks": feedbacks[::-1] if criacao_invertida else feedbacks}


def aplicar(session, mundo: dict, passo: dict, agora: datetime, pasta_fit: Path) -> None:
    tipo = passo["tipo"]
    if tipo == "novo_feedback":
        mundo["feedbacks"].append(dict(passo["feedback"]))
        return
    if tipo in ("apagar", "editar"):
        (f,) = [f for f in mundo["feedbacks"] if f["id"] == passo["feedback"]]
        if tipo == "apagar":
            mundo["feedbacks"].remove(f)
        else:
            f["texto"] = passo["texto"]
        return
    apelido = passo["aluno"]
    atleta_id, professor_id = mundo["alunos"][apelido], mundo["professores"][mundo["donos"][apelido]["professor"]]
    if tipo in ("desconectar_pelo_atleta", "desconectar_pelo_professor"):
        conexoes_vivas.desfazer(session, atleta_id, professor_id, tipo.rsplit("_", 1)[1], agora)
    elif tipo == "excluir_conta":
        exclusao.excluir_atleta(session, atleta_id, pasta_fit)
    elif tipo == "reconectar":
        session.add(VinculoProfessorAtleta(professor_id=professor_id, atleta_id=atleta_id,
                                           consentimento_em=momento(passo["em"]), termo_versao=consentimento.TERMO_VIGENTE))
    else:
        v = session.get(VinculoProfessorAtleta, (professor_id, atleta_id))
        if tipo == "revogar":
            v.consentimento_revogado_em = agora
        elif tipo == "termo_antigo":
            v.termo_versao = "termo@0"
        elif tipo == "sem_consentimento":
            v.consentimento_em = v.termo_versao = None
        else:
            raise ValueError(tipo)
    session.commit()


# ------------------------------------------------------------------ seleção e montagem de referência
Montar = Callable[..., "tuple[str, str]"]  # (session, mundo, professor_id, pacote, agora) -> (sistema, usuario)


def selecionar_exemplos(session, mundo: dict, professor_id: int, agora: datetime) -> list[dict]:
    """ADR 0019, item 3, regras 1 a 3: os 10 últimos do professor, de aluno visível, enviados desde o consentimento VIVO."""
    visiveis = set(session.scalars(select(Atleta.id).where(Atleta.id.in_(atletas_do_professor(professor_id, agora)))))
    escolhidos = []
    for f in mundo["feedbacks"]:
        atleta_id = mundo["alunos"][f["aluno"]]
        if mundo["professores"][f["professor"]] != professor_id or atleta_id not in visiveis:
            continue
        desde = session.get(VinculoProfessorAtleta, (professor_id, atleta_id)).consentimento_em
        if desde.tzinfo is None:  # o SQLite devolve sem fuso
            desde = desde.replace(tzinfo=agora.tzinfo)
        if momento(f["enviado_em"]) >= desde:
            escolhidos.append(f)
    return sorted(escolhidos, key=lambda f: momento(f["enviado_em"]))[-EXEMPLOS_MAX:]


def pedido(pacote: dict, exemplos: list[dict]) -> tuple[str, str]:
    """Regra 5: o exemplo é só texto e rótulo (escopo e, no treino, modalidade e tipo). O formato é livre para a API."""
    itens = [{"escopo": f["escopo"], "modalidade": f["modalidade"], "tipo": f["tipo"], "texto": cortar_exemplo(f["texto"])}
             for f in exemplos]
    return "prompt fixo sintético", json.dumps({"pacote": pacote, "exemplos": itens}, ensure_ascii=False)


def montar_de_referencia(session, mundo: dict, professor_id: int, pacote: dict, agora: datetime) -> tuple[str, str]:
    return pedido(pacote, selecionar_exemplos(session, mundo, professor_id, agora))


def conferir_pedidos(pedidos: list[str], mundo: dict, dados: dict, cenario: dict) -> list[str]:
    """O oráculo: devolve os problemas do que foi ao provedor (vazio = aprovado). Vale para qualquer formato de pedido."""
    if not pedidos:
        return ["nenhum_pedido"]
    tudo = "\n".join(pedidos)
    esperados = cenario["esperados"]
    problemas = []
    posicoes = []
    por_id = {f["id"]: f for f in mundo["feedbacks"]}
    originais = {f["id"]: f for f in dados["feedbacks"]}
    for ident in sorted(set(por_id) | set(originais)):
        textos = {f["texto"] for f in (por_id.get(ident), originais.get(ident)) if f}
        vigente = cortar_exemplo(por_id[ident]["texto"]) if ident in por_id else None
        if ident in esperados:
            if vigente not in tudo:
                problemas.append(f"faltou:{ident}")
            else:
                posicoes.append((esperados.index(ident), tudo.index(vigente)))
            textos.discard(por_id[ident]["texto"])  # só a versão antiga de um editado segue proibida
        problemas += [f"vazou:{ident}" for t in textos if cortar_exemplo(t) in tudo]
    if [p for _, p in sorted(posicoes)] != sorted(p for _, p in posicoes):
        problemas.append("ordem")  # o mais novo vai por último
    c_novo = any(i not in originais and por_id[i]["aluno"] == "c" for i in esperados)
    c_dentro = any(originais.get(i, {}).get("aluno") == "c" for i in esperados)
    if not c_dentro and (dados["marcador_desconectado"] in tudo or (not c_novo and dados["nome_sintetico"] in tudo)):
        problemas.append("vazou:aluno_desconectado")
    problemas += [f"identificacao:{a['nome']}" for a in dados["alunos"].values() if a["nome"] in tudo]
    if any(f["enviado_em"][:10] in tudo for f in dados["feedbacks"]):
        problemas.append("identificacao:data")
    return problemas


def rodar_cenario(session, dados: dict, cenario: dict, pacote: dict, pasta_fit: Path,
                  montar: Montar = montar_de_referencia, criacao_invertida: bool = False) -> list[str]:
    agora = momento(dados["agora"])
    mundo = semear(session, dados, criacao_invertida)
    for passo in cenario["passos"]:
        aplicar(session, mundo, passo, agora, pasta_fit)
    provedor = ProvedorQueGrava()
    sistema, usuario = montar(session, mundo, mundo["professores"][cenario["professor"]], pacote, agora)
    redator(provedor).redigir(sistema, usuario)
    return conferir_pedidos(provedor.pedidos, mundo, dados, cenario)


# ------------------------------------------------------------------ resumos
def dia_local(atividade: dict) -> date:
    if "dia" in atividade:
        return date.fromisoformat(atividade["dia"])
    return (momento(atividade["inicio_utc"]) + timedelta(minutes=atividade["fuso_min"])).date()  # ADR 0003


def estado_do_periodo(hoje: date, escopo: str, inicio: date, treinos: int | None = None) -> str:
    semanas = 2 if escopo == "quinzena" else 1
    if inicio.weekday() != 0:
        return "chave_invalida"
    if inicio + timedelta(days=7 * semanas - 1) >= hoje:  # fechada só quando o domingo já passou
        return "em_curso"
    ultima_fechada = hoje - timedelta(days=hoje.weekday() + 7)
    if inicio < ultima_fechada - timedelta(weeks=JANELA_SEMANAS - 1):
        return "fora_da_janela"
    return "sem_treinos" if treinos == 0 else "fechada"


def resumir(caso: dict, vigencias: list[dict]) -> dict:
    """Somas e contagens do período, no formato do `esperado` das fixtures. Carga e carga pela PSE nunca se somam entre si."""
    inicio = date.fromisoformat(caso["inicio"])
    segundas = [inicio + timedelta(weeks=i) for i in range(2 if caso["escopo"] == "quinzena" else 1)]
    semanas = [[a for a in caso["atividades"] if s <= dia_local(a) < s + timedelta(weeks=1)] for s in segundas]
    todas = [a for semana in semanas for a in semana]
    previstos = []
    for segunda, feitas in zip(segundas, semanas):
        validas = [v for v in vigencias if date.fromisoformat(v["vigente_desde"]) <= segunda]
        if not validas:
            previstos.append("sem_semana_padrao")
            continue
        plano = Counter(max(validas, key=lambda v: v["vigente_desde"])["tipos"])
        previstos.append({t: [n, sum(a["tipo"] == t for a in feitas)] for t, n in plano.items()})
    normal: dict[str, dict] = {}
    for a in todas:
        for _, estado, diferenca in a.get("metricas", []):
            n = normal.setdefault(a["tipo"], {"dentro": 0, "fora": 0, "aprendendo": 0, "fora_textos": []})
            n[estado] += 1
            if estado == "fora":
                n["fora_textos"].append(diferenca)
    saida = {
        "treinos": len(todas),
        "minutos": sum(a["min"] for a in todas),
        "por_modalidade": {m: {"treinos": len(g), "minutos": sum(a["min"] for a in g), "m": sum(a["m"] for a in g)}
                           for m in sorted({a["modalidade"] for a in todas}) for g in [[a for a in todas if a["modalidade"] == m]]},
        "semana_padrao": previstos,
        # ausência não é zero (adendo 25 da ADR 0004, ajuste 4): sem nenhum treino com o dado, a soma é `None`
        "carga_por_semana": [float(sum(c)) if c else None for c in ([a["carga"] for a in s if a["carga"] is not None] for s in semanas)],
        "treinos_sem_carga_por_semana": [sum(a["carga"] is None for a in s) for s in semanas],
        "ua_por_semana": [sum(u) if u else None for u in ([a["ua"] for a in s if a["ua"] is not None] for s in semanas)],
        "checkins": {"com": sum(a["atalhos"] is not None for a in todas), "sem": sum(a["atalhos"] is None for a in todas),
                     "atalhos": dict(Counter(x for a in todas for x in (a["atalhos"] or [])))},
    }
    if normal:
        saida["normal"] = normal
    if "forma" in caso:
        f = caso["forma"]
        saida["forma_estado"] = f["estado"]
        if f["estado"] == "ok":  # os números só saem em `ok` (ajuste 2)
            saida["forma_diferenca"] = {k: f["domingo"][k] - f["anterior"][k] for k in f["domingo"]}
    return saida


# ------------------------------------------------------------------ textos do pacote de período (adendo 25 da ADR 0004)
MENOS = "−"  # o sinal do TSB negativo (a API aceita "-" no texto do modelo, mas escreve este)


def _um_decimal(x: float) -> str:
    return f"{x:.1f}".replace(".", ",")


def tsb_texto(x: float) -> str:
    """Ajuste 3: sinal sempre explícito ("+2,0", "−13,0"); zero é "0,0"."""
    t = _um_decimal(abs(x))
    return t if t == "0,0" else ("+" if x > 0 else MENOS) + t


def diferenca_texto(d: float) -> str:
    """Ajuste 1: a diferença do domingo para o anterior, com a direção ("2,0 acima", "8,0 abaixo")."""
    d = round(d, 1)
    if d == 0:
        return "sem diferença"  # decisão da #816: o adendo 25 só traz "acima" e "abaixo"
    return f"{_um_decimal(abs(d))} {'acima' if d > 0 else 'abaixo'}"


def forma_do_pacote(forma: dict) -> dict:
    """O bloco `forma` do `fatos_periodo@1` a partir da entrada da fixture; os números só em `ok` (ajuste 2)."""
    saida = {"versao": "serie_carga@2", "estado": forma["estado"]}
    if forma["estado"] != "ok":
        return saida
    d, a = forma["domingo"], forma["anterior"]
    saida.update(ctl_texto=_um_decimal(d["ctl"]), atl_texto=_um_decimal(d["atl"]), tsb_texto=tsb_texto(d["tsb"]),
                 diferenca_ctl_texto=diferenca_texto(d["ctl"] - a["ctl"]), diferenca_atl_texto=diferenca_texto(d["atl"] - a["atl"]),
                 diferenca_tsb_texto=diferenca_texto(d["tsb"] - a["tsb"]))
    return saida


def _entrada_de_carga(carga: float | None, ua: int | None, sem_carga: int) -> dict:
    entrada = {"carga_texto": None if carga is None else f"{_um_decimal(carga)} pontos",
               "carga_pse_texto": None if ua is None else f"{ua} UA"}
    if sem_carga > 0:  # ajuste 4: só quando maior que 0
        entrada["treinos_sem_carga"] = sem_carga
    return entrada


def carga_do_pacote(escopo: str, esperado: dict) -> dict:
    """O bloco `carga`: na semana `{carga_texto, carga_pse_texto}`, na quinzena `{semanas[...]}`; `null` quando nenhum treino tem o dado."""
    entradas = [_entrada_de_carga(c, u, n) for c, u, n in
                zip(esperado["carga_por_semana"], esperado["ua_por_semana"], esperado["treinos_sem_carga_por_semana"])]
    if escopo == "semana":
        return entradas[0]
    return {"semanas": [{"semana": i + 1, **e} for i, e in enumerate(entradas)]}
