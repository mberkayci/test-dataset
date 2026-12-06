import pytest
from sqlalchemy import select

from app.appointments.models import Appointment
from tests.helpers import company_id  # &line[ApplicationCompany]


def _create_application(client):
    body = {"company_id": company_id(client), "position": "Backend Engineer", "source": "linkedin"}  # &line[ApplicationCompany]
    return client.post("/applications", json=body).json()["id"]


def _add(client, app_id, **overrides):
    body = {"scheduled_at": "2026-12-01T10:00:00Z", "type": "phone_call", **overrides}
    return client.post(f"/applications/{app_id}/appointments", json=body)


def _list(client, app_id):
    return client.get(f"/applications/{app_id}/appointments")


# &begin[AddAppointment]
def test_add_appointment(client):
    app_id = _create_application(client)
    res = _add(client, app_id, type="assessment_center", notes="  Bring portfolio  ")
    assert res.status_code == 201
    data = res.json()
    assert data["application_id"] == app_id
    assert data["type"] == "assessment_center"
    assert data["notes"] == "Bring portfolio"
    assert data["scheduled_at"] == "2026-12-01T10:00:00Z"


def test_add_appointment_notes_optional_and_blank_is_null(client):
    app_id = _create_application(client)
    assert _add(client, app_id).json()["notes"] is None
    assert _add(client, app_id, notes="   ").json()["notes"] is None


def test_add_appointment_converts_offset_to_utc(client):
    app_id = _create_application(client)
    res = _add(client, app_id, scheduled_at="2026-12-01T10:00:00+02:00")
    assert res.json()["scheduled_at"] == "2026-12-01T08:00:00Z"


@pytest.mark.parametrize(
    "overrides",
    [
        {"type": "lunch"},
        {"type": "phone"},  # &line[AppointmentType]
        {"scheduled_at": "tomorrow"},
        {"scheduled_at": None},
        {"notes": "x" * 2001},
    ],
)
def test_add_appointment_rejects_invalid_input(client, overrides):
    app_id = _create_application(client)
    assert _add(client, app_id, **overrides).status_code == 422


def test_add_appointment_unknown_application(client):
    assert _add(client, 999).status_code == 404
# &end[AddAppointment]


# &begin[ListAppointments]
def test_list_appointments_sorted_by_date(client):
    app_id = _create_application(client)
    _add(client, app_id, scheduled_at="2026-12-10T09:00:00Z", type="assessment_center")
    _add(client, app_id, scheduled_at="2026-12-01T09:00:00Z", type="phone_call")
    _add(client, app_id, scheduled_at="2026-12-05T14:30:00Z", type="interview")
    res = _list(client, app_id)
    assert res.status_code == 200
    assert [i["type"] for i in res.json()] == ["phone_call", "interview", "assessment_center"]


def test_list_appointments_is_per_application(client):
    a, b = _create_application(client), _create_application(client)
    _add(client, a)
    assert len(_list(client, a).json()) == 1
    assert _list(client, b).json() == []


def test_list_appointments_unknown_application(client):
    assert _list(client, 999).status_code == 404
# &end[ListAppointments]


# &begin[UpdateAppointment]
def test_update_appointment_partial(client):
    app_id = _create_application(client)
    appointment = _add(client, app_id, notes="Initial").json()
    res = client.patch(
        f"/applications/{app_id}/appointments/{appointment['id']}",
        json={"scheduled_at": "2026-12-02T15:00:00Z", "type": "interview"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["scheduled_at"] == "2026-12-02T15:00:00Z"
    assert data["type"] == "interview"
    assert data["notes"] == "Initial"


def test_update_appointment_can_clear_notes(client):
    app_id = _create_application(client)
    appointment = _add(client, app_id, notes="Initial").json()
    res = client.patch(f"/applications/{app_id}/appointments/{appointment['id']}", json={"notes": None})
    assert res.json()["notes"] is None


@pytest.mark.parametrize("body", [{"type": None}, {"scheduled_at": None}, {"type": "lunch"}])
def test_update_appointment_rejects_invalid_input(client, body):
    app_id = _create_application(client)
    appointment = _add(client, app_id).json()
    res = client.patch(f"/applications/{app_id}/appointments/{appointment['id']}", json=body)
    assert res.status_code == 422


def test_update_appointment_of_other_application_is_not_found(client):
    a, b = _create_application(client), _create_application(client)
    appointment = _add(client, a).json()
    res = client.patch(f"/applications/{b}/appointments/{appointment['id']}", json={"type": "interview"})
    assert res.status_code == 404
    assert client.patch(f"/applications/{a}/appointments/999", json={"type": "interview"}).status_code == 404
# &end[UpdateAppointment]


# &begin[DeleteAppointment]
def test_delete_appointment(client):
    app_id = _create_application(client)
    keep = _add(client, app_id, scheduled_at="2026-12-01T09:00:00Z").json()
    drop = _add(client, app_id, scheduled_at="2026-12-02T09:00:00Z").json()
    res = client.delete(f"/applications/{app_id}/appointments/{drop['id']}")
    assert res.status_code == 204
    assert [i["id"] for i in _list(client, app_id).json()] == [keep["id"]]
    assert client.delete(f"/applications/{app_id}/appointments/{drop['id']}").status_code == 404


def test_delete_appointment_of_other_application_is_not_found(client):
    a, b = _create_application(client), _create_application(client)
    appointment = _add(client, a).json()
    assert client.delete(f"/applications/{b}/appointments/{appointment['id']}").status_code == 404
    assert len(_list(client, a).json()) == 1
# &end[DeleteAppointment]


def test_deleting_application_deletes_its_appointments(client, db_session):
    app_id = _create_application(client)
    _add(client, app_id)
    client.delete(f"/applications/{app_id}")
    remaining = db_session.scalars(
        select(Appointment).where(Appointment.application_id == app_id)
    ).all()
    assert remaining == []


# &begin[AddAppointment]
def _move(client, app_id, state):
    return client.post(f"/applications/{app_id}/state", json={"state": state})


def _app(client, app_id):
    return client.get(f"/applications/{app_id}").json()


def _history(client, app_id):
    return client.get(f"/applications/{app_id}/history").json()


@pytest.mark.parametrize("path", [[], ["screening"], ["interview"], ["interview", "offer"]])
def test_add_appointment_does_not_change_state(client, path):
    app_id = _create_application(client)
    for state in path:
        _move(client, app_id, state)
    state_before = _app(client, app_id)["state"]
    history_before = _history(client, app_id)
    assert _add(client, app_id).status_code == 201
    assert _add(client, app_id).status_code == 201
    assert _app(client, app_id)["state"] == state_before
    assert _history(client, app_id) == history_before


@pytest.mark.parametrize("final_state", ["rejected", "withdrawn"])
def test_add_appointment_blocked_for_final_states(client, final_state):
    app_id = _create_application(client)
    _move(client, app_id, final_state)
    res = _add(client, app_id)
    assert res.status_code == 409
    assert final_state in res.json()["detail"]
    assert _list(client, app_id).json() == []
    assert _app(client, app_id)["state"] == final_state
    assert len(_history(client, app_id)) == 1
# &end[AddAppointment]


# &begin[AppointmentType]
@pytest.mark.parametrize("type_", ["interview", "phone_call", "assessment_center"])
def test_appointment_types(client, type_):
    app_id = _create_application(client)
    res = _add(client, app_id, type=type_)
    assert res.status_code == 201
    assert res.json()["type"] == type_
    assert _list(client, app_id).json()[0]["type"] == type_


def test_old_interviews_are_migrated_to_appointments(tmp_path):
    from sqlalchemy import create_engine, inspect, text

    from app.core.db import init_db

    engine = create_engine(f"sqlite:///{tmp_path / 'old.db'}")
    with engine.begin() as conn:
        conn.execute(text("CREATE TABLE companies (id INTEGER PRIMARY KEY, name VARCHAR, location VARCHAR)"))
        conn.execute(text("INSERT INTO companies VALUES (1, 'Acme', 'Berlin')"))
        conn.execute(text(
            "CREATE TABLE applications (id INTEGER PRIMARY KEY, company_id INTEGER, position VARCHAR, "
            "job_url VARCHAR, source VARCHAR, applied_on DATE, state VARCHAR DEFAULT 'applied')"
        ))
        conn.execute(text(
            "INSERT INTO applications VALUES (1, 1, 'Dev', NULL, 'linkedin', '2026-11-01', 'applied')"
        ))
        conn.execute(text(
            "CREATE TABLE interviews (id INTEGER PRIMARY KEY, application_id INTEGER, "
            "scheduled_at DATETIME, type VARCHAR(9), notes VARCHAR(2000))"
        ))
        for id_, type_ in enumerate(["phone", "video", "on_site", "technical", "hr"], start=1):
            conn.execute(
                text("INSERT INTO interviews VALUES (:id, 1, '2026-12-01 10:00:00', :type, 'n')"),
                {"id": id_, "type": type_},
            )
    init_db(engine)
    init_db(engine)  # idempotent
    assert "interviews" not in inspect(engine).get_table_names()
    with engine.connect() as conn:
        rows = conn.execute(text("SELECT id, type FROM appointments ORDER BY id")).all()
    assert rows == [
        (1, "phone_call"), (2, "interview"), (3, "interview"), (4, "interview"), (5, "interview")
    ]
    engine.dispose()
# &end[AppointmentType]


def _patch(client, app_id, appointment_id, body):
    return client.patch(f"/applications/{app_id}/appointments/{appointment_id}", json=body)


# &begin[AppointmentLocation]
def test_appointment_location_and_meeting_link(client):
    app_id = _create_application(client)
    data = _add(
        client, app_id, location="  Main St 1, Berlin  ", meeting_link="https://meet.example.com/abc"
    ).json()
    assert data["location"] == "Main St 1, Berlin"
    assert data["meeting_link"] == "https://meet.example.com/abc"
    res = _patch(client, app_id, data["id"], {"location": None, "meeting_link": "https://zoom.example.com/x"})
    assert res.json()["location"] is None
    assert res.json()["meeting_link"] == "https://zoom.example.com/x"


def test_appointment_location_optional_and_blank_is_null(client):
    app_id = _create_application(client)
    data = _add(client, app_id, location="   ").json()
    assert data["location"] is None
    assert data["meeting_link"] is None


@pytest.mark.parametrize("body", [{"meeting_link": "not a url"}, {"location": "x" * 501}])
def test_appointment_location_rejects_invalid_input(client, body):
    app_id = _create_application(client)
    assert _add(client, app_id, **body).status_code == 422
    appointment = _add(client, app_id).json()
    assert _patch(client, app_id, appointment["id"], body).status_code == 422
# &end[AppointmentLocation]


# &begin[AppointmentDuration]
def test_appointment_duration(client):
    app_id = _create_application(client)
    data = _add(client, app_id, duration_minutes=45).json()
    assert data["duration_minutes"] == 45
    assert _patch(client, app_id, data["id"], {"duration_minutes": 90}).json()["duration_minutes"] == 90
    assert _patch(client, app_id, data["id"], {"duration_minutes": None}).json()["duration_minutes"] is None
    assert _add(client, app_id).json()["duration_minutes"] is None


@pytest.mark.parametrize("minutes", [0, -10, 24 * 60 + 1, "long"])
def test_appointment_duration_rejects_invalid_input(client, minutes):
    app_id = _create_application(client)
    assert _add(client, app_id, duration_minutes=minutes).status_code == 422
# &end[AppointmentDuration]


# &begin[AppointmentOutcome]
def test_appointment_outcome_filled_in_afterwards(client):
    app_id = _create_application(client)
    data = _add(client, app_id, outcome="ignored on create").json()
    assert data["outcome"] is None
    res = _patch(client, app_id, data["id"], {"outcome": "  Went well, second round next week  "})
    assert res.status_code == 200
    assert res.json()["outcome"] == "Went well, second round next week"
    assert _patch(client, app_id, data["id"], {"outcome": "   "}).json()["outcome"] is None


def test_appointment_outcome_too_long(client):
    app_id = _create_application(client)
    data = _add(client, app_id).json()
    assert _patch(client, app_id, data["id"], {"outcome": "x" * 2001}).status_code == 422
# &end[AppointmentOutcome]


# &begin[UpcomingAppointments]
def test_upcoming_appointments_across_applications_sorted(client):
    a = _create_application(client)
    other = company_id(client, "Globex")  # &line[ApplicationCompany]
    b = client.post(
        "/applications",
        json={"company_id": other, "position": "Data Engineer", "source": "referral"},  # &line[ApplicationCompany]
    ).json()["id"]
    _add(client, a, scheduled_at="2020-01-01T09:00:00Z")  # past: excluded
    later = _add(client, a, scheduled_at="2099-03-01T09:00:00Z", type="assessment_center").json()
    sooner = _add(client, b, scheduled_at="2099-01-15T14:00:00Z", type="interview").json()
    res = client.get("/appointments/upcoming")
    assert res.status_code == 200
    data = res.json()
    assert [x["id"] for x in data] == [sooner["id"], later["id"]]
    assert data[0]["application_id"] == b
    assert data[0]["company_name"] == "Globex"
    assert data[0]["position"] == "Data Engineer"
    assert data[1]["company_name"] == "Acme"
    assert data[1]["type"] == "assessment_center"


def test_upcoming_appointments_empty(client):
    assert client.get("/appointments/upcoming").json() == []
# &end[UpcomingAppointments]
