from sqlalchemy import Connection, inspect, text

from app.core.db import migration


@migration
def interviews_to_appointments(conn: Connection) -> None:
    """Older databases keep appointments in an `interviews` table whose type described
    the interview format. Copy those rows into `appointments` (keeping their ids) and
    drop the old table. A phone interview becomes a phone call; every other format
    (video, on-site, technical, HR) becomes an interview."""
    if "interviews" not in inspect(conn).get_table_names():
        return
    conn.execute(text(
        "INSERT INTO appointments (id, application_id, scheduled_at, type, notes) "
        "SELECT id, application_id, scheduled_at, "
        "CASE type WHEN 'phone' THEN 'phone_call' ELSE 'interview' END, "  # &line[AppointmentType]
        "notes FROM interviews"
    ))
    conn.execute(text("DROP TABLE interviews"))
