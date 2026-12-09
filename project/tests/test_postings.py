import pytest

from tests.helpers import company_id


def _create(client, **overrides):
    body = {
        "position": "Backend Developer",
        "company_id": company_id(client),
        "url": "https://jobs.example/123",
        "source": "linkedin",
        **overrides,
    }
    return client.post("/postings", json=body)


# &begin[CreatePosting]
def test_create_posting_minimal(client):
    res = _create(client)
    assert res.status_code == 201
    data = res.json()
    assert data["position"] == "Backend Developer"
    assert data["company_name"] == "Acme"  # &line[PostingCompany]
    assert data["url"] == "https://jobs.example/123"
    assert data["source"] == "linkedin"
    assert data["salary_min"] is None
    assert data["salary_max"] is None
    assert data["deadline"] is None
    assert data["notes"] is None


def test_create_posting_with_all_fields(client):
    res = _create(
        client,
        salary_min=50000,
        salary_max=65000,
        deadline="2027-01-15",
        notes="  Remote possible  ",
    )
    assert res.status_code == 201
    data = res.json()
    assert (data["salary_min"], data["salary_max"]) == (50000, 65000)
    assert data["deadline"] == "2027-01-15"
    assert data["notes"] == "Remote possible"


@pytest.mark.parametrize(
    "overrides",
    [
        {"position": " "},
        {"url": "not a url"},
        {"url": None},
        {"source": "newspaper"},
        {"salary_min": -1},
        {"salary_min": 70000, "salary_max": 60000},
        {"deadline": "soon"},
        {"notes": "x" * 2001},
    ],
)
def test_create_posting_rejects_invalid_input(client, overrides):
    assert _create(client, **overrides).status_code == 422


# &begin[PostingCompany]
def test_create_posting_requires_existing_company(client):
    assert _create(client, company_id=999).status_code == 422
# &end[PostingCompany]
# &end[CreatePosting]


# &begin[ListPostings]
def test_list_postings_sorted_by_deadline(client):
    _create(client, position="No deadline")
    _create(client, position="Later", deadline="2027-03-01")
    _create(client, position="Sooner", deadline="2027-01-01")
    res = client.get("/postings")
    assert res.status_code == 200
    assert [p["position"] for p in res.json()] == ["Sooner", "Later", "No deadline"]


def test_list_postings_empty(client):
    assert client.get("/postings").json() == []
# &end[ListPostings]


# &begin[ViewPosting]
def test_view_posting(client):
    posting_id = _create(client).json()["id"]
    assert client.get(f"/postings/{posting_id}").json()["position"] == "Backend Developer"
    assert client.get("/postings/999").status_code == 404
# &end[ViewPosting]


# &begin[UpdatePosting]
def test_update_posting_partial(client):
    posting_id = _create(client, notes="Initial").json()["id"]
    res = client.patch(f"/postings/{posting_id}", json={"deadline": "2027-02-01"})
    assert res.status_code == 200
    data = res.json()
    assert data["deadline"] == "2027-02-01"
    assert data["position"] == "Backend Developer"
    assert data["notes"] == "Initial"


def test_update_posting_can_clear_optional_fields(client):
    posting_id = _create(
        client, salary_min=1, salary_max=2, deadline="2027-01-01", notes="x"
    ).json()["id"]
    body = {"salary_min": None, "salary_max": None, "deadline": None, "notes": None}
    data = client.patch(f"/postings/{posting_id}", json=body).json()
    assert all(data[key] is None for key in body)


@pytest.mark.parametrize(
    "body", [{"position": None}, {"url": None}, {"source": None}, {"company_id": None}]
)
def test_update_posting_rejects_null_required_fields(client, body):
    posting_id = _create(client).json()["id"]
    assert client.patch(f"/postings/{posting_id}", json=body).status_code == 422


def test_update_posting_checks_salary_range_against_stored_values(client):
    posting_id = _create(client, salary_min=50000, salary_max=60000).json()["id"]
    assert client.patch(f"/postings/{posting_id}", json={"salary_min": 70000}).status_code == 422
    assert client.patch(f"/postings/{posting_id}", json={"salary_max": 40000}).status_code == 422
    res = client.patch(f"/postings/{posting_id}", json={"salary_min": 70000, "salary_max": 80000})
    assert res.status_code == 200


# &begin[PostingCompany]
def test_update_posting_company(client):
    posting_id = _create(client).json()["id"]
    other = company_id(client, "Globex")
    res = client.patch(f"/postings/{posting_id}", json={"company_id": other})
    assert res.json()["company_name"] == "Globex"
    assert client.patch(f"/postings/{posting_id}", json={"company_id": 999}).status_code == 422
# &end[PostingCompany]


def test_update_unknown_posting(client):
    assert client.patch("/postings/999", json={"notes": "x"}).status_code == 404
# &end[UpdatePosting]


# &begin[DeletePosting]
def test_delete_posting(client):
    posting_id = _create(client).json()["id"]
    assert client.delete(f"/postings/{posting_id}").status_code == 204
    assert client.get(f"/postings/{posting_id}").status_code == 404
    assert client.delete(f"/postings/{posting_id}").status_code == 404
# &end[DeletePosting]


# &begin[PostingCompany]
def test_company_with_postings_cannot_be_deleted(client):
    posting_id = _create(client).json()["id"]
    acme = company_id(client)
    assert client.delete(f"/companies/{acme}").status_code == 409
    client.delete(f"/postings/{posting_id}")
    assert client.delete(f"/companies/{acme}").status_code == 204
# &end[PostingCompany]
