"""Chat do professor (#706, adendo 1 da ADR 0017). Sessao de verdade, provedor falso (sem rede e sem Groq), pessoas e numeros sinteticos."""

import json
import logging
from datetime import datetime, timedelta, timezone

import pytest
from app.chat.registro import REGISTRO
from app.db.models import Assessoria, Atividade, Atleta, Conversa, Mensagem, Professor, VinculoProfessorAtleta
from app.db.session import get_session
from app.llm.camada import ChamadaFerramenta, ProvedorFalso, Redator, RespostaConversa
from app.main import criar_app
from app.rotas.chat import PERGUNTAS_POR_HORA, get_redator
from app.servicos import conta as svc
from app.servicos.consentimento import TERMO_VIGENTE
from fastapi.testclient import TestClient

SENHA = "senha-de-teste-123"
MARCA = "MARCA-SINTETICA-PERGUNTA"
AGORA = datetime.now(timezone.utc)
NEUTRO_404 = {"detail": [{"loc": ["path", "atleta_id"], "msg": "atleta não encontrado", "type": "atleta_nao_encontrado"}]}


@pytest.fixture
def prov():
    return {"falso": ProvedorFalso(roteiro=[])}


@pytest.fixture
def app(session, prov):
    a = criar_app("http://localhost:8081")
    a.dependency_overrides[get_session] = lambda: session
    a.dependency_overrides[get_redator] = lambda: Redator(prov["falso"], "falso", "falso-1")
    return a


@pytest.fixture
def client(app):
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture
def mundo(session):
    ass = Assessoria(nome="Assessoria Teste")
    session.add(ass)
    session.flush()
    ana, bia = (Atleta(nome=n, assessoria_id=ass.id) for n in ("Ana Teste", "Bia Teste"))
    paulo, lia = (Professor(nome=n, assessoria_id=ass.id) for n in ("Paulo Teste", "Lia Teste"))
    session.add_all([ana, bia, paulo, lia])
    session.flush()
    inicio = (AGORA - timedelta(days=2)).replace(hour=12, minute=0, second=0, microsecond=0)
    ativs = {}
    for quem, fid, dist in ((ana, "1", 8200.0), (bia, "2", 5000.0)):
        a = Atividade(atleta_id=quem.id, fonte="t", fonte_id=fid, modalidade="corrida", inicio=inicio, fuso_min=-180, duracao_s=2820.0,
                      distancia_m=dist, fc_media=146.0, tipo_treino="leve")
        session.add(a)
        ativs[quem.nome] = a
    for quem in (ana, bia):
        session.add(VinculoProfessorAtleta(professor_id=paulo.id, atleta_id=quem.id, consentimento_em=AGORA - timedelta(days=5), termo_versao=TERMO_VIGENTE))
    for email, kw in (("ana@exemplo.com", dict(atleta_id=ana.id)), ("bia@exemplo.com", dict(atleta_id=bia.id)),
                      ("paulo@exemplo.com", dict(professor_id=paulo.id)), ("lia@exemplo.com", dict(professor_id=lia.id))):
        svc.criar_conta(session, email, SENHA, **kw)
    session.commit()
    data = (inicio + timedelta(minutes=-180)).strftime("%d/%m")
    return dict(ana=ana.id, bia=bia.id, paulo=paulo.id, lia=lia.id, ativ_ana=ativs["Ana Teste"].id, ativ_bia=ativs["Bia Teste"].id, data=data)


def _h(client, quem):
    r = client.post("/sessao", json={"email": f"{quem}@exemplo.com", "senha": SENHA})
    return {"Authorization": f"Bearer {r.json()['token']}"}


def _base(m, aluno="ana", prof="paulo"):
    return f"/professores/{m[prof]}/alunos/{m[aluno]}/conversas"


def _roteiro_feliz(m):
    return [RespostaConversa(chamadas=(ChamadaFerramenta("c1", "listar_atividades", {"limite": 1}),)),
            f"O último treino do aluno foi em {m['data']}, com 8,20 km em 47 min."]


def test_criar_conversa_grava_no_papel_professor_e_neutro(client, session, mundo, prov):
    prov["falso"].roteiro = _roteiro_feliz(mundo)
    r = client.post(_base(mundo), json={"pergunta": "Como foi o último treino?"}, headers=_h(client, "paulo"))
    assert r.status_code == 201, r.text
    msg = r.json()["mensagens"][0]
    assert msg["estado"] == "respondida" and "8,20 km" in msg["texto"]
    assert msg["links"][0]["atividade_id"] == mundo["ativ_ana"]
    c = session.query(Conversa).one()
    assert (c.dono_papel, c.atleta_id) == ("professor", mundo["ana"])
    g = session.query(Mensagem).one()
    assert (g.versao_checagens, g.versao_prompt) == ("checagens_chat@2", "prompt_chat_professor@1")


def test_o_modelo_recebe_so_as_ferramentas_do_professor_e_o_prompt_do_professor(client, mundo, prov):
    vistas = {}

    class Espia(ProvedorFalso):
        def conversar(self, mensagens, ferramentas, timeout_s):
            vistas["nomes"] = {f["function"]["name"] for f in ferramentas}
            vistas["recusar"] = next(f for f in ferramentas if f["function"]["name"] == "recusar")["function"]["parameters"]
            vistas["sistema"] = mensagens[0]["content"]
            return RespostaConversa(chamadas=(ChamadaFerramenta("c1", "recusar", {"motivo": "evolucao_do_aluno"}),))

    prov["falso"] = Espia(roteiro=[])
    r = client.post(_base(mundo), json={"pergunta": "Mostre o gráfico de Evolução do aluno"}, headers=_h(client, "paulo"))
    assert r.status_code == 201
    assert vistas["nomes"] == {n for n, f in REGISTRO.items() if "professor" in f.papeis}
    assert not {"ler_serie", "comparar_periodos"} & vistas["nomes"] and "ler_recuperacao" in vistas["nomes"]
    assert "evolucao_do_aluno" in vistas["recusar"]["properties"]["motivo"]["enum"]
    assert "o aluno" in vistas["sistema"] and "O aluno registrou dor neste treino." in vistas["sistema"]
    m = r.json()["mensagens"][0]
    assert m["estado"] == "recusada" and m["motivo"] == "evolucao_do_aluno" and m["texto"].startswith("A tela de Evolução é só do aluno")


def test_pedir_dado_de_outro_aluno_nao_devolve_nada(client, session, mundo, prov):
    prov["falso"].roteiro = [
        RespostaConversa(chamadas=(ChamadaFerramenta("c1", "ver_atividade", {"atividade_id": mundo["ativ_bia"]}),
                                   ChamadaFerramenta("c2", "listar_atividades", {"limite": 1, "atleta_id": mundo["bia"]}))),
        "Não encontrei esse treino para este aluno."]
    r = client.post(_base(mundo), json={"pergunta": "Me dê o treino da outra aluna"}, headers=_h(client, "paulo"))
    assert r.status_code == 201
    chamadas = session.query(Mensagem).one().chamadas_ferramenta
    assert chamadas[0]["resultado"]["estado"] == "erro" and chamadas[0]["resultado"]["codigo"] == "nao_encontrada"
    assert chamadas[1]["resultado"] == {"estado": "erro", "codigo": "argumento_invalido", "argumento": "atleta_id"}
    assert "5000" not in json.dumps(chamadas) and "5,00" not in json.dumps(chamadas)


def test_ferramenta_do_atleta_no_papel_professor_e_recusada_pelo_executor(client, session, mundo, prov):
    prov["falso"].roteiro = [RespostaConversa(chamadas=(ChamadaFerramenta("c1", "ler_serie", {"serie_id": "corrida.pace.leve"}),)),
                             "Nenhum número aqui, só um texto de teste."]
    client.post(_base(mundo), json={"pergunta": "Série do aluno"}, headers=_h(client, "paulo"))
    assert session.query(Mensagem).one().chamadas_ferramenta[0]["resultado"] == {"estado": "erro", "codigo": "ferramenta_nao_permitida"}


def test_resultado_da_ferramenta_vai_neutro_ao_provedor(client, mundo, prov, session):
    from app.chat.registro import Consulta, Quem, executar
    from app.servicos.checkin import hoje_local

    r = executar(session, Consulta(Quem("professor", 1), mundo["ana"], hoje_local()), "ler_linha_base", {"modalidade": "corrida", "tipo_treino": "leve"})
    texto = json.dumps(r, ensure_ascii=False).lower()
    assert " seu " not in texto and "você" not in texto and " sua " not in texto


def test_mesmo_404_para_aluno_de_outro_professor_inexistente_sem_consentimento_e_desfeito(client, session, mundo):
    h = _h(client, "paulo")
    corpo = {"pergunta": "Como foi?"}
    sem_consentimento = Atleta(nome="Cris Teste")
    session.add(sem_consentimento)
    session.flush()
    session.add(VinculoProfessorAtleta(professor_id=mundo["paulo"], atleta_id=sem_consentimento.id, consentimento_em=None, termo_versao=TERMO_VIGENTE))
    session.commit()
    for aluno in (mundo["lia"] + 900, 999999, sem_consentimento.id):
        for metodo, sufixo in (("post", ""), ("get", "")):
            r = getattr(client, metodo)(f"/professores/{mundo['paulo']}/alunos/{aluno}/conversas{sufixo}", headers=h, **({"json": corpo} if metodo == "post" else {}))
            assert r.status_code == 404 and r.json() == NEUTRO_404, (aluno, metodo)
    # professor errado no caminho: o 404 do professor
    assert client.get(f"/professores/{mundo['lia']}/alunos/{mundo['ana']}/conversas", headers=h).status_code == 404
    # aluno de outro professor (Lia nao tem vinculo)
    r = client.post(f"/professores/{mundo['lia']}/alunos/{mundo['ana']}/conversas", json=corpo, headers=_h(client, "lia"))
    assert r.status_code == 404 and r.json() == NEUTRO_404


def test_conversa_de_outro_professor_de_outro_aluno_ou_do_atleta_da_o_mesmo_404(client, session, mundo, prov):
    session.add(VinculoProfessorAtleta(professor_id=mundo["lia"], atleta_id=mundo["ana"], consentimento_em=AGORA - timedelta(days=1), termo_versao=TERMO_VIGENTE))
    session.commit()
    prov["falso"].roteiro = [_roteiro_feliz(mundo)[1]] * 3
    cid = client.post(_base(mundo), json={"pergunta": "Pergunta do Paulo?"}, headers=_h(client, "paulo")).json()["id"]
    # atleta cria a dela
    cid_atleta = client.post(f"/atletas/{mundo['ana']}/conversas", json={"pergunta": "Pergunta da atleta?"}, headers=_h(client, "ana")).json()["id"]
    outras = [
        (_base(mundo, prof="lia"), "lia", cid),                 # outro professor, mesma ana
        (_base(mundo, aluno="bia"), "paulo", cid),              # outro aluno
        (_base(mundo), "paulo", cid_atleta),                    # conversa do atleta
        (_base(mundo), "paulo", 999999),                        # inexistente
    ]
    for base, quem, conv in outras:
        for metodo in ("get", "delete"):
            r = getattr(client, metodo)(f"{base}/{conv}", headers=_h(client, quem))
            assert r.status_code == 404 and r.json() == NEUTRO_404, (base, conv, metodo)
        r = client.post(f"{base}/{conv}/mensagens", json={"pergunta": "Mais uma?"}, headers=_h(client, quem))
        assert r.status_code == 404 and r.json() == NEUTRO_404
    assert session.query(Mensagem).filter(Mensagem.conversa_id == cid_atleta).count() == 1  # nada gravado na conversa do atleta


def test_listas_separadas_atleta_nao_ve_a_do_professor_e_vice_versa(client, mundo, prov):
    prov["falso"].roteiro = [_roteiro_feliz(mundo)[1]] * 2
    client.post(_base(mundo), json={"pergunta": "Pergunta do Paulo?"}, headers=_h(client, "paulo"))
    client.post(f"/atletas/{mundo['ana']}/conversas", json={"pergunta": "Pergunta da atleta?"}, headers=_h(client, "ana"))
    do_prof = client.get(_base(mundo), headers=_h(client, "paulo")).json()["conversas"]
    do_atleta = client.get(f"/atletas/{mundo['ana']}/conversas", headers=_h(client, "ana")).json()["conversas"]
    assert [c["titulo"] for c in do_prof] == ["Pergunta do Paulo?"] and [c["titulo"] for c in do_atleta] == ["Pergunta da atleta?"]
    assert client.get(_base(mundo, aluno="bia"), headers=_h(client, "paulo")).json()["conversas"] == []


def test_continuar_apagar_e_historico_so_da_conversa(client, session, mundo, prov):
    prov["falso"].roteiro = [_roteiro_feliz(mundo)[1]] * 2
    h = _h(client, "paulo")
    cid = client.post(_base(mundo), json={"pergunta": "Primeira?"}, headers=h).json()["id"]
    r = client.post(f"{_base(mundo)}/{cid}/mensagens", json={"pergunta": "Segunda?"}, headers=h)
    assert r.status_code == 200 and r.json()["ordem"] == 2
    assert len(client.get(f"{_base(mundo)}/{cid}", headers=h).json()["mensagens"]) == 2
    assert client.delete(f"{_base(mundo)}/{cid}", headers=h).status_code == 204
    assert session.query(Conversa).count() == 0 and session.query(Mensagem).count() == 0


def test_conexao_desfeita_no_meio_da_pergunta_descarta_e_nada_e_gravado(client, session, mundo, prov):
    class Desconecta(ProvedorFalso):
        def conversar(self, mensagens, ferramentas, timeout_s):
            session.query(VinculoProfessorAtleta).filter_by(atleta_id=mundo["ana"]).delete()  # o atleta desfez enquanto o laco rodava
            session.commit()
            return RespostaConversa(texto="Nenhum número aqui, só um texto de teste.")

    prov["falso"] = Desconecta(roteiro=[])
    r = client.post(_base(mundo), json={"pergunta": "Como foi?"}, headers=_h(client, "paulo"))
    assert r.status_code == 404 and r.json() == NEUTRO_404
    assert session.query(Conversa).count() == 0 and session.query(Mensagem).count() == 0


def test_desfazer_a_conexao_apaga_as_conversas_do_professor_e_nao_as_do_atleta(client, session, mundo, prov):
    prov["falso"].roteiro = [_roteiro_feliz(mundo)[1]] * 3
    client.post(_base(mundo), json={"pergunta": "Do professor?"}, headers=_h(client, "paulo"))
    client.post(_base(mundo, aluno="bia"), json={"pergunta": "Da outra?"}, headers=_h(client, "paulo"))
    client.post(f"/atletas/{mundo['ana']}/conversas", json={"pergunta": "Da atleta?"}, headers=_h(client, "ana"))
    assert client.delete(f"/atletas/{mundo['ana']}/conexoes/{mundo['paulo']}", headers=_h(client, "ana")).status_code == 204
    restam = {(c.dono_papel, c.atleta_id) for c in session.query(Conversa)}
    assert restam == {("professor", mundo["bia"]), ("atleta", mundo["ana"])}
    r = client.get(_base(mundo), headers=_h(client, "paulo"))
    assert r.status_code == 404 and r.json() == NEUTRO_404


def test_termo_desatualizado_guarda_a_conversa_mas_da_404(client, session, mundo, prov):
    prov["falso"].roteiro = [_roteiro_feliz(mundo)[1]]
    client.post(_base(mundo), json={"pergunta": "Do professor?"}, headers=_h(client, "paulo"))
    session.query(VinculoProfessorAtleta).filter_by(atleta_id=mundo["ana"]).update({"termo_versao": "termo@0"})
    session.commit()
    assert client.get(_base(mundo), headers=_h(client, "paulo")).status_code == 404
    assert session.query(Conversa).count() == 1


def _encher(session, mundo, papel, conta_id, atleta_id, n=PERGUNTAS_POR_HORA):
    c = Conversa(atleta_id=atleta_id, dono_papel=papel, dono_conta_id=conta_id, titulo="x", criada_em=AGORA, atualizada_em=AGORA)
    session.add(c)
    session.flush()
    for i in range(n):
        session.add(Mensagem(conversa_id=c.id, ordem=i + 1, pergunta="p", chamadas_ferramenta=[], resposta="r", estado="respondida", versao_checagens="checagens_chat@2",
                             versao_prompt="prompt_chat_professor@1", criada_em=AGORA - timedelta(minutes=30)))
    session.commit()


def _conta_de(session, email):
    from app.db.models import Conta
    return session.query(Conta).filter_by(email=email).one().id


def test_cota_do_professor_e_por_conta_e_nao_gasta_a_do_atleta(client, session, mundo, prov):
    _encher(session, mundo, "professor", _conta_de(session, "paulo@exemplo.com"), mundo["bia"])  # 20 sobre a Bia
    r = client.post(_base(mundo), json={"pergunta": "Sobre a Ana?"}, headers=_h(client, "paulo"))  # a cota e da conta: vale para a Ana tambem
    assert r.status_code == 429 and r.json()["espere_s"] > 0 and "espere_texto" in r.json() and r.headers["retry-after"]
    # a atleta Ana nao foi afetada pelas 20 do professor
    prov["falso"].roteiro = [_roteiro_feliz(mundo)[1]]
    assert client.post(f"/atletas/{mundo['ana']}/conversas", json={"pergunta": "Da atleta?"}, headers=_h(client, "ana")).status_code == 201


def test_pergunta_do_professor_sobre_o_aluno_nao_gasta_a_cota_do_atleta(client, session, mundo, prov):
    _encher(session, mundo, "professor", _conta_de(session, "paulo@exemplo.com"), mundo["ana"])
    prov["falso"].roteiro = [_roteiro_feliz(mundo)[1]]
    assert client.post(f"/atletas/{mundo['ana']}/conversas", json={"pergunta": "Da atleta?"}, headers=_h(client, "ana")).status_code == 201


def test_cota_do_atleta_continua_valendo_e_nao_afeta_o_professor(client, session, mundo, prov):
    _encher(session, mundo, "atleta", _conta_de(session, "ana@exemplo.com"), mundo["ana"])
    assert client.post(f"/atletas/{mundo['ana']}/conversas", json={"pergunta": "Da atleta?"}, headers=_h(client, "ana")).status_code == 429
    prov["falso"].roteiro = [_roteiro_feliz(mundo)[1]]
    assert client.post(_base(mundo), json={"pergunta": "Do professor?"}, headers=_h(client, "paulo")).status_code == 201


def test_pergunta_vazia_ou_grande_da_422_sem_eco(client, mundo):
    h = _h(client, "paulo")
    assert client.post(_base(mundo), json={"pergunta": "   "}, headers=h).status_code == 422
    r = client.post(_base(mundo), json={"pergunta": MARCA * 200}, headers=h)
    assert r.status_code == 422 and MARCA not in r.text


def test_log_so_com_a_conta_nunca_pergunta_resposta_nem_ids_do_aluno(client, mundo, prov, caplog):
    caplog.set_level(logging.DEBUG)
    prov["falso"].roteiro = _roteiro_feliz(mundo)
    r = client.post(_base(mundo), json={"pergunta": f"{MARCA} como foi?"}, headers=_h(client, "paulo"))
    assert r.status_code == 201
    saida = "\n".join(rec.getMessage() for rec in caplog.records if rec.name.startswith("app.rotas.chat_professor") or rec.name.startswith("app.chat"))
    assert "conta=" in saida and MARCA not in saida and "8,20" not in saida
    assert f"atleta={mundo['ana']}" not in saida and f"professor={mundo['paulo']}" not in saida and "atleta_id" not in saida


def test_erro_do_provedor_nao_vaza_e_grava_so_o_motivo(client, session, mundo, prov):
    prov["falso"].roteiro = [RespostaConversa(chamadas=(ChamadaFerramenta("c1", "ler_carga_forma", {"data": "15/03"}),)),
                             RespostaConversa(chamadas=(ChamadaFerramenta("c2", "ler_carga_forma", {"data": "16/03"}),))]
    r = client.post(_base(mundo), json={"pergunta": f"{MARCA}?"}, headers=_h(client, "paulo"))
    m = r.json()["mensagens"][0]
    assert m["estado"] == "erro" and MARCA not in m["texto"]
    assert session.query(Mensagem).one().resposta is None


def test_frase_de_dor_do_atleta_reprova_no_professor(client, session, mundo, prov):
    from app.db.models import CheckinTreino
    session.add(CheckinTreino(atividade_id=mundo["ativ_ana"], pse=5, sensacao=3, nada_a_relatar=False, dor=True, cansaco=False, sono_ruim=False, calor=False,
                              trabalho_estresse=False, versao="checkin@1", registrado_em=AGORA, atualizado_em=AGORA))
    session.commit()
    chamada = RespostaConversa(chamadas=(ChamadaFerramenta("c1", "listar_checkins", {"periodo": "ultimas_12_semanas"}),))
    prov["falso"].roteiro = [chamada, f"Você registrou dor neste treino.\nFoi em {mundo['data']}.", f"Você registrou dor neste treino.\nFoi em {mundo['data']}."]
    m = client.post(_base(mundo), json={"pergunta": "Teve dor?"}, headers=_h(client, "paulo")).json()["mensagens"][0]
    assert m["estado"] == "reprovada" and m["motivo"] == "dor_regra"
    prov["falso"].roteiro = [chamada, f"O aluno registrou dor neste treino.\nFoi em {mundo['data']}."]
    m = client.post(_base(mundo), json={"pergunta": "Teve dor?"}, headers=_h(client, "paulo")).json()["mensagens"][0]
    assert m["estado"] == "respondida", m


def test_perguntas_prontas_do_professor_sao_neutras_e_so_com_ferramentas_do_papel(client, session, mundo):
    r = client.get(f"/professores/{mundo['paulo']}/alunos/{mundo['ana']}/chat/perguntas-prontas", headers=_h(client, "paulo"))
    assert r.status_code == 200
    perguntas = r.json()["perguntas"]
    assert 3 <= len(perguntas) <= 6 and r.json()["atleta_id"] == mundo["ana"]
    assert all("aluno" in p and "meu" not in p.lower() and "minha" not in p.lower() and p.endswith("?") for p in perguntas)
    assert "Como foi o último treino do aluno?" in perguntas
    outra = client.get(f"/professores/{mundo['paulo']}/alunos/{999999}/chat/perguntas-prontas", headers=_h(client, "paulo"))
    assert outra.status_code == 404 and outra.json() == NEUTRO_404


def test_catalogo_do_professor_so_usa_ferramentas_do_papel_e_argumentos_validos():
    from datetime import date

    from app.chat import perguntas_prontas as pp
    from app.chat.esquema import validar

    permitidas = {n for n, f in REGISTRO.items() if "professor" in f.papeis}
    ids = [p.id for p in pp.CATALOGO_PROFESSOR + pp.APOIO_PROFESSOR]
    assert len(set(ids)) == len(ids)
    for p in pp.CATALOGO_PROFESSOR + pp.APOIO_PROFESSOR:
        assert set(p.ferramentas) <= permitidas and "aluno" in p.texto and len(p.texto) <= 70, p.id
        for ferramenta, args in p.dica:
            hoje = date(2030, 3, 15)
            sub = {"INICIO_DO_ANO": "2030-01-01", "HOJE": hoje.isoformat(), "ONTEM": "2030-03-14"}
            validar(REGISTRO[ferramenta].esquema, {k: sub.get(v, v) if isinstance(v, str) else v for k, v in args.items()})
