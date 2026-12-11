try:
    from backend.db.crud import get_logs_for_hour, save_hourly_stats
except ModuleNotFoundError:
    from db.crud import get_logs_for_hour, save_hourly_stats


def aggregate_hour(hour_bucket: str) -> dict:
    """
    Verwerkt alle activiteitslogs binnen één uur (UTC) naar uurtotaal-statistieken
    en slaat deze op in de tabel hourly_stats.
    """
    logs = get_logs_for_hour(hour_bucket)
    active_sec = 0
    afk_sec = 0
    context_switches = 0
    app_duration: dict[str, int] = {}
    prev_app: str | None = None

    for row in logs:
        duration = row["duration_sec"]
        app_name = row["app_name"]

        if row["is_afk"] == 1:
            afk_sec += duration
        else:
            active_sec += duration
            app_duration[app_name] = app_duration.get(app_name, 0) + duration

            if prev_app is not None and app_name != prev_app:
                context_switches += 1
            prev_app = app_name

    if app_duration:
        top_app = max(app_duration, key=app_duration.get)
    else:
        top_app = None

    if active_sec > 0:
        active_minutes = active_sec / 60
        fragmentation_rate = round(context_switches / active_minutes, 2)
    else:
        fragmentation_rate = 0.0

    save_hourly_stats(
        hour_bucket=hour_bucket,
        active_sec=active_sec,
        afk_sec=afk_sec,
        context_switches=context_switches,
        top_app=top_app,
        fragmentation_rate=fragmentation_rate,
    )

    return {
        "hour_bucket": hour_bucket,
        "active_sec": active_sec,
        "afk_sec": afk_sec,
        "context_switches": context_switches,
        "top_app": top_app,
        "fragmentation_rate": fragmentation_rate,
    }

def aggregate_day(date_str: str) -> list[dict]:
    daily_results = []
    for hour in range(24):
        hour_bucket = f"{date_str} {hour:02d}:00"
        stats = aggregate_hour(hour_bucket)
        if stats["active_sec"] > 0 or stats["afk_sec"] > 0:
            daily_results.append(stats)
    return daily_results