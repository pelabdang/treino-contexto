"""Entrada do parser: zip, pasta, summarizedActivities.json ou .fit soltos."""

from __future__ import annotations

import hashlib
import io
import json
import logging
import zipfile
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from . import tipos, unidades
from .fit import FitLido, FitSemAtividade, ler_fit
from .modelos import AtividadeImportada
from .posicao import arredondar_posicao, e_indoor

log = logging.getLogger(__name__)

TOLERANCIA_S = 60
SUFIXO_JSON = "summarizedactivities.json"
PROFUNDIDADE_MAX_ZIP = 3


@dataclass
class _Fit:
    caminho: str
    lido: FitLido
    usado: bool = False


def _arquivos(caminho: Path) -> Iterator[tuple[str, bytes]]:
    """Gera (caminho logico, bytes) de todo arquivo relevante, abrindo zips aninhados."""
    if caminho.is_dir():
        for f in sorted(p for p in caminho.rglob("*") if p.is_file()):
            nome = f.relative_to(caminho).as_posix()
            if _relevante(nome):  # nao le os outros arquivos (a exportacao real tem centenas de MB)
                yield from _conteudo(nome, f.read_bytes(), 0)
    elif caminho.is_file():
        yield from _conteudo(caminho.name, caminho.read_bytes(), 0, solto=True)
    else:
        raise FileNotFoundError(f"Exportacao nao encontrada: {caminho}")


def _relevante(nome: str) -> bool:
    baixo = nome.lower()
    if "__macosx/" in baixo or baixo.rsplit("/", 1)[-1].startswith("._"):  # lixo do Finder ao zipar no macOS
        return False
    return baixo.endswith((".zip", ".fit")) or baixo.endswith(SUFIXO_JSON)


def _conteudo(nome: str, dados: bytes, nivel: int, solto: bool = False) -> Iterator[tuple[str, bytes]]:
    baixo = nome.lower()
    if baixo.endswith(".zip"):
        if nivel >= PROFUNDIDADE_MAX_ZIP:
            log.warning("zip aninhado fundo demais, ignorado: %s", nome)
            return
        try:
            with zipfile.ZipFile(io.BytesIO(dados)) as z:
                for membro in sorted(z.namelist()):
                    if not membro.endswith("/") and _relevante(membro):
                        yield from _conteudo(f"{nome}!/{membro}", z.read(membro), nivel + 1)
        except zipfile.BadZipFile:
            log.warning("zip corrompido, ignorado: %s", nome)
    elif baixo.endswith(".fit"):
        yield nome, dados
    elif baixo.endswith(".json") and (solto or baixo.endswith(SUFIXO_JSON)):
        yield nome, dados


def _atividades_json(nome: str, dados: bytes) -> list[dict]:
    try:
        obj = json.loads(dados)
    except ValueError:
        log.warning("JSON invalido, ignorado: %s", nome)
        return []
    itens: list[dict] = []
    blocos = obj if isinstance(obj, list) else [obj]
    for b in blocos:
        if isinstance(b, dict) and "summarizedActivitiesExport" in b:
            itens.extend(b["summarizedActivitiesExport"])
        elif isinstance(b, dict) and "activityId" in b:
            itens.append(b)
    return [i for i in itens if isinstance(i, dict)]


def _de_json(item: dict, caminho_json: str) -> AtividadeImportada | None:
    try:
        fonte_id = str(item["activityId"])
        inicio = unidades.epoch_ms_para_datetime(item["startTimeGmt"])
    except (KeyError, TypeError, ValueError, OverflowError):
        log.warning("atividade do JSON sem activityId/startTimeGmt validos, ignorada (%s)", caminho_json)
        return None
    modalidade, subtipo = tipos.de_json(item.get("activityType"), item.get("sportType"))

    def conv(chave, f):
        v = item.get(chave)
        return f(v) if isinstance(v, (int, float)) else None

    hr = item.get("avgHr")
    local = item.get("startTimeLocal")
    gmt = item["startTimeGmt"]
    inicio_local = (unidades.inicio_local(gmt, local)
                    if isinstance(local, (int, float)) and -12 * 3600_000 <= local - gmt <= 14 * 3600_000 else None)
    posicao = None if e_indoor(subtipo) else arredondar_posicao(item.get("startLatitude"), item.get("startLongitude"))
    lat, lon = posicao if posicao else (None, None)
    return AtividadeImportada(
        fonte_id=fonte_id, modalidade=modalidade, subtipo=subtipo, inicio=inicio, inicio_lat=lat, inicio_lon=lon,
        inicio_local=inicio_local, duracao_s=conv("duration", unidades.ms_para_s), distancia_m=conv("distance", unidades.cm_para_m),
        fc_media=round(hr) if isinstance(hr, (int, float)) else None, arquivo_bruto=caminho_json,
    )


def _posicao_fit(lido: FitLido, subtipo: str | None) -> dict:
    """Posicao do FIT para a atividade; indoor nao guarda (ADR 0007, item 2)."""
    if e_indoor(subtipo):
        return {}
    return {"inicio_lat": lido.inicio_lat, "inicio_lon": lido.inicio_lon}


def _de_fit(f: _Fit) -> AtividadeImportada:
    modalidade, subtipo = tipos.de_fit(f.lido.sport, f.lido.sub_sport)
    return AtividadeImportada(
        fonte_id=f.lido.id_derivado, modalidade=modalidade, subtipo=subtipo, inicio=f.lido.inicio,
        duracao_s=f.lido.duracao_s, distancia_m=f.lido.distancia_m, fc_media=f.lido.fc_media,
        arquivo_bruto=f.caminho, voltas=list(f.lido.voltas), **_posicao_fit(f.lido, subtipo),
    )


def ler_atividade_fit(conteudo: bytes, fonte: str = "garmin_export") -> AtividadeImportada:
    """Um FIT em memoria (upload) como atividade. Levanta `FitSemAtividade` ou `ValueError` (ver `ler_fit`).

    Sem horario local (`inicio_local` fica `None`) e sem `arquivo_bruto`: quem guarda o arquivo preenche.
    """
    lido = ler_fit(conteudo)
    modalidade, subtipo = tipos.de_fit(lido.sport, lido.sub_sport)
    return AtividadeImportada(
        fonte_id=lido.id_derivado, modalidade=modalidade, subtipo=subtipo, inicio=lido.inicio,
        duracao_s=lido.duracao_s, distancia_m=lido.distancia_m, fc_media=lido.fc_media,
        arquivo_bruto=None, fonte=fonte, voltas=list(lido.voltas), **_posicao_fit(lido, subtipo),
        workout_rpe=lido.workout_rpe, workout_feel=lido.workout_feel,
    )


def ler_exportacao(caminho: str | Path) -> list[AtividadeImportada]:
    """Le a exportacao Garmin (zip, pasta, summarizedActivities.json ou .fit) sem tocar no banco.

    Arquivo corrompido ou atividade sem FIT nao derruba a leitura: entra sem voltas e gera aviso no log.
    """
    jsons: dict[str, AtividadeImportada] = {}
    fits: list[_Fit] = []
    vistos: set[bytes] = set()
    repetidos = nao_atividade = 0
    for nome, dados in _arquivos(Path(caminho)):
        if nome.lower().endswith(".fit"):
            digest = hashlib.sha1(dados).digest()
            if digest in vistos:  # mesmo arquivo em outra copia da exportacao (ex.: Arquivo.zip + pasta extraida)
                repetidos += 1
                continue
            vistos.add(digest)
            try:
                lido = ler_fit(dados)
                if any(f.lido.id_derivado == lido.id_derivado for f in fits):
                    log.warning("FIT repetido na exportacao, ignorado: %s", nome)
                    continue
                fits.append(_Fit(nome, lido))
            except FitSemAtividade:
                nao_atividade += 1
            except ValueError as e:
                log.warning("FIT ignorado (%s): %s", nome, e)
        else:
            for item in _atividades_json(nome, dados):
                ativ = _de_json(item, nome)
                if ativ and ativ.fonte_id not in jsons:
                    jsons[ativ.fonte_id] = ativ

    log.info("FIT: %d lidos, %d repetidos, %d que nao sao atividade", len(fits), repetidos, nao_atividade)
    # Pareia o par mais proximo primeiro (empate: ordem por inicio e id). Na ordem simples do JSON, o FIT de uma
    # parte de triatlo seria tomado pela troca que a antecede (a ate 60 s), so por comecar antes.
    ordenadas = sorted(jsons.values(), key=lambda a: (a.inicio, a.fonte_id))
    pares = sorted(
        ((abs((f.lido.inicio - ativ.inicio).total_seconds()), i, j)
         for i, ativ in enumerate(ordenadas) for j, f in enumerate(fits)
         if abs((f.lido.inicio - ativ.inicio).total_seconds()) <= TOLERANCIA_S),
    )
    com_fit: set[int] = set()
    for _, i, j in pares:
        ativ, f = ordenadas[i], fits[j]
        if i in com_fit or f.usado:
            continue
        com_fit.add(i)
        f.usado = True
        ativ.voltas = list(f.lido.voltas)
        ativ.arquivo_bruto = f.caminho
        if ativ.inicio_lat is None and not e_indoor(ativ.subtipo):  # o JSON vale; sem posicao nele, a do FIT
            ativ.inicio_lat, ativ.inicio_lon = f.lido.inicio_lat, f.lido.inicio_lon
    for i, ativ in enumerate(ordenadas):
        if i not in com_fit:
            log.warning("atividade %s sem FIT correspondente: entra sem voltas", ativ.fonte_id)

    resultado = list(jsons.values()) + [_de_fit(f) for f in fits if not f.usado]
    return sorted(resultado, key=lambda a: (a.inicio, a.fonte_id))
