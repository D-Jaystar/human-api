import sqlite3
from datetime import datetime, timedelta, timezone

try:
    from backend.db.database import get_db_connection
except ModuleNotFoundError:
    from database import get_db_connection


def register_device(device_id: str, name: str, token_hash: str) -> bool:
    """
    Registreert een nieuw apparaat in de database.
    Geeft False terug als het apparaat al geregistreerd is.
    """
    try:
        with get_db_connection() as db_connection:
            cursor = db_connection.cursor()
            cursor.execute(
                "INSERT INTO devices (id, name, token_hash) VALUES (?, ?, ?)",
                (device_id, name, token_hash),
            )
            db_connection.commit()
            return True
    except sqlite3.IntegrityError:
        return False


def get_device(device_id: str) -> sqlite3.Row | None:
    """
    Haalt een specifiek apparaat op via zijn device_id.
    """
    with get_db_connection() as conn:
        cursor = conn.execute(
            "SELECT * FROM devices WHERE id = ?",
            (device_id,),
        )
        return cursor.fetchone()


def log_activity(
    device_id: str,
    app_name: str,
    window_title: str,
    is_afk: bool,
    start_time: str,
    end_time: str,
    duration_sec: int,
) -> int | None:
    """
    Slaat een tijdblok aan activiteit op in de database.
    """
    try:
        with get_db_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO activity_logs (device_id, app_name, window_title, is_afk, start_time, end_time, duration_sec)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (device_id, app_name, window_title, int(is_afk), start_time, end_time, duration_sec),
            )
            conn.commit()
            return cursor.lastrowid
    except sqlite3.Error:
        return None


def get_recent_activities(device_id: str, limit: int = 10) -> list[sqlite3.Row]:
    """
    Haalt de meest recente activiteiten op van een apparaat (gesorteerd van nieuw naar oud).
    """
    with get_db_connection() as conn:
        cursor = conn.execute(
            """
            SELECT * FROM activity_logs WHERE device_id = ? ORDER BY start_time DESC LIMIT ?
            """,
            (device_id, limit),
        )
        return cursor.fetchall()


def log_health_metric(
    device_id: str,
    metric_type: str,
    value: float,
    recorded_at: str,
) -> int | None:
    """
    Slaat een gezondheidsmeting (bijv. stappen, slaap) op in de database.
    """
    try:
        with get_db_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO health_metrics (device_id, metric_type, value, recorded_at)
                VALUES (?, ?, ?, ?)
                """,
                (device_id, metric_type, value, recorded_at),
            )
            conn.commit()
            return cursor.lastrowid
    except sqlite3.Error:
        return None


def get_health_metric(
    device_id: str,
    metric_type: str | None = None,
    limit: int = 10,
) -> list[sqlite3.Row]:
    """
    Haalt recente gezondheidsmetingen op (optioneel gefilterd op metric_type).
    """
    with get_db_connection() as conn:
        if metric_type:
            cursor = conn.execute(
                """
                SELECT * FROM health_metrics WHERE device_id = ? AND metric_type = ?
                ORDER BY recorded_at DESC LIMIT ?
                """,
                (device_id, metric_type, limit),
            )
        else:
            cursor = conn.execute(
                """
                SELECT * FROM health_metrics WHERE device_id = ?
                ORDER BY recorded_at DESC LIMIT ?
                """,
                (device_id, limit),
            )
        return cursor.fetchall()


def save_hourly_stats(
    hour_bucket: str,
    active_sec: int,
    afk_sec: int,
    context_switches: int,
    top_app: str | None = None,
    fragmentation_rate: float = 0.0,
) -> bool:
    """
    Slaat berekende statistieken per uur op (of werkt deze bij als het uur al bestaat).
    """
    try:
        with get_db_connection() as conn:
            conn.execute(
                """
                INSERT INTO hourly_stats (hour_bucket, active_sec, afk_sec, context_switches, top_app, fragmentation_rate)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(hour_bucket) DO UPDATE SET
                    active_sec = excluded.active_sec,
                    afk_sec = excluded.afk_sec,
                    context_switches = excluded.context_switches,
                    top_app = excluded.top_app,
                    fragmentation_rate = excluded.fragmentation_rate
                """,
                (hour_bucket, active_sec, afk_sec, context_switches, top_app, fragmentation_rate),
            )
            conn.commit()
            return True
    except sqlite3.Error:
        return False


def get_hourly_stats(hour_bucket: str) -> sqlite3.Row | None:
    """
    Haalt berekende statistieken voor een specifiek uur op (bijv. '2026-11-07 21:00').
    """
    with get_db_connection() as conn:
        cursor = conn.execute(
            "SELECT * FROM hourly_stats WHERE hour_bucket = ?",
            (hour_bucket,),
        )
        return cursor.fetchone()

def get_logs_for_hour(hour_bucket: str) -> list[sqlite3.Row]:
    """
    Haalt alle activiteitslogs op die binnen één specifiek uur (UTC) vallen.
    """
    start_dt = datetime.strptime(hour_bucket, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
    end_dt = start_dt + timedelta(hours=1)

    start_iso = start_dt.isoformat()
    end_iso = end_dt.isoformat()

    with get_db_connection() as conn:
        cursor = conn.execute(
            """
            SELECT * FROM activity_logs
            WHERE start_time >= ? AND start_time < ?
            ORDER BY start_time ASC
            """,
            (start_iso, end_iso),
        )
        return cursor.fetchall()

         


