"""Carrega os atletas e os treinos SINTETICOS das fixtures do chat no banco local (issue #648, ADR 0017, item 9).

    cd services/api && uv run python -m worker.carregar_chat [--fixtures tests/fixtures/chat]

Le `<pasta>/atletas.json` (`assessoria` e, para cada atleta, `nome` e `treinos`; cada treino tem `fonte_id`, `dias_atras`, `modalidade`,
`minutos`, `distancia_m`, `tipo_treino`, `fc_media` e `checkin`). Os treinos sao **relativos a hoje** (o chat fala em "ultimos 28 dias"),
entao rodar de novo desloca as datas para a data de hoje, sem duplicar. Idempotente: acha assessoria e atleta pelo nome e a atividade
por `(atleta, fonte, fonte_id)`; o check-in e regravado. Depois calcula a carga de cada atleta (como o `importar_garmin`).
Recusa (codigo 1) um atleta com o mesmo nome que nao veio desta carga, para nunca misturar dado sintetico com dado real.

Nao cria contas nem vinculos (use `worker.conta`). A saida tem so contagens e os ids. Nada de dado de atleta vai a log.
Os numeros dos treinos NAO reproduzem os 33 casos de `perguntas.json` (aquele arquivo guarda resultados de ferramentas prontos para os
testes); aqui o banco tem treinos plausiveis para o atleta A (corredora, 11 treinos) e o B (natacao e ciclismo, 5 treinos).

Codigos de saida: 0 ok; 1 pasta ou fixture invalida, ou atleta que nao e da fixture.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.db.models import CHECKIN_ATALHOS, MODALIDADES, TIPOS_TREINO, Assessoria, Atividade, Atleta, CheckinTreino
from app.servicos.fuso import FUSO_PADRAO
from sqlalchemy import select
from sqlalchemy.orm import Session

FONTE = "fixture_chat"
VERSAO_CHECKIN = "checkin@1"


class FixtureInvalida(Exception):
    """Mensagem fixa, sem trecho do arquivo."""


def _pasta_padrao() -> Path:
    import app

    return Path(app.__file__).resolve().parents[1] / "tests" / "fixtures" / "chat"


def _ler(pasta: Path) -> dict:
    arq = pasta / "atletas.json"
    if not arq.is_file():
        raise FixtureInvalida("atletas.json nao encontrado na pasta")
    try:
        dados = json.loads(arq.read_text(encoding="utf-8"))
        assert isinstance(dados["assessoria"], str) and dados["atletas"]
        nomes, ids = [], []
        for a in dados["atletas"].values():
            nomes.append(a["nome"])
            for t in a["treinos"]:
                ids.append(t["fonte_id"])
                assert t["modalidade"] in MODALIDADES and (t["tipo_treino"] is None or t["tipo_treino"] in TIPOS_TREINO)
                assert t["dias_atras"] >= 0 and t["minutos"] > 0 and t["distancia_m"] > 0
                c = t.get("checkin")
                if c is not None:
                    assert 0 <= c["pse"] <= 10 and 1 <= c["sensacao"] <= 5 and set(c["atalhos"]) <= set(CHECKIN_ATALHOS)
        assert len(set(nomes)) == len(nomes) and len(set(ids)) == len(ids)
    except (KeyError, TypeError, ValueError, AssertionError, AttributeError, json.JSONDecodeError):
        raise FixtureInvalida("atletas.json fora do formato esperado") from None
    return dados


def carregar(session: Session, dados: dict, agora: datetime | None = None) -> dict[str, int]:
    """Grava e devolve `{chave do atleta: id}` mais `treinos`. Nao faz commit."""
    agora = agora or datetime.now(timezone.utc)
    assessoria = session.scalars(select(Assessoria).where(Assessoria.nome == dados["assessoria"])).first()
    if assessoria is None:
        assessoria = Assessoria(nome=dados["assessoria"])
        session.add(assessoria)
        session.flush()
    saida: dict[str, int] = {}
    n_treinos = 0
    for chave, a in dados["atletas"].items():
        atleta = session.scalars(select(Atleta).where(Atleta.nome == a["nome"]).order_by(Atleta.id)).first()
        if atleta is None:
            atleta = Atleta(assessoria_id=assessoria.id, nome=a["nome"])
            session.add(atleta)
            session.flush()
        elif atleta.assessoria_id != assessoria.id:
            raise FixtureInvalida("ja existe um atleta com o nome de um da fixture que nao veio desta carga")
        saida[chave] = atleta.id
        for t in a["treinos"]:
            # O dia vem do calendario LOCAL (America/Sao_Paulo), nao do UTC: entre 21h e 24h de Sao Paulo a data UTC ja e a do dia seguinte e
            # "ontem" caia em "hoje" (#715). O treino fica as 12h UTC (09h local) desse dia.
            dia = agora.astimezone(FUSO_PADRAO).date() - timedelta(days=t["dias_atras"])
            inicio = datetime(dia.year, dia.month, dia.day, 12, 0, tzinfo=timezone.utc)
            ativ = session.scalars(select(Atividade).where(Atividade.atleta_id == atleta.id, Atividade.fonte == FONTE,
                                                           Atividade.fonte_id == t["fonte_id"])).first()
            if ativ is None:
                ativ = Atividade(atleta_id=atleta.id, fonte=FONTE, fonte_id=t["fonte_id"], modalidade=t["modalidade"], inicio=inicio,
                                 duracao_s=0.0)
                session.add(ativ)
            ativ.modalidade, ativ.inicio, ativ.fuso_min = t["modalidade"], inicio, -180
            ativ.duracao_s, ativ.distancia_m, ativ.fc_media = t["minutos"] * 60.0, float(t["distancia_m"]), t.get("fc_media")
            ativ.tipo_treino = t["tipo_treino"]
            ativ.tipo_origem = "sugestao" if t["tipo_treino"] else None
            session.flush()
            n_treinos += 1
            c = t.get("checkin")
            if c is None:
                continue
            ck = session.scalars(select(CheckinTreino).where(CheckinTreino.atividade_id == ativ.id)).first()
            if ck is None:
                ck = CheckinTreino(atividade_id=ativ.id, registrado_em=inicio + timedelta(hours=1))
                session.add(ck)
            marcas = {k: k in c["atalhos"] for k in CHECKIN_ATALHOS}
            ck.pse, ck.sensacao, ck.texto, ck.versao = c["pse"], c["sensacao"], c.get("texto"), VERSAO_CHECKIN
            ck.nada_a_relatar = not any(marcas.values()) and not c.get("texto")
            for k, v in marcas.items():
                setattr(ck, k, v)
            ck.atualizado_em = inicio + timedelta(hours=1)
    session.flush()
    saida["treinos"] = n_treinos
    return saida


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m worker.carregar_chat",
                                description="Carrega no banco local os atletas e treinos sinteticos das fixtures do chat.")
    p.add_argument("--fixtures", type=Path, default=None, help="pasta com atletas.json (padrao: tests/fixtures/chat da API)")
    args = p.parse_args(argv)
    try:
        dados = _ler(args.fixtures or _pasta_padrao())
    except FixtureInvalida as e:
        print(f"erro: {e}", file=sys.stderr)
        return 1

    from app.db.session import SessionLocal  # usa DATABASE_URL
    from app.servicos.carga import calcular_carga_do_atleta

    with SessionLocal() as session:
        try:
            ids = carregar(session, dados)
        except FixtureInvalida as e:
            session.rollback()
            print(f"erro: {e}", file=sys.stderr)
            return 1
        session.commit()
        n_treinos = ids.pop("treinos")
        for atleta_id in ids.values():
            calcular_carga_do_atleta(session, atleta_id)
    print(f"atletas={len(ids)} treinos={n_treinos}")
    print("  ".join(f"{chave}={i}" for chave, i in ids.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
