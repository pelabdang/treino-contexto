"""FIT sintetico em memoria com `workout_rpe` e `workout_feel` na session (valores inventados; nenhum arquivo, nenhum dado real)."""

from datetime import datetime, timezone

from fit_tool.fit_file_builder import FitFileBuilder
from fit_tool.profile.messages.file_id_message import FileIdMessage
from fit_tool.profile.messages.session_message import SessionMessage
from fit_tool.profile.profile_type import FileType, Manufacturer, Sport


def fit_com_esforco(inicio: datetime, *, rpe=None, feel=None, sport=Sport.RUNNING, duracao_s=1800.0, serie=1) -> bytes:
    ms = int(inicio.astimezone(timezone.utc).timestamp() * 1000)
    b = FitFileBuilder(auto_define=True, min_string_size=50)
    fid = FileIdMessage()
    fid.type = FileType.ACTIVITY
    fid.manufacturer = Manufacturer.GARMIN.value
    fid.product = 1
    fid.serial_number = 3000 + serie
    fid.time_created = ms
    b.add(fid)
    s = SessionMessage()
    s.message_index = 0
    s.start_time = ms
    s.timestamp = ms + int(duracao_s * 1000)
    s.total_elapsed_time = duracao_s
    s.total_timer_time = duracao_s
    s.total_distance = 5000.0
    s.avg_heart_rate = 140
    s.sport = sport
    if rpe is not None:
        s.workout_rpe = rpe
    if feel is not None:
        s.workout_feel = feel
    b.add(s)
    return b.build().to_bytes()
