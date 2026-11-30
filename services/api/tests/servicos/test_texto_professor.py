"""Forma neutra dos textos prontos para o professor (#723) e tamanho maximo das frases da ficha (tabela da Lia, #717)."""

import re

import pytest

from app.servicos import carga_textos as ct
from app.servicos import frase_forma as ff
from app.servicos import conexoes_vivas as vivas
from app.servicos.texto_professor import neutralizar, neutro

SEGUNDA_PESSOA = re.compile(r"\b(seu|sua|seus|suas|você)\b", re.IGNORECASE)
FICHA_FRASE_ANALISE_MAX = 140  # "ficha, frase de analise (Resumo)"
SEM_DADO_SECAO_MAX = 70


@pytest.mark.parametrize("atleta,professor", [
    ("Você registrou dor neste treino.", "O aluno registrou dor neste treino."),
    ("Você editou o check-in. O feedback será refeito.", "O aluno editou o check-in. O feedback será refeito."),
    ("Seu condicionamento está em 40.", "O condicionamento do aluno está em 40."),
    ("Em 14 dias, seu condicionamento subiu de 30 para 40.", "Em 14 dias, o condicionamento do aluno subiu de 30 para 40."),
    ("Ainda aprendendo a sua forma: faltam 23 dias de histórico para estimar.", "Ainda aprendendo a forma do aluno: faltam 23 dias de histórico para estimar."),
    ("Sem a FC de repouso e a máxima no seu perfil, não dá para estimar a carga deste treino.",
     "Sem a FC de repouso e a máxima no perfil do aluno, não dá para estimar a carga deste treino."),
    ("Pace dentro do seu normal para treino leve: 5:30. Isto compara com o seu histórico; não diz se o treino foi bom ou ruim.",
     "Pace dentro do normal do aluno para treino leve: 5:30. Isto compara com o histórico do aluno; não diz se o treino foi bom ou ruim."),
    ("Sua fadiga (4) está acima do seu condicionamento (3): seus últimos dias tiveram mais carga do que o seu ritmo das últimas semanas.",
     "A fadiga (4) está acima do condicionamento (3): os últimos dias tiveram mais carga do que o ritmo das últimas semanas."),
    ("Sem possessivo nem segunda pessoa.", "Sem possessivo nem segunda pessoa."),
])
def test_forma_neutra_de_cada_frase(atleta, professor):
    assert neutro(atleta) == professor


def test_o_texto_do_feedback_sai_como_foi_escrito():
    """Decisao do Theo (#724): feedback da IA ou do professor nao passa pela neutralizacao; a mensagem pronta do sistema passa."""
    corpo = {"feedback": {"estado": "pronto", "texto": "Você correu bem; seu pace ficou no seu normal.", "mensagem": "Você editou o check-in."}}
    assert neutralizar(corpo) == {"feedback": {"estado": "pronto", "texto": "Você correu bem; seu pace ficou no seu normal.",
                                               "mensagem": "O aluno editou o check-in."}}


def test_o_que_o_aluno_escreveu_nao_e_reescrito():
    corpo = {"checkin": {"texto": "Meu joelho incomodou, seu Carlos", "pse_texto": "Você sentiu"}, "observacao_texto": "Sua dica ajudou",
             "frase": "Seu normal", "lista": [{"observacao_texto": "Você viu?"}, {"texto": "Seu x"}]}
    assert neutralizar(corpo) == {"checkin": {"texto": "Meu joelho incomodou, seu Carlos", "pse_texto": "O aluno sentiu"},
                                  "observacao_texto": "Sua dica ajudou", "frase": "O normal do aluno",
                                  "lista": [{"observacao_texto": "Você viu?"}, {"texto": "O x do aluno"}]}


def test_toda_frase_da_forma_vira_neutra_e_cabe_na_frase_de_analise():
    modelos = [*ff.TEXTOS_FAIXA.values(), *ff.TEXTOS_TENDENCIA.values(), ff.TEXTO_SEM_TREINO]
    for t in modelos:
        n = neutro(t)
        assert not SEGUNDA_PESSOA.search(n), n
        preenchida = n.replace("{F}", "999").replace("{C}", "999").replace("{C14}", "999")  # o pior caso: CTL e ATL de 3 digitos
        assert len(preenchida) <= FICHA_FRASE_ANALISE_MAX, (len(preenchida), n)


def test_o_texto_do_aprendendo_e_os_motivos_da_carga_ficam_neutros():
    for t in (ct.aprendendo_texto(23), ct.aprendendo_texto(1), *ct.MOTIVO_TEXTO.values()):
        assert not SEGUNDA_PESSOA.search(neutro(t)), t


def test_sem_treino_em_14_dias_cabe_em_uma_linha_da_lista():
    assert vivas.SEM_TREINO_TEXTO == "Sem treino em 14 dias" and len(vivas.SEM_TREINO_TEXTO) <= 28


def test_as_frases_de_lista_do_professor_cabem_no_maximo_da_tabela_da_lia():
    from datetime import datetime, timezone
    assert len(vivas.DIAS_CURTOS) == 7
    pior_ultimo = "Último treino: sáb, 29/11"
    assert len(pior_ultimo) <= 28
    assert len(f"Conectado desde {datetime(2026, 11, 29, tzinfo=timezone.utc):%d/%m/%y}") <= 28
