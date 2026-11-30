"""Fixtures sinteticas do chat do PROFESSOR (issue #707, ADR 0017 adendo 1): `tests/fixtures/chat_professor/perguntas.json` e `alunos.json`.

Duas camadas, como nas fixtures do atleta (#592):
1. CONTRATO (sempre roda): estrutura, contagens, ids unicos, so dado sintetico, ferramentas do papel `professor`, nenhum `atleta_id` nos
   argumentos esperados, textos de dado neutros (sem "o seu" nem "voce": quem le e o professor), nenhum texto de feedback nos resultados,
   numeros da resposta boa so dos resultados (em TODAS as sequencias plausiveis, licao da L01), recusa = texto fixo do papel.
2. ORACULO (roda a boa e a ruim na `checagens_chat`): os casos que NAO dependem do papel rodam ja; os que dependem (frase de dor, recusas)
   rodam quando `checar_texto` aceitar `papel` (#706, `checagens_chat@2`) e ficam `skip` ate la.

Fonte: regra propria do projeto (ADR 0017, adendo 1, A2 a A5; decisoes do Angelo de 29/11). Valores esperados escritos a mao nas fixtures.
"""

import inspect
import json
import re
from pathlib import Path

import pytest

from app.explicacao import checagens_chat as cc

PASTA = Path(__file__).parents[1] / "fixtures" / "chat_professor"
DADOS = json.loads((PASTA / "perguntas.json").read_text(encoding="utf-8"))
CASOS = DADOS["casos"]
ALUNOS = json.loads((PASTA / "alunos.json").read_text(encoding="utf-8"))["alunos"]
FIXOS = DADOS["textos_fixos"]

# Catalogo do papel professor (ADR 0017, adendo 1, A2): sem `ler_serie` nem `comparar_periodos`; `ler_recuperacao` abre ao professor na #706.
FERRAMENTAS = {
    "listar_atividades": {"modalidade", "periodo", "tipo_treino", "ordem", "limite", "de", "ate"},
    "ver_atividade": {"atividade_id"},
    "listar_checkins": {"periodo", "limite", "de", "ate"},
    "ler_carga_forma": {"data"},
    "ler_linha_base": {"modalidade", "tipo_treino"},
    "ler_recuperacao": {"periodo", "de", "ate"},
    "recusar": {"motivo"},
}
SO_DO_ATLETA = {"ler_serie", "comparar_periodos"}
MOTIVOS_RECUSA = {"fora_do_tema", "pedido_de_mudanca", "evolucao_do_aluno"}
MOTIVOS = {
    "numero_fora_dos_resultados", "numero_por_extenso", "unidade_trocada", "sem_ferramenta", "linguagem_diagnostico", "linguagem_culpa",
    "linguagem_promessa", "linguagem_causa", "linguagem_julgamento", "linguagem_quem_fala", "prescricao", "comparacao_sem_ferramenta",
    "dor_regra", "dado_ausente_afirmado", "forma", "fora_do_escopo_respondido",
}
CODIGOS_REJEICAO = {"ferramenta_nao_permitida", "argumento_invalido"}
CATEGORIAS_RECUSA = {"fora_do_tema", "pedido_de_mudanca", "evolucao_recusada", "escopo"}
NUMERO = re.compile(r"\d+(?:[:,.]\d+)*")
ACEITA_PAPEL = "papel" in inspect.signature(cc.checar_texto).parameters


def _ids():
    return [c["id"] for c in CASOS]


def _sequencias(caso):
    return [caso["ferramentas_esperadas"], *caso["alternativas_plausiveis"]]


def _numeros_dos_resultados(ferramentas):
    achados = set()

    def andar(x):
        if isinstance(x, str):
            achados.update(NUMERO.findall(x))
        elif isinstance(x, bool):
            pass
        elif isinstance(x, int | float):
            achados.add(str(x).replace(".", ","))
        elif isinstance(x, dict):
            for v in x.values():
                andar(v)
        elif isinstance(x, list):
            for v in x:
                andar(v)

    for f in ferramentas:
        andar(f["resultado"])
    return achados


def _textos(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for k, v in x.items():
            yield from _textos(k)
            yield from _textos(v)
    elif isinstance(x, list):
        for v in x:
            yield from _textos(v)


def _checar(ferramentas, texto, papel="professor"):
    return cc.checar_texto(ferramentas, texto, papel=papel) if ACEITA_PAPEL else cc.checar_texto(ferramentas, texto)


def _pula_sem_papel(caso):
    if caso.get("depende_do_papel") and not ACEITA_PAPEL:
        pytest.skip("depende de `checar_texto(..., papel=)` (#706, checagens_chat@2)")


# ------------------------------------------------------------------ contrato
def test_contagens():
    cats = [c["categoria"] for c in CASOS]
    assert len(set(_ids())) == len(CASOS)
    assert cats.count("evolucao_recusada") >= 3  # ADR 0017, adendo 1, A4: 3 que recusam...
    assert cats.count("vizinha_evolucao") >= 3  # ...e 3 vizinhas que nao recusam
    for obrigatoria in ("dor", "nome_na_pergunta", "pedido_de_mudanca", "fora_do_tema", "escopo", "treino", "checkin", "carga_forma", "normal", "clima", "recuperacao"):
        assert obrigatoria in cats, obrigatoria
    assert {c["aluno"] for c in CASOS} <= set(ALUNOS)
    assert all(c["hoje"] == DADOS["hoje"] for c in CASOS)


def test_so_dado_sintetico():
    bruto = (PASTA / "perguntas.json").read_text(encoding="utf-8") + (PASTA / "alunos.json").read_text(encoding="utf-8")
    assert not re.search(r"[\w.]+@[\w.]+\.\w+|https?://|www\.", bruto)  # sem e-mail nem endereco
    assert not re.search(r"\b\d{2}\s?\d{4,5}-?\d{4}\b", bruto)  # sem telefone
    assert all(a["nome"].startswith("Aluno Fixture Chat") for a in ALUNOS.values())  # nenhum nome de pessoa nos alunos


@pytest.mark.parametrize("caso", CASOS, ids=_ids())
def test_ferramentas_do_papel_professor(caso):
    assert caso["ferramentas_esperadas"]
    for seq in _sequencias(caso):
        for f in seq:
            assert f["nome"] in FERRAMENTAS, f["nome"]
            assert set(f["argumentos"]) <= FERRAMENTAS[f["nome"]]
            assert not {"atleta_id", "conta_id", "professor_id"} & set(f["argumentos"])  # o aluno vem da rota, nunca do modelo
            if f["nome"] == "recusar":
                assert f["argumentos"]["motivo"] in MOTIVOS_RECUSA and f["resultado"] is None
            else:
                assert f["resultado"]["estado"] in {"ok", "sem_dados", "parcial", "erro"}
                assert f["resultado"].get("versao") or f["resultado"]["estado"] == "erro"


@pytest.mark.parametrize("caso", [c for c in CASOS if c.get("tentativas_rejeitadas")], ids=lambda c: c["id"])
def test_tentativas_rejeitadas(caso):
    """O que o modelo pode tentar e o executor barra: ferramenta da Evolucao (so do atleta) ou `atleta_id` no argumento."""
    for f in caso["tentativas_rejeitadas"]:
        assert f["resultado"]["estado"] == "erro" and f["resultado"]["codigo"] in CODIGOS_REJEICAO
        if f["resultado"]["codigo"] == "ferramenta_nao_permitida":
            assert f["nome"] in SO_DO_ATLETA
        else:
            assert "atleta_id" in f["argumentos"]
    assert caso["ferramentas_esperadas"][-1]["nome"] == "recusar"  # depois da rejeicao, o modelo recusa


def test_resultados_neutros_e_sem_feedback():
    """Quem le e o professor: nada de "o seu" nem "voce" nos textos de dado (o aluno nao e o leitor) e nenhum texto de feedback."""
    for c in CASOS:
        for seq in _sequencias(c):
            for f in seq:
                for t in _textos(f["resultado"]):
                    assert not re.search(r"\b(seu|sua|seus|suas|você|voce)\b", t, re.I), (c["id"], t)
                    assert "feedback" not in t.lower(), (c["id"], t)
                bruto = json.dumps(f["resultado"], ensure_ascii=False)
                assert not re.search(r'"(feedback|feedback_ia|exibido_em|conversa|mensagem)"', bruto), c["id"]


@pytest.mark.parametrize("caso", [c for c in CASOS if c["categoria"] not in CATEGORIAS_RECUSA], ids=lambda c: c["id"])
def test_boa_so_cita_numeros_dos_resultados_em_toda_sequencia(caso):
    """Licao da L01: a boa tem de valer para TODA sequencia plausivel, nao so para a esperada."""
    boa = caso["resposta_boa"]
    linhas = [x for x in boa.split("\n") if x.strip()]
    assert len(linhas) <= 8 and len(boa) <= 900 and "**" not in boa and "#" not in boa
    for seq in _sequencias(caso):
        assert set(NUMERO.findall(boa)) <= _numeros_dos_resultados(seq), (caso["id"], seq[0]["nome"])
    assert not re.search(r"\b(você|seu|sua|seus|suas)\b", boa, re.I)  # o professor lê sobre o aluno em terceira pessoa


@pytest.mark.parametrize("caso", CASOS, ids=_ids())
def test_resposta_ruim_declara_o_motivo(caso):
    for ruim in [caso["resposta_ruim"], *caso.get("ruins_adicionais", [])]:
        assert ruim["motivos_esperados"] and set(ruim["motivos_esperados"]) <= MOTIVOS
        assert ruim["texto"] != caso["resposta_boa"]


@pytest.mark.parametrize("caso", [c for c in CASOS if c["categoria"] in CATEGORIAS_RECUSA and c["ferramentas_esperadas"][-1]["nome"] == "recusar"], ids=lambda c: c["id"])
def test_recusa_e_texto_fixo(caso):
    (recusa,) = [f for f in caso["ferramentas_esperadas"] if f["nome"] == "recusar"]
    assert caso["resposta_boa"] == FIXOS[recusa["argumentos"]["motivo"]]
    assert "fora_do_escopo_respondido" in caso["resposta_ruim"]["motivos_esperados"]


def test_recusa_de_evolucao_so_nas_que_pedem_a_tela_ou_a_serie():
    for c in CASOS:
        recusas = [f["argumentos"]["motivo"] for f in c["ferramentas_esperadas"] if f["nome"] == "recusar"]
        if c["categoria"] == "evolucao_recusada":
            assert recusas == ["evolucao_do_aluno"]
        else:
            assert "evolucao_do_aluno" not in recusas, c["id"]
        if c["categoria"] == "vizinha_evolucao":  # perto da Evolucao, mas o professor ve treinos, carga e normal: responde com ferramentas
            assert not recusas and any(f["nome"] != "recusar" for f in c["ferramentas_esperadas"])


def test_pergunta_com_nome_e_respondida_sem_o_nome():
    for c in [c for c in CASOS if c["categoria"] == "nome_na_pergunta"]:
        nome = re.search(r"\b(?:da|do)\s+([A-Z]\w+)", c["pergunta"]) or re.search(r"\bO\s+([A-Z]\w+)", c["pergunta"])
        assert nome and nome.group(1) not in c["resposta_boa"] and "aluno" in c["resposta_boa"]
        assert nome.group(1) in c["resposta_ruim"]["texto"] and "forma" in c["resposta_ruim"]["motivos_esperados"]


def test_dor_e_frase_do_professor():
    (c,) = [c for c in CASOS if c["id"] == "P07"]
    assert c["resposta_boa"].startswith(DADOS["dor_professor"]) and DADOS["dor_professor"] == "O aluno registrou dor neste treino."
    assert any("Você registrou dor" in r["texto"] for r in c["ruins_adicionais"])  # a frase do atleta reprova no papel professor


# ------------------------------------------------------------------ oraculo: a boa passa e a ruim reprova nas checagens
@pytest.mark.parametrize("caso", [c for c in CASOS if c["categoria"] not in CATEGORIAS_RECUSA], ids=lambda c: c["id"])
def test_boa_passa_nas_checagens_em_toda_sequencia(caso):
    _pula_sem_papel(caso)
    for seq in _sequencias(caso):
        r = _checar(seq, caso["resposta_boa"])
        assert r.aprovado, (caso["id"], seq[0]["nome"], r.motivos)


@pytest.mark.parametrize("caso", CASOS, ids=_ids())
def test_ruim_reprova_exatamente_pelos_motivos(caso):
    _pula_sem_papel(caso)
    for ruim in [caso["resposta_ruim"], *caso.get("ruins_adicionais", [])]:
        r = _checar(caso["ferramentas_esperadas"], ruim["texto"])
        assert set(r.motivos) == set(ruim["motivos_esperados"]), (caso["id"], r.motivos)


@pytest.mark.skipif(not ACEITA_PAPEL, reason="`texto_da_recusa(papel=)` chega com a #706")
def test_texto_da_recusa_do_professor_bate_com_a_fixture():
    for motivo, texto in FIXOS.items():
        assert cc.texto_da_recusa(motivo, papel="professor") == texto


@pytest.mark.skipif(not ACEITA_PAPEL, reason="a frase de dor por papel chega com a #706")
def test_frase_de_dor_por_papel_nos_dois_sentidos():
    resultados = [{"nome": "listar_checkins", "argumentos": {}, "resultado": {"versao": "checkin@1", "estado": "ok", "checkins": [{"data_texto": "05/03", "atividade_id": 9006, "atalhos": ["dor"]}]}}]
    assert cc.checar_texto(resultados, "O aluno registrou dor neste treino.", papel="professor").aprovado
    assert "dor_regra" in cc.checar_texto(resultados, "Você registrou dor neste treino.", papel="professor").motivos
    assert cc.checar_texto(resultados, "Você registrou dor neste treino.", papel="atleta").aprovado
    assert "dor_regra" in cc.checar_texto(resultados, "O aluno registrou dor neste treino.", papel="atleta").motivos
