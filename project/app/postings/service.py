from datetime import date  # &line[ApplyToPosting]
from datetime import date, timedelta  # &line[UpcomingDeadlines]
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.companies.models import Company  # &line[PostingCompany]
from app.applications.models import Application, ApplicationSource  # &line[ApplyToPosting]
from app.postings.models import Posting
from app.postings.schemas import PostingCreate, PostingUpdate, check_salary_range


class InvalidSalaryRange(Exception):
    pass


def _normalize(data: dict[str, Any]) -> dict[str, Any]:
    # HttpUrl objects are stored as plain strings.
    if data.get("url") is not None:
        data["url"] = str(data["url"])
    return data


# &begin[PostingCompany]
class UnknownCompany(Exception):
    def __init__(self, company_id: int):
        self.company_id = company_id
        super().__init__(f"Company {company_id} does not exist.")


def _ensure_company_exists(db: Session, company_id: int) -> None:
    if db.get(Company, company_id) is None:
        raise UnknownCompany(company_id)
# &end[PostingCompany]


# &begin[CreatePosting]
def create_posting(db: Session, payload: PostingCreate) -> Posting:
    """Raises UnknownCompany for a bad company_id."""
    _ensure_company_exists(db, payload.company_id)  # &line[PostingCompany]
    posting = Posting(**_normalize(payload.model_dump()))
    db.add(posting)
    db.commit()
    db.refresh(posting)
    return posting
# &end[CreatePosting]


# &begin[ListPostings]
def list_postings(
    db: Session,
    applied: bool | None = None,  # &line[FilterPostingsByApplied]
    company_id: int | None = None,  # &line[FilterPostingsByCompany]
) -> list[Posting]:
    """Soonest deadline first; postings without a deadline come last, newest first."""
    stmt = select(Posting).order_by(
        Posting.deadline.is_(None), Posting.deadline, Posting.id.desc()
    )
    # &begin[FilterPostingsByApplied]
    if applied is not None:
        stmt = stmt.where(Posting.application.has() if applied else ~Posting.application.has())
    # &end[FilterPostingsByApplied]
    # &begin[FilterPostingsByCompany]
    if company_id is not None:
        stmt = stmt.where(Posting.company_id == company_id)
    # &end[FilterPostingsByCompany]
    return list(db.scalars(stmt))
# &end[ListPostings]


# &begin[UpcomingDeadlines]
def list_upcoming_deadlines(
    db: Session,
    today: date,
    days: int,
    company_id: int | None = None,  # &line[FilterPostingsByCompany]
) -> list[Posting]:
    """Postings whose deadline is between today and `days` days from now (inclusive),
    soonest first. Postings I already applied to are left out."""
    stmt = (
        select(Posting)
        .where(Posting.deadline >= today, Posting.deadline <= today + timedelta(days=days))
        .order_by(Posting.deadline, Posting.id)
    )
    stmt = stmt.where(~Posting.application.has())  # &line[ApplyToPosting]
    # &begin[FilterPostingsByCompany]
    if company_id is not None:
        stmt = stmt.where(Posting.company_id == company_id)
    # &end[FilterPostingsByCompany]
    return list(db.scalars(stmt))
# &end[UpcomingDeadlines]


# &begin[ViewPosting]
def get_posting(db: Session, posting_id: int) -> Posting | None:
    return db.get(Posting, posting_id)
# &end[ViewPosting]


# &begin[UpdatePosting]
def update_posting(db: Session, posting_id: int, payload: PostingUpdate) -> Posting | None:
    """None if the posting doesn't exist. Raises UnknownCompany for a bad company_id and
    InvalidSalaryRange if the resulting range would be inverted."""
    posting = db.get(Posting, posting_id)
    if posting is None:
        return None
    changes = _normalize(payload.model_dump(exclude_unset=True))
    # &begin[PostingCompany]
    if "company_id" in changes:
        _ensure_company_exists(db, changes["company_id"])
    # &end[PostingCompany]
    try:
        check_salary_range(
            changes.get("salary_min", posting.salary_min),
            changes.get("salary_max", posting.salary_max),
        )
    except ValueError as exc:
        raise InvalidSalaryRange(str(exc)) from exc
    for field, value in changes.items():
        setattr(posting, field, value)
    db.commit()
    db.refresh(posting)
    return posting
# &end[UpdatePosting]


# &begin[DeletePosting]
def delete_posting(db: Session, posting_id: int) -> bool:
    posting = db.get(Posting, posting_id)
    if posting is None:
        return False
    # &begin[ApplyToPosting]
    # The application outlives the posting; it just loses the link.
    if posting.application is not None:
        posting.application.posting_id = None
    # &end[ApplyToPosting]
    db.delete(posting)
    db.commit()
    return True
# &end[DeletePosting]


# &begin[ApplyToPosting]
class PostingAlreadyApplied(Exception):
    def __init__(self, application_id: int):
        self.application_id = application_id
        super().__init__(
            f"This posting was already applied to (application {application_id})."
        )


def apply_to_posting(db: Session, posting_id: int, applied_on: date) -> Application | None:
    """Create an application from the posting, copying company, position, link and source.
    None if the posting doesn't exist. Raises PostingAlreadyApplied if it has one already."""
    posting = db.get(Posting, posting_id)
    if posting is None:
        return None
    if posting.application is not None:
        raise PostingAlreadyApplied(posting.application.id)
    application = Application(
        posting_id=posting.id,
        company_id=posting.company_id,
        position=posting.position,
        job_url=posting.url,
        source=ApplicationSource(posting.source.value),
        applied_on=applied_on,
    )
    db.add(application)
    db.commit()
    db.refresh(application)
    return application
# &end[ApplyToPosting]
