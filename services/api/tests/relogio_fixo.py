"""Relogio fixo para testes de rotas que leem "hoje" do relogio real (`hoje_do_atleta`, issue #946)."""

from datetime import date, datetime, timezone

import pytest

HOJE = date(2030, 3, 14)
AGORA = datetime(2030, 3, 14, 18, 0, tzinfo=timezone.utc)  # depois das atividades de 12h UTC de `HOJE - n`


class _DatetimeFixo(datetime):
    @classmethod
    def now(cls, tz=None):
        return AGORA if tz is None else AGORA.astimezone(tz)


@pytest.fixture
def relogio_fixo(monkeypatch):
    """Congela `datetime.now` em `carga_leitura` (de onde `hoje_do_atleta` e `serie_do_atleta` tiram o relogio)."""
    monkeypatch.setattr("app.servicos.carga_leitura.datetime", _DatetimeFixo)
