"""Busca diaria do Garmin: um comando so, treinos e depois recuperacao (issue #778, paralela da Meta 17).

    uv run python -m worker.busca_diaria --atleta "<nome>" [--dias 7] [--sem-clima]

Roda em sequencia `worker.buscar_garmin` (janela dos ultimos `--dias`, padrao 7, via `--desde`) e `worker.buscar_recuperacao`
(a faixa dela e a propria: ultima noite menos 2 dias, ou o buraco mais antigo). UM login por execucao, repassado aos dois, sem
perguntar codigo de MFA (feito para o Agendador de Tarefas, sem ninguem na frente do terminal). So local, na conta do proprio
atleta, biblioteca nao oficial (veja `worker.garmin_cliente`).

Trava: arquivo `busca-diaria.lock` ao lado do token (`dados-garmin/`), criado de forma exclusiva; outra execucao ao mesmo tempo
sai com 7 sem tocar em nada (o token e o mesmo). Trava com mais de `TRAVA_VELHA_S` (travada por queda de energia ou kill) e refeita.

Para sem repetir: login recusado (2), MFA (3), limite 429 (4) e rede (5) nos treinos nao seguem para a recuperacao, e nao ha nova
tentativa. Banco desligado: 8. Outro erro do Garmin ou FIT que falhou nos treinos (6): a recuperacao ainda roda.

Codigos de saida: 0 ok; 1 configuracao ou argumento; 2 login recusado; 3 MFA; 4 limite; 5 rede; 6 outro erro do Garmin;
7 ja ha uma execucao em andamento; 8 banco indisponivel.

Registro (`busca-diaria.log`, ao lado do token, fora do git): UMA linha por execucao com a hora UTC, o codigo de saida e as
contagens `chave=numero` que os dois comandos imprimem. Nunca credenciais, token, datas, valores nem texto de erro.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import os
import re
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from worker import buscar_garmin, buscar_recuperacao
from worker.garmin_cliente import ClienteGarminConnect, ErroGarmin, ler_ambiente, pasta_token

COD_EM_ANDAMENTO, COD_BANCO = 7, 8
TRAVA_VELHA_S = 3 * 3600
PARAM_SEM_RECUPERACAO = {1, 2, 3, 4, 5}  # depois destes, a recuperacao nao roda
_CONTAGEM = re.compile(r"\b([a-z_]+)=(\d+)\b")


class EmAndamento(Exception):
    pass


@contextlib.contextmanager
def trava(caminho: Path, agora=time.time):
    """Cria `caminho` com `O_EXCL`; levanta `EmAndamento` se ja existe e e recente. Solta no fim, mesmo com erro."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    for _ in range(2):
        try:
            fd = os.open(caminho, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except FileExistsError:
            try:
                velha = agora() - caminho.stat().st_mtime > TRAVA_VELHA_S
            except FileNotFoundError:
                continue  # soltada agora mesmo: tenta de novo
            if not velha:
                raise EmAndamento from None
            try:
                caminho.unlink()
            except FileNotFoundError:
                pass
    else:
        raise EmAndamento
    os.close(fd)
    try:
        yield
    finally:
        try:
            caminho.unlink()
        except FileNotFoundError:
            pass


def _contagens(saida: str) -> str:
    """So `chave=numero` das linhas de resultado (`garmin:` e `recuperacao:`); nada mais da saida entra no registro."""
    partes = []
    for linha in saida.splitlines():
        for prefixo in ("garmin", "sugestoes", "recuperacao"):
            if linha.startswith(prefixo + ":"):
                partes.append(prefixo + " " + " ".join(f"{k}={v}" for k, v in _CONTAGEM.findall(linha)))
    return " | ".join(partes)


def _registrar(caminho: Path, agora: datetime, codigo: int, treinos: int | None, recuperacao: int | None, contagens: str) -> None:
    linha = (f"{agora.strftime('%Y-%m-%dT%H:%M:%SZ')} saida={codigo} treinos={'-' if treinos is None else treinos} "
             f"recuperacao={'-' if recuperacao is None else recuperacao} {contagens}".rstrip())
    try:
        with caminho.open("a", encoding="utf-8") as f:
            f.write(linha + "\n")
    except OSError:
        print("aviso: registro nao gravado", file=sys.stderr)


def _rodar(cmd, *a, **k) -> tuple[int, str]:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        codigo = cmd(*a, **k)
    saida = buf.getvalue()
    sys.stdout.write(saida)
    return codigo, saida


def main(argv: list[str] | None = None, cliente=None, session_factory=None, clima_cliente=None, hoje: date | None = None,
         env: dict[str, str] | None = None, fit_dir: Path | None = None, pasta: Path | None = None, pausa=time.sleep,
         agora: datetime | None = None, entrar=ClienteGarminConnect.entrar) -> int:
    p = argparse.ArgumentParser(prog="python -m worker.busca_diaria",
                                description="Busca diaria do Garmin: treinos e depois recuperacao (piloto local).")
    p.add_argument("--atleta", required=True, help="nome do atleta (precisa existir)")
    p.add_argument("--dias", type=int, default=7, help="janela dos treinos, em dias contando hoje (padrao 7)")
    p.add_argument("--sem-clima", action="store_true", help="nao busca o clima no Open-Meteo (a posicao nao sai da maquina)")
    args = p.parse_args(argv)
    if args.dias < 1:
        print("erro: --dias deve ser pelo menos 1", file=sys.stderr)
        return 1

    pasta = pasta or pasta_token(ler_ambiente(env).get("GARMINTOKENS") or None).parent
    agora = agora or datetime.now(timezone.utc)
    dia = hoje or buscar_recuperacao.hoje_local()
    if session_factory is None:
        from app.db.session import SessionLocal as session_factory  # usa DATABASE_URL

    try:
        with trava(pasta / "busca-diaria.lock"):
            return _executar(args, cliente, session_factory, clima_cliente, dia, env, fit_dir, pasta, pausa, agora, entrar)
    except EmAndamento:
        print("erro: ja ha uma busca diaria em andamento (ou a trava e recente); nada foi feito", file=sys.stderr)
        return COD_EM_ANDAMENTO


def _executar(args, cliente, session_factory, clima_cliente, dia, env, fit_dir, pasta, pausa, agora, entrar) -> int:
    log = pasta / "busca-diaria.log"
    try:
        with session_factory() as s:  # o banco precisa estar de pe antes de qualquer login
            s.execute(text("select 1"))
    except SQLAlchemyError:
        print("erro: banco indisponivel; ligue o banco e rode de novo (nada foi buscado no Garmin)", file=sys.stderr)
        _registrar(log, agora, COD_BANCO, None, None, "")
        return COD_BANCO

    cod_t = cod_r = None
    contagens = ""
    try:
        if cliente is None:
            cliente = entrar(env, ler_codigo=lambda: None)  # a unica tentativa de login; sem terminal nao pergunta MFA
        desde = dia - timedelta(days=args.dias - 1)
        argv_t = ["--atleta", args.atleta, "--desde", desde.isoformat(), "--ate", dia.isoformat()]
        if args.sem_clima:
            argv_t.append("--sem-clima")
        cod_t, out_t = _rodar(buscar_garmin.main, argv_t, cliente=cliente, session_factory=session_factory,
                              clima_cliente=clima_cliente, hoje=dia, env=env, fit_dir=fit_dir)
        contagens = _contagens(out_t)
        if cod_t not in PARAM_SEM_RECUPERACAO:
            cod_r, out_r = _rodar(buscar_recuperacao.main, ["--atleta", args.atleta], cliente=cliente,
                                  session_factory=session_factory, hoje=dia, env=env, pausa=pausa, agora=agora)
            contagens = " | ".join(x for x in (contagens, _contagens(out_r)) if x)
    except ErroGarmin as e:  # login recusado, MFA, configuracao: mensagem fixa da biblioteca do cliente
        print(f"erro: {e}", file=sys.stderr)
        cod_t = e.codigo
    except SQLAlchemyError:
        print("erro: banco indisponivel durante a busca; rode de novo", file=sys.stderr)
        cod_t = cod_r = COD_BANCO
    final = cod_t if cod_t else (cod_r or 0)
    if cod_t == COD_BANCO:
        final = COD_BANCO
    _registrar(log, agora, final, cod_t, cod_r, contagens)
    return final


if __name__ == "__main__":
    sys.exit(main())
