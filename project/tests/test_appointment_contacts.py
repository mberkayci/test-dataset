from tests.helpers import company_id


def _application(client):
    body = {"company_id": company_id(client), "position": "Backend Engineer", "source": "linkedin"}
    return client.post("/applications", json=body).json()["id"]


def _contact(client, name, role=None):
    return client.post("/contacts", json={"name": name, "role": role}).json()["id"]


def _add(client, app_id, **overrides):
    body = {"scheduled_at": "2026-12-01T10:00:00Z", "type": "interview", **overrides}
    return client.post(f"/applications/{app_id}/appointments", json=body)


def test_appointment_without_contacts(client):
    assert _add(client, _application(client)).json()["contacts"] == []


def test_add_appointment_with_contacts(client):
    app_id = _application(client)
    zoe = _contact(client, "zoe", "Hiring manager")
    bob = _contact(client, "Bob", "Recruiter")
    res = _add(client, app_id, contact_ids=[zoe, bob, zoe])
    assert res.status_code == 201
    assert res.json()["contacts"] == [
        {"id": bob, "name": "Bob", "role": "Recruiter"},
        {"id": zoe, "name": "zoe", "role": "Hiring manager"},
    ]
    listed = client.get(f"/applications/{app_id}/appointments").json()[0]
    assert [c["name"] for c in listed["contacts"]] == ["Bob", "zoe"]


def test_add_appointment_rejects_unknown_contacts(client):
    app_id = _application(client)
    bob = _contact(client, "Bob")
    res = _add(client, app_id, contact_ids=[bob, 998, 999])
    assert res.status_code == 422
    assert "998, 999" in res.json()["detail"]
    assert client.get(f"/applications/{app_id}/appointments").json() == []


def test_update_replaces_and_clears_contacts(client):
    app_id = _application(client)
    bob, jane = _contact(client, "Bob"), _contact(client, "Jane")
    appt = _add(client, app_id, contact_ids=[bob]).json()["id"]
    url = f"/applications/{app_id}/appointments/{appt}"
    assert [c["id"] for c in client.patch(url, json={"contact_ids": [jane, bob]}).json()["contacts"]] == [bob, jane]
    # Other edits leave the contacts alone.
    assert len(client.patch(url, json={"notes": "Went well"}).json()["contacts"]) == 2
    assert client.patch(url, json={"contact_ids": [999]}).status_code == 422
    assert len(client.get(f"/applications/{app_id}/appointments").json()[0]["contacts"]) == 2
    assert client.patch(url, json={"contact_ids": None}).status_code == 422
    assert client.patch(url, json={"contact_ids": []}).json()["contacts"] == []


def test_same_contact_at_several_appointments(client):
    app_id = _application(client)
    bob = _contact(client, "Bob")
    _add(client, app_id, contact_ids=[bob])
    _add(client, app_id, scheduled_at="2026-12-02T10:00:00Z", contact_ids=[bob])
    appointments = client.get(f"/applications/{app_id}/appointments").json()
    assert all(a["contacts"][0]["id"] == bob for a in appointments)


def test_upcoming_appointments_show_contacts(client):
    app_id = _application(client)
    bob = _contact(client, "Bob")
    _add(client, app_id, scheduled_at="2099-01-01T10:00:00Z", contact_ids=[bob])
    upcoming = client.get("/appointments/upcoming").json()
    assert upcoming[0]["contacts"][0]["name"] == "Bob"


def test_deleting_contact_removes_it_from_appointments(client):
    app_id = _application(client)
    bob, jane = _contact(client, "Bob"), _contact(client, "Jane")
    _add(client, app_id, contact_ids=[bob, jane])
    assert client.delete(f"/contacts/{bob}").status_code == 204
    contacts = client.get(f"/applications/{app_id}/appointments").json()[0]["contacts"]
    assert [c["name"] for c in contacts] == ["Jane"]


def test_deleting_appointment_or_application_keeps_contacts(client):
    app_id = _application(client)
    bob = _contact(client, "Bob")
    appt = _add(client, app_id, contact_ids=[bob]).json()["id"]
    _add(client, app_id, contact_ids=[bob])
    assert client.delete(f"/applications/{app_id}/appointments/{appt}").status_code == 204
    assert client.delete(f"/applications/{app_id}").status_code == 204
    assert client.get(f"/contacts/{bob}").status_code == 200
