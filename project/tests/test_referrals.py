from sqlalchemy import create_engine, inspect, text

from app.core.db import init_db
from tests.helpers import company_id


def _contact(client, name="Jane"):
    return client.post("/contacts", json={"name": name}).json()["id"]


def _create(client, **overrides):
    body = {"company_id": company_id(client), "position": "Backend Engineer", "source": "referral", **overrides}
    return client.post("/applications", json=body)


def test_application_without_referrer(client):
    data = _create(client).json()
    assert (data["referred_by_contact_id"], data["referred_by_name"]) == (None, None)


def test_application_shows_referrer(client):
    jane = _contact(client)
    res = _create(client, referred_by_contact_id=jane)
    assert res.status_code == 201
    assert (res.json()["referred_by_contact_id"], res.json()["referred_by_name"]) == (jane, "Jane")
    listed = client.get("/applications").json()[0]
    assert listed["referred_by_name"] == "Jane"


def test_referrer_rename_is_reflected(client):
    jane = _contact(client)
    app_id = _create(client, referred_by_contact_id=jane).json()["id"]
    client.patch(f"/contacts/{jane}", json={"name": "Jane Doe"})
    assert client.get(f"/applications/{app_id}").json()["referred_by_name"] == "Jane Doe"


def test_create_rejects_unknown_referrer(client):
    assert _create(client, referred_by_contact_id=999).status_code == 422
    assert client.get("/applications").json() == []


def test_referrer_requires_referral_source(client):
    jane = _contact(client)
    res = _create(client, source="linkedin", referred_by_contact_id=jane)
    assert res.status_code == 422
    assert "referral" in res.json()["detail"]


def test_update_sets_changes_and_clears_referrer(client):
    jane, bob = _contact(client, "Jane"), _contact(client, "Bob")
    app_id = _create(client).json()["id"]
    res = client.patch(f"/applications/{app_id}", json={"referred_by_contact_id": jane})
    assert res.json()["referred_by_name"] == "Jane"
    res = client.patch(f"/applications/{app_id}", json={"referred_by_contact_id": bob})
    assert res.json()["referred_by_name"] == "Bob"
    assert client.patch(f"/applications/{app_id}", json={"referred_by_contact_id": 999}).status_code == 422
    res = client.patch(f"/applications/{app_id}", json={"referred_by_contact_id": None})
    assert res.json()["referred_by_contact_id"] is None


def test_update_keeps_source_and_referrer_consistent(client):
    jane = _contact(client)
    app_id = _create(client, referred_by_contact_id=jane).json()["id"]
    # Changing the source away from referral while a referrer is set is refused...
    assert client.patch(f"/applications/{app_id}", json={"source": "linkedin"}).status_code == 422
    assert client.get(f"/applications/{app_id}").json()["source"] == "referral"
    # ...unless the referrer is cleared at the same time.
    res = client.patch(f"/applications/{app_id}", json={"source": "linkedin", "referred_by_contact_id": None})
    assert res.status_code == 200
    # Setting both at once on a non-referral application works.
    res = client.patch(f"/applications/{app_id}", json={"source": "referral", "referred_by_contact_id": jane})
    assert res.json()["referred_by_name"] == "Jane"
    # Other edits leave a valid referral alone.
    assert client.patch(f"/applications/{app_id}", json={"position": "SRE"}).status_code == 200


def test_list_contact_referrals(client):
    jane, bob = _contact(client, "Jane"), _contact(client, "Bob")
    old = _create(client, position="Old", applied_on="2026-01-01", referred_by_contact_id=jane).json()["id"]
    new = _create(client, position="New", applied_on="2026-06-01", referred_by_contact_id=jane).json()["id"]
    _create(client, position="Bob's", referred_by_contact_id=bob)
    _create(client, position="Unreferred")
    res = client.get(f"/contacts/{jane}/referrals")
    assert res.status_code == 200
    assert [a["id"] for a in res.json()] == [new, old]
    assert client.get(f"/contacts/{_contact(client, 'Nobody')}/referrals").json() == []
    assert client.get("/contacts/999/referrals").status_code == 404


def test_deleting_contact_unlinks_referrals(client):
    jane = _contact(client)
    app_id = _create(client, referred_by_contact_id=jane).json()["id"]
    assert client.delete(f"/contacts/{jane}").status_code == 204
    data = client.get(f"/applications/{app_id}").json()
    assert (data["referred_by_contact_id"], data["referred_by_name"]) == (None, None)
    assert data["source"] == "referral"


def test_init_db_adds_referrer_column_to_existing_applications(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'old.db'}")
    with engine.begin() as conn:
        conn.execute(text("CREATE TABLE companies (id INTEGER PRIMARY KEY, name VARCHAR(200), location VARCHAR(200))"))
        conn.execute(text(
            "CREATE TABLE applications (id INTEGER PRIMARY KEY, company_id INTEGER NOT NULL, "
            "position VARCHAR(200) NOT NULL, source VARCHAR(15) NOT NULL, applied_on DATE NOT NULL)"
        ))
        conn.execute(text("INSERT INTO companies (name, location) VALUES ('Acme', 'Berlin')"))
        conn.execute(text(
            "INSERT INTO applications (company_id, position, source, applied_on) "
            "VALUES (1, 'Dev', 'referral', '2026-01-01')"
        ))
    init_db(engine)
    assert "referred_by_contact_id" in {c["name"] for c in inspect(engine).get_columns("applications")}
    with engine.connect() as conn:
        assert conn.execute(text("SELECT referred_by_contact_id FROM applications")).scalar_one() is None
    engine.dispose()
