"""Leitor de campos da forma (#932, Meta 21, P5): testa o leitor ISOLADO; a ligação às checagens (P6, #933) é testada em test_checagens_forma_933.py e no corpus.

Valores esperados escritos à mão, sobre os pacotes sintéticos do corpus de forma (`fixtures/forma/pacotes.json`). Fonte: ADR 0013, adendo 7
(regra própria do projeto, sem artigo). Nenhum texto de modelo, nenhum dado real, sem Groq.
"""

import json
from pathlib import Path

import pytest
from app.explicacao import checagens as fb
from app.explicacao import checagens_periodo as cp
from app.explicacao import checagens_rascunho as cr
from app.explicacao import forma_campos as ff

PASTA = Path(__file__).parent / "fixtures" / "forma"
PACOTES = json.loads((PASTA / "pacotes.json").read_text(encoding="utf-8"))
CASOS = {c["id"]: c for arq in sorted(PASTA.glob("[0-9]*.json")) for c in json.loads(arq.read_text(encoding="utf-8"))["casos"]}
EXEMPLOS = ["Semana tranquila: três treinos leves e um longo, tudo dentro do planejado. Vamos manter essa base."]

# ADR 0013, adendo 7, seção 7: os 17 casos que a leitura por campos resolve e os 7 de lista fechada, que ela NÃO resolve.
FALSOS_REPROVADOS = ["F1-01", "F1-02", "F1-03", "F1-04", "F1-05", "F1-06", "F3-03", "F3-04", "F4-11", "F5-15", "F5-17", "F6-10", "F6-12"]
FALSOS_APROVADOS_POR_CAMPO = ["F7-01", "F7-02", "F7-06", "F7-07"]
LISTA_FECHADA = ["F1-10", "F7-03", "F7-04", "F7-05", "F7-08", "F7-09", "F7-10"]


def ler(pacote: str, linha: str) -> ff.Leitura:
    return ff.ler_linha(PACOTES[pacote], linha)


def tipos(leitura: ff.Leitura) -> list[str]:
    return [c.tipo for c in leitura.campos]


def motivos_de_hoje(caso) -> tuple[str, ...]:
    pacote = PACOTES[caso["pacote"]]
    if caso["alvo"] == "feedback":
        return fb.checar_texto(pacote, caso["texto"]).motivos
    if caso["alvo"] == "periodo":
        return cp.checar_texto(pacote, caso["texto"]).motivos
    return cr.checar_texto(pacote, caso["texto"], EXEMPLOS, []).motivos


# --- o módulo ------------------------------------------------------------------------------------------------------------------------


def test_versao_e_codigos_novos_definidos_aqui():
    assert ff.VERSAO == "forma_campos@2"
    assert ff.MOTIVOS == ("forma_sobra_fora_dos_campos", "forma_campo_nao_sustentado")
    assert set(ff.MOTIVOS) <= set(fb.MOTIVOS) and set(ff.MOTIVOS) <= set(cp.MOTIVOS)  # ligado na P6 (#933): as checagens de treino e período os emitem


def test_versoes_da_p6():
    """P6 (#933): treino e período sobem juntos (a forma é compartilhada); o rascunho (P7) e o chat não usam a leitura e não sobem."""
    assert (fb.VERSAO, cp.VERSAO, cr.VERSAO) == ("checagens_feedback@11", "checagens_periodo@7", "checagens_rascunho@4")


def test_o_leitor_e_isolado_e_so_usa_stdlib():
    fonte = (Path(ff.__file__)).read_text(encoding="utf-8")
    importados = {linha.split()[1].split(".")[0] for linha in fonte.splitlines() if linha.startswith(("import ", "from "))}
    assert importados <= {"re", "unicodedata", "dataclasses"}


def test_funcao_pura_mesma_entrada_mesma_leitura():
    a = ler("tp02", "Carga: 130,0 pontos e 660 UA pela PSE.")
    assert a == ler("tp02", "Carga: 130,0 pontos e 660 UA pela PSE.")


# --- um teste por campo ----------------------------------------------------------------------------------------------------------------


def test_rotulo_valor_e_unidade_resolvem_a_medida_pela_unidade():
    # "Carga" sozinha resolve pela unidade: 130,0 pontos é carga em pontos, 660 UA é carga pela PSE (os dois estão no pacote tp02)
    leitura = ler("tp02", "Carga: 130,0 pontos e 660 UA pela PSE.")
    assert tipos(leitura) == ["rotulo", "valor", "valor"]
    assert [c.texto for c in leitura.campos] == ["Carga", "130,0 pontos", "660 UA"]
    assert leitura.motivos == () and leitura.sobra == () and leitura.aprova_sem_verbo


def test_valor_de_outra_medida_reprova_mesmo_existindo_no_pacote():
    # CTL do pacote é 30,0 e ATL 28,0: o valor da ATL escrito como CTL reprova (F7-01 em miniatura)
    assert ler("tp02", "A forma tem CTL 30,0, ATL 28,0 e TSB +2,0.").motivos == ()
    trocado = ler("tp02", "A forma tem CTL 28,0, ATL 30,0 e TSB +2,0.")
    assert trocado.motivos == (ff.CAMPO_NAO_SUSTENTADO,)
    assert [c.texto for c in trocado.nao_sustentados()] == ["28,0", "30,0"]


def test_valor_com_unidade_trocada_ou_numero_sem_pacote_reprova():
    assert ler("tp02", "Carga: 130,0 pontos e 700 UA pela PSE.").motivos == (ff.CAMPO_NAO_SUSTENTADO,)
    assert ler("tp02", "Carga: 130,0 UA.").motivos == (ff.CAMPO_NAO_SUSTENTADO,)  # 130,0 existe, mas é em pontos


def test_esforco_confere_o_numero_e_o_texto_entre_parenteses():
    ok = ler("f01", "Você marcou esforço 4 (um pouco difícil), sensação 4 (bem) e nada a relatar.")
    assert ok.motivos == () and tipos(ok).count("parentese") == 2
    assert ler("f01", "Você marcou esforço 11 (um pouco difícil), sensação 4 (bem).").motivos == (ff.CAMPO_NAO_SUSTENTADO,)
    assert ler("f01", "Você marcou esforço 4 (muito difícil), sensação 4 (bem).").motivos == (ff.CAMPO_NAO_SUSTENTADO,)


def test_contagem_n_de_t_confere_n_e_t_na_ordem_e_da_mesma_medida():
    assert ler("tp02_sono_poucas", "Sono: 3 de 7 noites com dado nesta semana.").motivos == ()
    assert ler("tp02_sono_poucas", "Sono: 7 de 3 noites com dado nesta semana.").motivos == (ff.CAMPO_NAO_SUSTENTADO,)  # ordem trocada
    assert ler("tp02_sono_poucas", "Sono: 3 de 8 noites com dado nesta semana.").motivos == (ff.CAMPO_NAO_SUSTENTADO,)
    # 4 de 7 é da FC de repouso (tp02_fc_poucas), não do sono
    assert ler("tp02_fc_poucas", "FC de repouso: 4 de 7 noites com dado nesta semana.").motivos == ()
    assert ler("tp02_sono_poucas", "FC de repouso: 3 de 7 noites com dado nesta semana.").motivos == (ff.CAMPO_NAO_SUSTENTADO,)  # fora do pacote


def test_contagem_de_treinos_por_contexto():
    assert ler("tp02", "Foram 3 treinos de corrida na semana, com 155 min e 26,00 km.").motivos == ()
    assert ler("tp02", "Foram 2 treinos de corrida na semana, com 155 min e 26,00 km.").motivos == (ff.CAMPO_NAO_SUSTENTADO,)
    assert ler("tp02", "Você registrou dor em 2 treinos.").motivos == ()  # dor: 2 treinos no pacote, comparada com a contagem do atalho
    assert ler("tp02", "Você registrou dor em 3 treinos.").motivos == (ff.CAMPO_NAO_SUSTENTADO,)
    assert ler("tp03", "Há 1 treino sem carga em pontos.").motivos == ()  # treinos_sem_carga = 1 em tp03


def test_leves_previsto_e_feito_vem_do_mesmo_tipo_e_da_mesma_semana():
    assert ler("tp02", "Leves: previsto 1, feito 2.").motivos == ()
    assert ler("tp02", "Leves: previsto 1, feito 3.").motivos == (ff.CAMPO_NAO_SUSTENTADO,)


def test_direcao_igual_ao_estado_da_medida():
    assert ler("f01", "A FC média foi 146 bpm, dentro do seu normal.").motivos == ()
    assert ler("f01", "A FC média foi 146 bpm, fora do seu normal.").motivos == (ff.CAMPO_NAO_SUSTENTADO,)  # F7-07
    assert ler("f01", "Seu pace médio foi 5:44/km, perto da mediana de 5:48/km.").motivos == ()
    # aprendendo e poucas_noites não têm direção
    assert ler("f03", "Seu pace médio foi 5:43/km, dentro do seu normal.").motivos == (ff.CAMPO_NAO_SUSTENTADO,)
    assert ler("tp02_sono_poucas", "Sono: 3 de 7 noites com dado nesta semana, abaixo do normal.").motivos == (ff.CAMPO_NAO_SUSTENTADO,)


def test_ambos_distribui_a_direcao_e_todos_precisam_do_mesmo_estado():
    linha = "Pace de 5:44/km e FC média de 146 bpm, ambos dentro do seu normal."
    assert ler("f01", linha).motivos == ()
    # a carga por hora e a FC média de f02 não têm o mesmo estado que o pace: "ambos dentro" reprova
    estados = {m["chave"]: m["estado"] for m in PACOTES["f02"]["linha_base"]["metricas"]}
    assert estados["melhor_pace"] == "fora"  # f02 tem pelo menos uma medida fora do normal


def test_comparacao_mediana_so_onde_o_pacote_traz():
    assert ler("f01", "A mediana é 5:48/km nos 11 treinos leves das últimas 12 semanas.").motivos == ()
    assert ler("f03", "Seu pace médio foi 5:43/km, perto da mediana.").motivos == (ff.CAMPO_NAO_SUSTENTADO,)  # aprendendo: sem mediana


def test_periodo_da_frase_confere_com_o_escopo():
    assert ler("tp04_sono_poucas", "Sono: 5 de 14 noites com dado nesta quinzena.").motivos == ()
    assert ler("tp04_sono_poucas", "Sono: 5 de 14 noites com dado nesta semana.").motivos == (ff.CAMPO_NAO_SUSTENTADO,)


def test_ausencia_so_passa_se_o_pacote_diz_a_ausencia():
    assert ler("f06", "Nenhuma carga em pontos neste treino.").motivos == ()  # f06: sem_carga
    assert ler("f01", "Nenhuma carga em pontos neste treino.").motivos == (ff.CAMPO_NAO_SUSTENTADO,)  # f01 tem 38,5 pontos
    assert ler("tp03", "Não há carga em pontos neste treino.").motivos == ()
    assert ler("tp02", "Sem forma calculada por enquanto.").motivos == (ff.CAMPO_NAO_SUSTENTADO,)  # tp02 tem a forma
    assert ler("tp04", "Sem forma calculada por enquanto.").motivos == ()
    assert ler("tp04", "Há poucos dias de histórico para calcular a forma.").aprova_sem_verbo
    assert ler("tp02", "Há poucos dias de histórico para calcular a forma.").motivos == (ff.CAMPO_NAO_SUSTENTADO,)
    assert ler("tp02_sono_poucas", "Sono: 3 de 7 noites com dado nesta semana, sem comparação com o normal.").motivos == ()
    assert ler("tp02", "FC de repouso: sem comparação com o normal.").motivos == (ff.CAMPO_NAO_SUSTENTADO,)  # fc_repouso fora do pacote


def test_medida_fora_do_pacote_reprova_o_rotulo():
    assert ler("f01", "Sono: 7 h 10 min na noite anterior.").motivos[-1] == ff.CAMPO_NAO_SUSTENTADO  # f01 não tem recuperação
    assert ler("tp02_sono_dentro", "FC repouso: 60 bpm por noite.").motivos == (ff.CAMPO_NAO_SUSTENTADO,)


@pytest.mark.parametrize(
    "rotulo",
    ["FC de repouso", "FC repouso", "FC em repouso", "fc de repouso", "FC  repouso", "FC EM REPOUSO", "fc repouso"],
)
def test_fc_de_repouso_e_o_mesmo_rotulo_em_caixa_e_espacos(rotulo):
    leitura = ler("tp02_fc", f"{rotulo}: 60 bpm por noite (mediana de 7 noites), 8 bpm acima do normal de 52 bpm.")
    assert leitura.motivos == () and leitura.sobra == ()
    assert [c.medida for c in leitura.campos if c.tipo == "rotulo"] == ["fc_repouso"]
    assert leitura.aprova_sem_verbo


def test_fc_sem_qualificador_nao_e_rotulo():
    leitura = ler("f01_rec_r01", "FC 58 bpm.")
    assert not leitura.tem_rotulo and not leitura.aprova_sem_verbo and leitura.sobra == ("FC",)
    assert "rotulo" not in tipos(ler("f01_rec_r01", "FC 58 bpm."))


def test_sono_ruim_e_atalho_nao_e_a_medida():
    assert not ler("f03", "Você marcou esforço 6, sensação 4 (bem) e sono ruim.").campos[-1].tipo == "rotulo"
    assert [c.medida for c in ler("f03", "Você marcou esforço 6 e sono ruim.").campos if c.tipo == "rotulo"] == ["esforco"]


# --- a sobra -------------------------------------------------------------------------------------------------------------------------


def test_sobra_aponta_a_palavra_de_conteudo_e_reprova_linha_de_rotulo_sem_verbo():
    leitura = ler("f01", "Pace: 5:44/km, bem lento")
    assert leitura.sobra == ("bem", "lento")
    assert leitura.motivos == (ff.SOBRA_FORA_DOS_CAMPOS,) and not leitura.aprova_sem_verbo
    assert ler("f01", "Pace: 5:44/km.").sobra == () and ler("f01", "Pace: 5:44/km.").motivos == ()


def test_rotulo_desconhecido_nao_abre_linha_de_campos():
    leitura = ler("f01", "Resumo: pace 5:44/km.")
    assert "Resumo" in leitura.sobra and not leitura.aprova_sem_verbo
    assert not ler("f01", "Destaque: FC média 146 bpm.").aprova_sem_verbo


def test_linha_com_verbo_e_prosa_nao_reprova_por_sobra():
    # "Caminho de hoje fica": a prosa com verbo é das listas; o leitor só confere os campos dela
    leitura = ler("f01", "Seu pace médio foi 5:44/km e ficou tudo tranquilo.")
    assert leitura.sobra and leitura.tem_verbo and leitura.motivos == ()


def test_linha_sem_rotulo_nao_e_linha_de_campos():
    leitura = ler("tp02", "Foram 3 treinos de corrida na semana, com 155 min e 26,00 km.")
    assert not leitura.tem_rotulo and not leitura.linha_de_campos and not leitura.aprova_sem_verbo and leitura.motivos == ()


def test_dor_nao_e_campo():
    leitura = ler("tp02", "Dor: 2 treinos.")
    assert not leitura.tem_rotulo and not leitura.aprova_sem_verbo and "Dor" in leitura.sobra


# --- o corpus de forma (famílias 1 a 8), só a leitura -----------------------------------------------------------------------------------


def _linhas(caso):
    return [x for x in caso["texto"].split("\n") if x.strip()]


@pytest.mark.parametrize("id_", [i for i, c in CASOS.items() if c["esperado"] == "aprovado"])
def test_texto_aprovado_nenhuma_linha_e_reprovada_pelo_leitor(id_):
    caso = CASOS[id_]
    for leitura in ff.ler_texto(PACOTES[caso["pacote"]], caso["texto"]):
        assert leitura.motivos == ()


@pytest.mark.parametrize("id_", FALSOS_REPROVADOS)
def test_os_13_falsos_reprovados_a_linha_sem_verbo_e_aprovada_pelo_leitor(id_):
    caso = CASOS[id_]
    leituras = ff.ler_texto(PACOTES[caso["pacote"]], caso["texto"])
    assert all(x.motivos == () for x in leituras)
    sem_verbo = [x for x in _linhas(caso) if not fb._tem_verbo(x)]
    for linha in sem_verbo:  # a linha sem verbo (por hoje) é aprovada pela forma de campos
        assert ff.ler_linha(PACOTES[caso["pacote"]], linha).aprova_sem_verbo
    if not sem_verbo:  # F5-15 e F5-17: têm verbo; o que reprova hoje é o rótulo "FC repouso"/"FC em repouso" no treino, que o leitor lê
        assert any(m == "fc_repouso" for x in leituras for c in x.campos if c.tipo == "rotulo" for m in [c.medida])


@pytest.mark.parametrize("id_", FALSOS_APROVADOS_POR_CAMPO)
def test_os_4_falsos_aprovados_por_campo_o_leitor_aponta_o_campo(id_):
    caso = CASOS[id_]
    achados = [leitura for leitura in ff.ler_texto(PACOTES[caso["pacote"]], caso["texto"]) if leitura.motivos]
    assert [a.motivos for a in achados] == [(ff.CAMPO_NAO_SUSTENTADO,)]
    assert achados[0].nao_sustentados()


def test_campos_apontados_nos_4_falsos_aprovados():
    esperado = {"F7-01": ["28,0", "30,0"], "F7-02": ["2 treinos"], "F7-06": ["11"], "F7-07": ["fora do seu normal"]}
    for id_, textos in esperado.items():
        caso = CASOS[id_]
        achados = [c.texto for leitura in ff.ler_texto(PACOTES[caso["pacote"]], caso["texto"]) for c in leitura.nao_sustentados()]
        assert achados == textos, id_


@pytest.mark.parametrize("id_", [i for i, c in CASOS.items() if c["esperado"] != "aprovado"])
def test_nenhum_reprovado_escapa_do_leitor_somado_as_checagens_de_hoje(id_):
    """O leitor, isolado, não aprova nada que as checagens de hoje reprovam (a soma reprova), salvo os 7 de lista fechada, que ele não resolve."""
    caso = CASOS[id_]
    reprovado = bool(motivos_de_hoje(caso)) or any(m.motivos for m in ff.ler_texto(PACOTES[caso["pacote"]], caso["texto"]))
    assert reprovado == (id_ not in LISTA_FECHADA)


def test_os_7_de_lista_fechada_seguem_como_limitacao_conhecida():
    for id_ in LISTA_FECHADA:
        caso = CASOS[id_]
        assert caso["xfail"] and caso["esperado"] != "aprovado"
        assert not any(m.motivos for m in ff.ler_texto(PACOTES[caso["pacote"]], caso["texto"])), id_  # a leitura por campos não os resolve


def test_a_linha_sem_verbo_que_o_leitor_aprova_nunca_esta_num_texto_reprovado_por_forma():
    """Nenhum falso aprovado novo: nos textos reprovados, a linha sem verbo (por hoje) que o leitor aprova não carrega o defeito do caso."""
    escapes = []
    for id_, caso in CASOS.items():
        if caso["esperado"] == "aprovado":
            continue
        for linha in _linhas(caso):
            if not fb._tem_verbo(linha) and ff.ler_linha(PACOTES[caso["pacote"]], linha).aprova_sem_verbo:
                escapes.append(id_)
    # F2-09 repete a linha de sono (reprovada por repetição, regra de conteúdo que roda sobre a linha) e F2-08 não aparece: a linha é aprovada de forma
    assert sorted(set(escapes)) == ["F2-09"]
    assert "numero_repetido" in motivos_de_hoje(CASOS["F2-09"]) or "conclusao_repetida" in motivos_de_hoje(CASOS["F2-09"]) or motivos_de_hoje(CASOS["F2-09"])


def test_a_leitura_nao_imprime_nem_loga_nada(capsys, caplog):
    for caso in CASOS.values():
        ff.ler_texto(PACOTES[caso["pacote"]], caso["texto"])
    saida = capsys.readouterr()
    assert saida.out == "" and saida.err == "" and not caplog.records


# --- mutações da revisão da Duda (#945): os 3 furos que virariam falso aprovado novo na P6 ---------------------------------------------------


@pytest.mark.parametrize("pacote", ["f06", "tp03"])
def test_ausencia_de_carga_confere_a_unidade_escrita(pacote):
    # pontos nulos, 200 UA calculada: só a ausência em pontos é verdade
    assert ler(pacote, "Nenhuma carga em pontos neste treino.").motivos == ()
    for linha in ("Nenhuma carga em UA neste treino.", "Nenhuma carga pela PSE neste treino.", "Não há carga em UA neste treino.",
                  "Sem carga pela PSE neste treino.", "Nenhuma carga neste treino."):
        assert ler(pacote, linha).motivos == (ff.CAMPO_NAO_SUSTENTADO,), linha


def test_ausencia_de_carga_em_ua_passa_quando_o_pacote_nao_tem_ua():
    pacote = json.loads(json.dumps(PACOTES["f06"]))
    pacote["carga_pse"] = {"versao": "carga_pse@1", "estado": "sem_carga", "valor": None, "valor_texto": None}
    assert ff.ler_linha(pacote, "Nenhuma carga em UA neste treino.").motivos == ()
    assert ff.ler_linha(pacote, "Nenhuma carga neste treino.").motivos == ()  # as duas faltam


def test_n_noites_sozinho_exige_o_n_do_pacote_no_periodo():
    # tp02_vfc_fc: VFC com 5 de 7 noites; FC de repouso com 7 de 7
    assert ler("tp02_vfc_fc", "VFC: 43 ms por noite (mediana de 5 noites), 5 ms abaixo do normal de 48 ms.").motivos == ()
    assert ler("tp02_vfc_fc", "VFC: 43 ms por noite (mediana de 7 noites), 5 ms abaixo do normal de 48 ms.").motivos == (ff.CAMPO_NAO_SUSTENTADO,)  # T no lugar de n
    assert ler("tp02_vfc_fc", "VFC: 43 ms por noite (mediana de 6 noites), 5 ms abaixo do normal de 48 ms.").motivos == (ff.CAMPO_NAO_SUSTENTADO,)
    assert ler("tp02_sono_poucas", "Sono: 7 noites.").motivos == (ff.CAMPO_NAO_SUSTENTADO,)
    assert ler("tp02_sono_poucas", "Sono: 3 noites.").motivos == (ff.CAMPO_NAO_SUSTENTADO,)  # poucas noites: só "n de T"


def test_n_de_t_confere_a_unidade_depois_do_t():
    assert ler("tp02_sono_poucas", "Sono: 3 de 7 treinos com dado nesta semana.").motivos == (ff.CAMPO_NAO_SUSTENTADO,)
    assert ler("tp02_sono_poucas", "Sono: 3 de 7 semanas com dado nesta semana.").motivos == (ff.CAMPO_NAO_SUSTENTADO,)
    assert ler("tp02_sono_poucas", "Sono: 3 de 7 noites com dado nesta semana.").motivos == ()
    assert ler("tp02_sono_poucas", "Sono: 3 de 7 com dado nesta semana.").motivos == ()  # sem unidade: n e T seguem conferidos
    assert ler("f03", "Ainda aprendendo o seu normal em treino moderado: 3 de 8 treinos.").motivos == ()


@pytest.mark.parametrize(
    "linha",
    [
        "Há poucos dias de histórico para calcular a forma, bem lento.",
        "Há poucos dias de histórico para calcular a forma, por causa do relógio.",
        "Há poucos dias de histórico, ótimo.",
        "Resumo: há poucos dias de histórico para calcular a forma.",
        "Há poucos dias de histórico para a Maria.",
    ],
)
def test_ha_poucos_dias_de_historico_reprova_a_sobra(linha):
    leitura = ler("tp04", linha)
    assert leitura.sobra and ff.SOBRA_FORA_DOS_CAMPOS in leitura.motivos and not leitura.aprova_sem_verbo


def test_ha_poucos_dias_de_historico_fixo_segue_aprovado():
    for linha in ("Há poucos dias de histórico para calcular a forma.", "Há poucos dias de histórico."):
        leitura = ler("tp04", linha)
        assert leitura.motivos == () and leitura.aprova_sem_verbo


# --- pendências da revisão do #945 (Duda), fechadas antes de ligar o leitor (#933) ------------------------------------------------------------


def test_rotulo_de_semana_repetido_ou_trocado_reprova():
    ok = "A carga foi 210,0 pontos na semana 1 e 135,0 pontos na semana 2."
    assert ler("tp04", ok).motivos == ()
    for mutada in ("A carga foi 210,0 pontos na semana 2 e 135,0 pontos na semana 1.",  # semanas trocadas
                   "A carga foi 210,0 pontos na semana 2 e 135,0 pontos na semana 2.",  # semana repetida
                   "A carga foi 210,0 pontos na semana 1 e 135,0 pontos na semana 1.",
                   "A carga foi 135,0 pontos na semana 1 e 210,0 pontos na semana 2."):
        assert ler("tp04", mutada).motivos == (ff.CAMPO_NAO_SUSTENTADO,), mutada
    assert ler("tp07", "A carga pela PSE foi 460 UA na semana 1 e 150 UA na semana 2.").motivos == ()
    assert ler("tp07", "A carga pela PSE foi 460 UA na semana 2 e 150 UA na semana 2.").motivos == (ff.CAMPO_NAO_SUSTENTADO,)
    assert ler("tp07", "A carga pela PSE foi 150 UA na semana 1 e 460 UA na semana 2.").motivos == (ff.CAMPO_NAO_SUSTENTADO,)
    assert ler("tp07", "Na semana 1, a carga foi 75,5 pontos, com 1 treino sem carga.").motivos == ()
    assert ler("tp07", "Na semana 2, a carga foi 75,5 pontos.").motivos == (ff.CAMPO_NAO_SUSTENTADO,)  # o valor é o da semana 1


@pytest.mark.parametrize("complemento", [" de treino", " de corrida", " do atleta", " de sono"])
def test_qualificador_depois_de_noites_e_sobra(complemento):
    leitura = ler("tp02_sono_poucas", f"Sono: 3 de 7 noites{complemento} com dado nesta semana.")
    assert leitura.motivos and not leitura.aprova_sem_verbo  # sobra (treino, corrida...) ou o rótulo "sono" repetido na frase
