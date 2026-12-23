"""Bloco `recuperacao` do `fatos_periodo@2` (issue #893; adendo 3 da ADR 0019, seções 1 e 7). Valores SINTÉTICOS, os mesmos do oráculo à mão da
`recuperacao_periodo@1` (docs/metricas/recuperacao-periodo.md). Nenhum dado real."""

import json
import re
from datetime import date, timedelta

import pytest
from app.explicacao import fatos_periodo as fp
from app.llm.limites_feedback import PACOTE_MAX_CARACTERES
from app.metricas.recuperacao import Noite
from app.metricas.recuperacao_periodo import recuperacao_periodo

SEG = date(2030, 3, 11)  # segunda sintética
SONO_MIN = [400, 410, 420, 420, 425, 430, 435, 435, 440, 440, 445, 450, 460, 470]  # normal: 7 h 15 min
VFC = [44, 45, 46, 46, 47, 47, 48, 48, 48, 49, 49, 50, 51, 52]  # normal: 48 ms
FC = [50, 50, 51, 51, 52, 52, 52, 52, 53, 53, 54, 54, 55, 56]  # normal: 52 bpm


def _noites(sono=(), vfc=(), fc=(), semanas=1):
    """O normal (14 noites antes) e as noites do período; a noite i do período tem o i-ésimo valor de cada medida."""
    normal = [Noite(SEG - timedelta(days=14 - i), sono_s=s * 60, vfc_ms=v, fc_repouso_bpm=f)
              for i, (s, v, f) in enumerate(zip(SONO_MIN, VFC, FC))]
    n = max(len(sono), len(vfc), len(fc))
    pega = lambda xs, i, k=1: xs[i] * k if i < len(xs) else None  # noqa: E731
    return normal + [Noite(SEG + timedelta(days=i), sono_s=pega(sono, i, 60), vfc_ms=pega(vfc, i), fc_repouso_bpm=pega(fc, i)) for i in range(n)]


def _treinos():
    return [fp.TreinoDoPeriodo(semana=1, modalidade="corrida", duracao_s=3000, distancia_m=8000, tipo="leve", carga=60.0,
                               carga_pse=200.0, atalhos=["calor"]),
            fp.TreinoDoPeriodo(semana=1, modalidade="corrida", duracao_s=2400, distancia_m=6000, tipo="longo", carga=50.0)]


def _pacote(recuperacao, escopo="semana"):
    return fp.fatos_periodo(fp.EntradaDoPeriodo(escopo, _treinos(), [["leve"]] * (2 if escopo == "quinzena" else 1), None, recuperacao))


def _bloco(**noites):
    return _pacote(recuperacao_periodo(SEG, 1, _noites(**noites)))["recuperacao"]


def test_versao_e_ordem_das_chaves_com_a_recuperacao_depois_de_checkins():
    p = _pacote(recuperacao_periodo(SEG, 1, _noites(sono=[420] * 5)))
    assert p["versao"] == "fatos_periodo@2" == fp.VERSAO
    assert list(p) == ["versao", "periodo", "semana_padrao", "normal", "carga", "forma", "checkins", "recuperacao"]
    assert fp.ORDEM_DAS_CHAVES[-3:] == ("checkins", "recuperacao", "tipos_omitidos")


def test_sem_a_entrada_o_bloco_nem_a_chave_existem():
    p = _pacote(None)
    assert "recuperacao" not in p and "recuperacao" not in fp.compacto(p)


def test_formato_com_os_exemplos_1_3_e_4_do_adendo():
    # exemplos 1 (sono dentro), 3 (VFC abaixo) e 4 (FC de repouso acima) juntos, na mesma semana
    b = _bloco(sono=[400, 415, 420, 425, 430, 445], vfc=[41, 43, 43, 44, 45], fc=[58, 58, 59, 60, 60, 61])
    assert b == {"estado": "ok", "medidas": [
        {"medida": "sono", "estado": "dentro", "n": 6, "total": 7, "valor_texto": "7 h 3 min", "normal_texto": "7 h 15 min"},
        {"medida": "vfc", "estado": "abaixo", "n": 5, "total": 7, "valor_texto": "43 ms", "normal_texto": "48 ms", "diferenca_texto": "5 ms abaixo"},
        {"medida": "fc_repouso", "estado": "acima", "n": 6, "total": 7, "valor_texto": "60 bpm", "normal_texto": "52 bpm",
         "diferenca_texto": "8 bpm acima"}]}


def test_poucas_noites_traz_so_n_e_total_e_sem_dado_nao_aparece():
    b = _bloco(sono=[400, 415, 420])  # exemplo 5: 3 de 7
    assert b == {"estado": "poucas_noites", "medidas": [{"medida": "sono", "estado": "poucas_noites", "n": 3, "total": 7}]}


def test_aprendendo_traz_o_valor_sem_normal():
    normal_curto = [n for n in _noites(sono=[420] * 5) if n.noite >= SEG - timedelta(days=13) or n.noite >= SEG]  # 13 noites no normal
    b = _pacote(recuperacao_periodo(SEG, 1, normal_curto))["recuperacao"]
    sono = next(m for m in b["medidas"] if m["medida"] == "sono")
    assert sono == {"medida": "sono", "estado": "aprendendo", "n": 5, "total": 7, "valor_texto": "7 h"}


def test_bloco_sem_dado_e_so_o_estado():
    assert _pacote(recuperacao_periodo(SEG, 1, []))["recuperacao"] == {"estado": "sem_dado", "medidas": []}


def test_quinzena_traz_total_14():
    b = _pacote(recuperacao_periodo(SEG, 2, _noites(sono=[435] * 9, semanas=2)), "quinzena")["recuperacao"]
    assert b["medidas"] == [{"medida": "sono", "estado": "dentro", "n": 9, "total": 14, "valor_texto": "7 h 15 min", "normal_texto": "7 h 15 min"}]


def test_escopo_da_recuperacao_tem_de_ser_o_do_periodo():
    with pytest.raises(ValueError):
        _pacote(recuperacao_periodo(SEG, 2, _noites(sono=[435] * 9)), "semana")


def test_lista_fechada_nunca_valor_mediana_desvio_z_nem_data():
    r = recuperacao_periodo(SEG, 1, _noites(sono=[360, 370, 375, 380, 390], vfc=[41, 43, 43, 44, 45], fc=[58, 58, 59, 60, 60, 61]))
    assert r.medidas[0].valor == 22500 and r.medidas[0].mediana == 26100  # o cálculo tem os números; o pacote não os leva
    p = _pacote(r)
    for m in p["recuperacao"]["medidas"]:
        assert set(m) <= set(fp.CAMPOS_DA_MEDIDA)
        assert not set(m) & {"valor", "mediana", "desvio", "z", "noite", "data", "dia", "minimo", "n_normal", "sono_s", "vfc_ms"}
    texto = fp.compacto(p["recuperacao"])
    for numero in ("22500", "26100", "1305", "2.7586", "2,7586", "-2.7", "375"):  # mediana, desvio, z em qualquer forma
        assert numero not in texto
    assert not re.search(r"\d{4}-\d{2}-\d{2}|(?<![\d,.])\d{1,2}/\d{1,2}(?!\d)", fp.compacto(p))
    for dia in ("segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo", "noite"):
        assert dia not in texto.casefold()


def test_tamanho_do_bloco_e_do_pacote_no_pior_caso_cabe_em_3500():
    """Três medidas, todas com normal e diferença (o bloco mais longo), numa quinzena com 3 tipos e carga nas duas semanas."""
    r = recuperacao_periodo(SEG, 2, _noites(sono=[300] * 14, vfc=[20] * 14, fc=[90] * 14))
    bloco = _pacote(r, "quinzena")["recuperacao"]
    assert [m["estado"] for m in bloco["medidas"]] == ["abaixo", "abaixo", "acima"]
    tam_bloco = len(fp.compacto(bloco))
    treinos = [fp.TreinoDoPeriodo(semana=1 + i % 2, modalidade=("corrida", "ciclismo", "natacao")[i % 3], duracao_s=3000 + 60 * i,
                                  distancia_m=8000 + 100 * i, tipo=("leve", "longo", "intervalado")[i % 3], carga=60.5 + i,
                                  carga_pse=200.0 + i, atalhos=["dor", "cansaco", "sono_ruim", "calor", "trabalho_estresse"][: 1 + i % 5],
                                  medidas=[fp.MedidaNormal("fora", "20 s/km mais lento")] * 3) for i in range(12)]
    forma = fp.FormaDoPeriodo("ok", fp.DiaDaForma(30.0, 28.0, 2.0), fp.DiaDaForma(31.0, 27.0, 4.0))
    p = fp.fatos_periodo(fp.EntradaDoPeriodo("quinzena", treinos, [["leve", "longo", "intervalado", "leve"]] * 2, forma, r))
    assert tam_bloco <= 600 and fp.tamanho(p) <= PACOTE_MAX_CARACTERES and fp.cabe(p)
    print("tamanho do bloco:", tam_bloco, "pacote:", fp.tamanho(p))  # registrado em docs/metricas/fatos-periodo.md


def test_pedido_com_provedor_falso_so_leva_o_bloco_fechado():
    """O pedido é o JSON do pacote (`montar_pedido`); o provedor falso o grava. Nada além da lista fechada, e nenhuma observação."""
    from app.servicos import feedback_ia_periodo as fip

    r = recuperacao_periodo(SEG, 1, _noites(sono=[360, 370, 375, 380, 390]))
    pedido = fip.montar_pedido(_pacote(r))
    usuario = json.loads(json.dumps(pedido.usuario, ensure_ascii=False))  # o que o redator serializa
    tudo = json.dumps(usuario, ensure_ascii=False)
    assert usuario["fatos"]["recuperacao"]["medidas"][0]["diferenca_texto"] == "1 h abaixo"
    for proibido in ("22500", "26100", "estagio", "observacao", "mediana", "desvio", "sono_s"):
        assert proibido not in tudo.casefold()
