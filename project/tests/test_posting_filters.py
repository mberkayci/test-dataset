from datetime import date, timedelta

import pytest

from tests.helpers import company_id


def _in(days: int) -> str:
    return (date.today() + timedelta(days=days)).isoformat()


def _posting(client, position, company="Acme", **overrides):
    body = {
        "position": position,
        "company_id": company_id(client, company),
        "url": "https://jobs.example/1",
        "source": "linkedin",
        **overrides,
    }
    return client.post("/postings", json=body).json()["id"]


def _positions(res):
    assert res.status_code == 200
    return [p["position"] for p in res.json()]


# &begin[FilterPostingsByApplied]
def test_filter_postings_by_applied(client):
    applied = _posting(client, "Applied")
    _posting(client, "Open")
    client.post(f"/postings/{applied}/apply")
    assert _positions(client.get("/postings?applied=false")) == ["Open"]
    assert _positions(client.get("/postings?applied=true")) == ["Applied"]
    assert sorted(_positions(client.get("/postings"))) == ["Applied", "Open"]
# &end[FilterPostingsByApplied]


# &begin[FilterPostingsByCompany]
def test_filter_postings_by_company(client):
    _posting(client, "Acme job")
    _posting(client, "Globex job", company="Globex")
    globex = company_id(client, "Globex")
    assert _positions(client.get(f"/postings?company_id={globex}")) == ["Globex job"]
    assert client.get("/postings?company_id=999").json() == []


def test_combined_filters(client):
    applied = _posting(client, "Acme applied")
    client.post(f"/postings/{applied}/apply")
    _posting(client, "Acme open")
    _posting(client, "Globex open", company="Globex")
    acme = company_id(client)
    assert _positions(client.get(f"/postings?applied=false&company_id={acme}")) == ["Acme open"]
# &end[FilterPostingsByCompany]


# &begin[UpcomingDeadlines]
def test_upcoming_deadlines_soonest_first(client):
    _posting(client, "In 10 days", deadline=_in(10))
    _posting(client, "Today", deadline=_in(0))
    _posting(client, "In 3 days", deadline=_in(3))
    _posting(client, "Expired", deadline=_in(-1))
    _posting(client, "Too far", deadline=_in(30))
    _posting(client, "No deadline")
    res = client.get("/postings/upcoming-deadlines")
    assert _positions(res) == ["Today", "In 3 days", "In 10 days"]


def test_upcoming_deadlines_custom_window(client):
    _posting(client, "In 3 days", deadline=_in(3))
    _posting(client, "In 30 days", deadline=_in(30))
    assert _positions(client.get("/postings/upcoming-deadlines?days=3")) == ["In 3 days"]
    assert len(client.get("/postings/upcoming-deadlines?days=30").json()) == 2


@pytest.mark.parametrize("days", [-1, 366, "soon"])
def test_upcoming_deadlines_rejects_invalid_window(client, days):
    assert client.get(f"/postings/upcoming-deadlines?days={days}").status_code == 422


def test_upcoming_deadlines_skip_applied_postings(client):
    applied = _posting(client, "Applied", deadline=_in(2))
    _posting(client, "Open", deadline=_in(5))
    client.post(f"/postings/{applied}/apply")
    assert _positions(client.get("/postings/upcoming-deadlines")) == ["Open"]


# &begin[FilterPostingsByCompany]
def test_upcoming_deadlines_for_one_company(client):
    _posting(client, "Acme", deadline=_in(2))
    _posting(client, "Globex", company="Globex", deadline=_in(1))
    globex = company_id(client, "Globex")
    assert _positions(client.get(f"/postings/upcoming-deadlines?company_id={globex}")) == ["Globex"]
# &end[FilterPostingsByCompany]
# &end[UpcomingDeadlines]


def test_view_posting_route_still_works(client):
    posting_id = _posting(client, "Job")
    assert client.get(f"/postings/{posting_id}").status_code == 200
