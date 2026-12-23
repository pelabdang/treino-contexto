"""Ensaio do botão "Gerar feedback da IA" de semana e quinzena com o provedor falso (issue #836; ADR 0019, itens 4 a 8).

Antes da rodada no Groq: o pedido que o botão grava, para cada pacote sintético de período (R01 a R08, semana e quinzena, montados pela função
pura `fatos_periodo` a partir de `resumos.json`), (1) respeita o teto de 3.500 caracteres do pacote e o de 4.000 do prompt, (2) leva só o prompt e
o pacote, sem exemplo, sem texto de professor, sem data, observação, sono, VFC nem FC de repouso, e (3) na segunda tentativa leva só
`reprovado_antes_por` com códigos. Fonte: regra própria do projeto, sem artigo. Nota: docs/modulos/camada-llm.md.
"""

import importlib.util
import json
import re
import sys
from datetime import UTC, date, datetime
from pathlib import Path

import pytest
from app.db.models import Atleta
from app.explicacao import fatos_periodo as fp
from app.llm import limites_feedback as lim
from app.llm import prompt_periodo
from app.llm.camada import ProvedorFalso, Redator
from app.servicos import feedback_ia_periodo

_dir = Path(__file__).parents[1] / "explicacao"
_spec = importlib.util.spec_from_file_location("test_fatos_periodo_836", _dir / "test_fatos_periodo.py")
FP = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = FP
_spec.loader.exec_module(FP)

PERIODOS = FP.PERIODOS
EXEMPLOS = FP.O.carregar("exemplos")
AGORA = datetime(2030, 3, 20, 12, 0, tzinfo=UTC)
INICIO = date(2030, 3, 4)
PALAVRAS_QUE_O_PEDIDO_NAO_TEM = ("exemplo", "observação", "observacao", "dormiu")
PALAVRAS_QUE_O_PACOTE_SEM_RECUPERACAO_NAO_TEM = ("sono", "vfc", "repouso")  # o prompt `@3` (#897) as cita; o pacote sem o bloco, não
# "recuperação" aparece no prompt só como "não cite recuperação" (regra do prompt); no pacote e no corpo do usuário não pode existir.
PALAVRAS_QUE_O_PACOTE_NAO_TEM = ("recuperação", "recuperacao")
DATA = re.compile(r"\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}(/\d{2,4})?")



class Gravador(ProvedorFalso):
    """Responde sempre com um texto que reprova (sem verbo, com elogio) e GRAVA cada pedido."""

    def __init__(self):
        super().__init__()
        self.pedidos = []

    def completar(self, sistema, usuario, timeout_s):
        self.pedidos.append((sistema, usuario))
        return "Ótimo treino, parabéns!"




def _casos():
    return [(i, PERIODOS[i]["escopo"]) for i in sorted(PERIODOS)]


@pytest.mark.parametrize("ident,escopo", _casos())
def test_o_pedido_gravado_respeita_tetos_e_nao_leva_nada_sensivel(session, monkeypatch, ident, escopo):
    pacote = fp.fatos_periodo(FP._entrada(PERIODOS[ident]))
    monkeypatch.setattr(feedback_ia_periodo, "_fatos_do_periodo", lambda *a, **k: json.loads(json.dumps(pacote)))
    a = Atleta(nome="Atleta Ficticio")
    session.add(a)
    session.commit()
    prov = Gravador()
    feedback_ia_periodo.pedir(session, a.id, escopo, INICIO, Redator(prov, "falso", "falso-1"), lambda: AGORA)
    assert len(prov.pedidos) == 2  # reprovou: uma nova tentativa, e só uma
    assert len(prompt_periodo.TEXTO) <= lim.PROMPT_MAX_CARACTERES
    assert fp.tamanho(pacote) <= lim.PACOTE_MAX_CARACTERES
    for sistema, usuario in prov.pedidos:
        assert sistema == prompt_periodo.TEXTO
        baixo = (sistema + usuario).casefold()
        for proibida in PALAVRAS_QUE_O_PEDIDO_NAO_TEM:
            assert proibida not in baixo, proibida
        for proibida in PALAVRAS_QUE_O_PACOTE_SEM_RECUPERACAO_NAO_TEM:
            assert proibida not in usuario.casefold(), proibida
        assert not DATA.search(sistema + usuario)
        for proibida in PALAVRAS_QUE_O_PACOTE_NAO_TEM:
            assert proibida not in usuario.casefold(), proibida
        for ex in EXEMPLOS["feedbacks"]:  # nenhum texto de professor (nem o marcador do aluno) vai no pedido
            assert ex["texto"] not in usuario and ex["texto"] not in sistema
        assert "MARCADOR" not in sistema + usuario
    primeiro, segundo = (json.loads(u) for _, u in prov.pedidos)
    assert primeiro == {"fatos": pacote}
    assert set(segundo) == {"fatos", "reprovado_antes_por"} and segundo["fatos"] == pacote
    codigos = segundo["reprovado_antes_por"]
    assert codigos and all(re.fullmatch(r"[a-z_]+", c) for c in codigos)
    assert "Ótimo" not in prov.pedidos[1][1]  # o texto reprovado não volta


def test_ensaio_cobre_semana_e_quinzena():
    assert {e for _, e in _casos()} == {"semana", "quinzena"}
