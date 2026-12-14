from datetime import UTC, datetime

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.db.models import Atividade, Atleta, Segmento


def _atividade(atleta: Atleta, fonte_id: str = "123") -> Atividade:
    return Atividade(
        atleta=atleta,
        fonte="garmin_export",
        fonte_id=fonte_id,
        modalidade="corrida",
        inicio=datetime(2026, 10, 1, 6, 0, tzinfo=UTC),
        duracao_s=3600,
        distancia_m=10000,
        fc_media=150,
        tipo_treino="intervalado",
    )


def test_atividade_com_segmentos(session):
    atleta = Atleta(nome="Atleta Teste")
    ativ = _atividade(atleta)
    ativ.segmentos = [
        Segmento(ordem=2, tipo="tiro", duracao_s=240, distancia_m=1000, pace_s_km=240, fc_media=170),
        Segmento(ordem=1, tipo="volta", duracao_s=600, distancia_m=2000, pace_s_km=300, fc_media=140),
    ]
    session.add(ativ)
    session.commit()

    lida = session.scalars(select(Atividade)).one()
    assert [s.ordem for s in lida.segmentos] == [1, 2]
    assert lida.tipo_confirmado is False
    assert lida.atleta.nome == "Atleta Teste"


def test_atividade_duplicada_da_mesma_fonte_e_rejeitada(session):
    atleta = Atleta(nome="A")
    session.add_all([_atividade(atleta, "1"), _atividade(atleta, "1")])
    with pytest.raises(IntegrityError):
        session.commit()


def test_modalidade_invalida_e_rejeitada(session):
    ativ = _atividade(Atleta(nome="A"))
    ativ.modalidade = "remo"
    session.add(ativ)
    with pytest.raises(IntegrityError):
        session.commit()


def test_tipo_de_segmento_invalido_e_rejeitado(session):
    ativ = _atividade(Atleta(nome="A"))
    ativ.segmentos = [Segmento(ordem=1, tipo="sprint", duracao_s=10)]
    session.add(ativ)
    with pytest.raises(IntegrityError):
        session.commit()


def test_segmento_intensidade_e_versao_opcionais(session):
    atleta = Atleta(nome="Atleta Teste")
    ativ = _atividade(atleta)
    ativ.segmentos = [
        Segmento(ordem=1, tipo="tiro", duracao_s=240, intensidade="active", versao_deteccao="tiros_1km@1"),
        Segmento(ordem=2, tipo="volta", duracao_s=600),
    ]
    session.add(ativ)
    session.commit()
    a, b = session.scalars(select(Segmento).order_by(Segmento.ordem)).all()
    assert (a.intensidade, a.versao_deteccao) == ("active", "tiros_1km@1")
    assert (b.intensidade, b.versao_deteccao) == (None, None)


def test_segmento_intensidade_invalida_e_rejeitada(session):
    ativ = _atividade(Atleta(nome="Atleta Teste"))
    ativ.segmentos = [Segmento(ordem=1, tipo="tiro", duracao_s=240, intensidade="Active")]
    session.add(ativ)
    with pytest.raises(IntegrityError):
        session.commit()


def test_sugestao_garmin_apagar_a_atividade_pelo_orm_nao_deixa_sobra_e_a_checks_valem(session):
    """`checkin_sugestao_garmin` (#791): valores inventados; os CHECKs e o UNIQUE tambem valem pelo modelo."""
    from datetime import datetime, timezone

    from app.db.models import CheckinSugestaoGarmin
    from sqlalchemy.exc import IntegrityError

    at = Atleta(nome="Ana Ficticia")
    session.add(at)
    session.flush()
    ativ = [Atividade(atleta_id=at.id, fonte="t", fonte_id=str(i), modalidade="corrida", inicio=datetime(2026, 12, 1, tzinfo=timezone.utc),
                      duracao_s=1800.0) for i in range(4)]
    session.add_all(ativ)
    session.flush()
    agora = datetime(2026, 12, 1, 12, tzinfo=timezone.utc)

    def nova(i, **kw):
        base = dict(atividade_id=ativ[i].id, pse=7, sensacao=4, origem="fit", versao="esforco_garmin@1", lida_em=agora)
        return CheckinSugestaoGarmin(**{**base, **kw})

    session.add(nova(0))
    session.flush()
    for ruim in ({"pse": 11}, {"sensacao": 0}, {"origem": "x"}, {"pse": None, "sensacao": None}, {"atividade_id": ativ[0].id}):
        with pytest.raises(IntegrityError):
            with session.begin_nested():
                session.add(nova(1, **ruim))
                session.flush()
    session.add(nova(2, pse=None))
    session.flush()
