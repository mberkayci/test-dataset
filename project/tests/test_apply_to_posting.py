from datetime import date

from tests.helpers import company_id


def _posting(client, **overrides):
    body = {
        "position": "Backend Developer",
        "company_id": company_id(client),
        "url": "https://jobs.example/123",
        "source": "job_board",
        "salary_min": 50000,
        "deadline": "2027-01-15",
        **overrides,
    }
    return client.post("/postings", json=body).json()["id"]


def test_apply_copies_posting_fields(client):
    posting_id = _posting(client)
    res = client.post(f"/postings/{posting_id}/apply")
    assert res.status_code == 201
    data = res.json()
    assert data["posting_id"] == posting_id
    assert data["company_id"] == company_id(client)
    assert data["company_name"] == "Acme"
    assert data["position"] == "Backend Developer"
    assert data["job_url"] == "https://jobs.example/123"
    assert data["source"] == "job_board"
    assert data["applied_on"] == date.today().isoformat()
    assert data["state"] == "applied"
    # The application is a regular one and shows the link everywhere.
    assert client.get(f"/applications/{data['id']}").json()["posting_id"] == posting_id
    assert client.get("/applications").json()[0]["posting_id"] == posting_id


def test_apply_with_custom_date(client):
    posting_id = _posting(client)
    res = client.post(f"/postings/{posting_id}/apply", json={"applied_on": "2026-12-01"})
    assert res.json()["applied_on"] == "2026-12-01"
    assert client.post(f"/postings/{_posting(client)}/apply", json={"applied_on": "x"}).status_code == 422


def test_posting_shows_its_application(client):
    posting_id = _posting(client)
    assert client.get(f"/postings/{posting_id}").json()["application_id"] is None
    app_id = client.post(f"/postings/{posting_id}/apply").json()["id"]
    assert client.get(f"/postings/{posting_id}").json()["application_id"] == app_id
    assert client.get("/postings").json()[0]["application_id"] == app_id


def test_posting_can_only_be_applied_to_once(client):
    posting_id = _posting(client)
    client.post(f"/postings/{posting_id}/apply")
    res = client.post(f"/postings/{posting_id}/apply")
    assert res.status_code == 409
    assert len(client.get("/applications").json()) == 1


def test_apply_to_unknown_posting(client):
    assert client.post("/postings/999/apply").status_code == 404


def test_application_is_independent_of_later_posting_edits(client):
    posting_id = _posting(client)
    app_id = client.post(f"/postings/{posting_id}/apply").json()["id"]
    client.patch(f"/postings/{posting_id}", json={"position": "Changed"})
    assert client.get(f"/applications/{app_id}").json()["position"] == "Backend Developer"


def test_deleting_posting_keeps_application(client):
    posting_id = _posting(client)
    app_id = client.post(f"/postings/{posting_id}/apply").json()["id"]
    assert client.delete(f"/postings/{posting_id}").status_code == 204
    data = client.get(f"/applications/{app_id}").json()
    assert data["posting_id"] is None
    assert data["position"] == "Backend Developer"


def test_deleting_application_allows_applying_again(client):
    posting_id = _posting(client)
    app_id = client.post(f"/postings/{posting_id}/apply").json()["id"]
    client.delete(f"/applications/{app_id}")
    assert client.get(f"/postings/{posting_id}").json()["application_id"] is None
    assert client.post(f"/postings/{posting_id}/apply").status_code == 201


def test_applications_without_posting(client):
    res = client.post(
        "/applications",
        json={"company_id": company_id(client), "position": "Dev", "source": "other"},
    )
    assert res.json()["posting_id"] is None
