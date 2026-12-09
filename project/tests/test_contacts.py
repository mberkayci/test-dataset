import pytest


def _create(client, **overrides):
    body = {"name": "Jane Doe", **overrides}
    return client.post("/contacts", json=body)


# &begin[CreateContact]
def test_create_contact_minimal(client):
    res = _create(client)
    assert res.status_code == 201
    data = res.json()
    assert data["name"] == "Jane Doe"
    assert data["role"] is None
    assert data["email"] is None
    assert data["phone"] is None
    assert data["notes"] is None


def test_create_contact_with_all_fields(client):
    res = _create(
        client,
        role=" Recruiter ",
        email=" Jane.Doe@Acme.Example ",
        phone="+49 (30) 123-456",
        notes="  Referred me to the platform team  ",
    )
    assert res.status_code == 201
    data = res.json()
    assert data["role"] == "Recruiter"
    assert data["email"] == "jane.doe@acme.example"
    assert data["phone"] == "+49 (30) 123-456"
    assert data["notes"] == "Referred me to the platform team"


@pytest.mark.parametrize(
    "overrides",
    [
        {"name": "  "},
        {"name": None},
        {"email": "not-an-email"},
        {"email": "a@b"},
        {"phone": "call me"},
        {"notes": "x" * 2001},
    ],
)
def test_create_contact_rejects_invalid_input(client, overrides):
    assert _create(client, **overrides).status_code == 422


def test_create_contact_requires_name(client):
    assert client.post("/contacts", json={"role": "Recruiter"}).status_code == 422
# &end[CreateContact]


# &begin[ListContacts]
def test_list_contacts_sorted_by_name(client):
    for name in ["zoe", "Bob", "alice"]:
        _create(client, name=name)
    res = client.get("/contacts")
    assert res.status_code == 200
    assert [c["name"] for c in res.json()] == ["alice", "Bob", "zoe"]


def test_list_contacts_empty(client):
    assert client.get("/contacts").json() == []
# &end[ListContacts]


# &begin[ViewContact]
def test_view_contact(client):
    contact_id = _create(client, role="Hiring manager").json()["id"]
    res = client.get(f"/contacts/{contact_id}")
    assert res.status_code == 200
    assert res.json()["role"] == "Hiring manager"
    assert client.get("/contacts/999").status_code == 404
# &end[ViewContact]


# &begin[UpdateContact]
def test_update_contact_partial(client):
    contact_id = _create(client, role="Recruiter", notes="Initial").json()["id"]
    res = client.patch(f"/contacts/{contact_id}", json={"email": "jane@acme.example"})
    assert res.status_code == 200
    data = res.json()
    assert data["email"] == "jane@acme.example"
    assert data["role"] == "Recruiter"
    assert data["notes"] == "Initial"


def test_update_contact_can_clear_optional_fields(client):
    contact_id = _create(
        client, role="Recruiter", email="j@a.example", phone="123456", notes="n"
    ).json()["id"]
    body = {"role": None, "email": None, "phone": None, "notes": None}
    data = client.patch(f"/contacts/{contact_id}", json=body).json()
    assert all(data[field] is None for field in body)


@pytest.mark.parametrize("body", [{"name": None}, {"name": " "}, {"email": "x"}, {"phone": "abc"}])
def test_update_contact_rejects_invalid_input(client, body):
    contact_id = _create(client).json()["id"]
    assert client.patch(f"/contacts/{contact_id}", json=body).status_code == 422


def test_update_unknown_contact(client):
    assert client.patch("/contacts/999", json={"role": "Recruiter"}).status_code == 404
# &end[UpdateContact]


# &begin[DeleteContact]
def test_delete_contact(client):
    contact_id = _create(client).json()["id"]
    assert client.delete(f"/contacts/{contact_id}").status_code == 204
    assert client.get(f"/contacts/{contact_id}").status_code == 404
    assert client.delete(f"/contacts/{contact_id}").status_code == 404
# &end[DeleteContact]


# &begin[ContactCompany]
def _company(client, name="Acme"):
    return client.post("/companies", json={"name": name, "location": "Berlin"}).json()["id"]


def test_contact_without_company(client):
    data = _create(client).json()
    assert (data["company_id"], data["company_name"]) == (None, None)


def test_contact_shows_company(client):
    acme = _company(client)
    data = _create(client, company_id=acme).json()
    assert (data["company_id"], data["company_name"]) == (acme, "Acme")
    assert "company" not in data
    listed = client.get("/contacts").json()[0]
    assert (listed["company_id"], listed["company_name"]) == (acme, "Acme")


def test_company_rename_is_reflected_in_contact(client):
    acme = _company(client)
    contact_id = _create(client, company_id=acme).json()["id"]
    client.patch(f"/companies/{acme}", json={"name": "Acme Corp"})
    assert client.get(f"/contacts/{contact_id}").json()["company_name"] == "Acme Corp"


def test_create_contact_rejects_unknown_company(client):
    assert _create(client, company_id=999).status_code == 422
    assert client.get("/contacts").json() == []


def test_update_contact_moves_and_unlinks_company(client):
    acme, globex = _company(client, "Acme"), _company(client, "Globex")
    contact_id = _create(client, company_id=acme).json()["id"]
    res = client.patch(f"/contacts/{contact_id}", json={"company_id": globex})
    assert (res.json()["company_id"], res.json()["company_name"]) == (globex, "Globex")
    assert client.patch(f"/contacts/{contact_id}", json={"company_id": 999}).status_code == 422
    assert client.get(f"/contacts/{contact_id}").json()["company_id"] == globex
    res = client.patch(f"/contacts/{contact_id}", json={"company_id": None})
    assert (res.json()["company_id"], res.json()["company_name"]) == (None, None)


def test_view_company_lists_its_contacts(client):
    acme, globex = _company(client, "Acme"), _company(client, "Globex")
    _create(client, name="zoe", role="Recruiter", company_id=acme)
    _create(client, name="Bob", email="bob@acme.example", company_id=acme)
    _create(client, name="Other", company_id=globex)
    _create(client, name="Loner")
    contacts = client.get(f"/companies/{acme}").json()["contacts"]
    assert [c["name"] for c in contacts] == ["Bob", "zoe"]
    assert contacts[0] == {
        "id": contacts[0]["id"], "name": "Bob", "role": None,
        "email": "bob@acme.example", "phone": None,
    }
    empty = _company(client, "Initech")
    assert client.get(f"/companies/{empty}").json()["contacts"] == []


def test_deleting_company_unlinks_its_contacts(client):
    acme = _company(client)
    contact_id = _create(client, company_id=acme).json()["id"]
    assert client.delete(f"/companies/{acme}").status_code == 204
    data = client.get(f"/contacts/{contact_id}").json()
    assert (data["company_id"], data["company_name"]) == (None, None)


def test_init_db_adds_company_column_to_existing_contacts(tmp_path):
    from sqlalchemy import create_engine, inspect, text

    from app.core.db import init_db

    engine = create_engine(f"sqlite:///{tmp_path / 'old.db'}")
    with engine.begin() as conn:
        conn.execute(text(
            "CREATE TABLE contacts (id INTEGER PRIMARY KEY, name VARCHAR(200) NOT NULL, "
            "role VARCHAR(200), email VARCHAR(320), phone VARCHAR(50), notes VARCHAR(2000))"
        ))
        conn.execute(text("INSERT INTO contacts (name) VALUES ('Jane')"))
    init_db(engine)
    assert "company_id" in {c["name"] for c in inspect(engine).get_columns("contacts")}
    with engine.connect() as conn:
        assert conn.execute(text("SELECT company_id FROM contacts")).scalar_one() is None
    engine.dispose()
# &end[ContactCompany]
