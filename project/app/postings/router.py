from datetime import date  # &line[UpcomingDeadlines]

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi import Query  # &line[ListPostings]
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.postings import service
from app.postings.schemas import PostingCreate, PostingRead, PostingUpdate
from app.postings.service import InvalidSalaryRange  # &line[UpdatePosting]
from app.postings.service import UnknownCompany  # &line[PostingCompany]
# &begin[ApplyToPosting]
from app.applications.schemas import ApplicationRead
from app.postings.schemas import ApplyToPosting
from app.postings.service import PostingAlreadyApplied
# &end[ApplyToPosting]

router = APIRouter(prefix="/postings", tags=["postings"])


def _not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Posting not found")


# &begin[PostingCompany]
def _unknown_company(exc: UnknownCompany) -> HTTPException:
    return HTTPException(status_code=422, detail=str(exc))
# &end[PostingCompany]


# &begin[CreatePosting]
@router.post("", response_model=PostingRead, status_code=status.HTTP_201_CREATED)
def create_posting(payload: PostingCreate, db: Session = Depends(get_db)):
    # &begin[PostingCompany]
    try:
        return service.create_posting(db, payload)
    except UnknownCompany as exc:
        raise _unknown_company(exc) from exc
    # &end[PostingCompany]
# &end[CreatePosting]


# &begin[ListPostings]
@router.get("", response_model=list[PostingRead])
def list_postings(
    # &begin[FilterPostingsByApplied]
    applied: bool | None = Query(
        default=None, description="false: only postings I haven't applied to yet; true: only applied ones."
    ),
    # &end[FilterPostingsByApplied]
    # &begin[FilterPostingsByCompany]
    company_id: int | None = Query(default=None, description="Only postings of this company."),
    # &end[FilterPostingsByCompany]
    db: Session = Depends(get_db),
):
    return service.list_postings(
        db,
        applied=applied,  # &line[FilterPostingsByApplied]
        company_id=company_id,  # &line[FilterPostingsByCompany]
    )
# &end[ListPostings]


# &begin[UpcomingDeadlines]
# Declared before /{posting_id} so "upcoming-deadlines" isn't taken for an id.
@router.get("/upcoming-deadlines", response_model=list[PostingRead])
def list_upcoming_deadlines(
    days: int = Query(default=14, ge=0, le=365, description="How many days ahead to look."),
    # &begin[FilterPostingsByCompany]
    company_id: int | None = Query(default=None, description="Only postings of this company."),
    # &end[FilterPostingsByCompany]
    db: Session = Depends(get_db),
):
    return service.list_upcoming_deadlines(
        db, today=date.today(), days=days,
        company_id=company_id,  # &line[FilterPostingsByCompany]
    )
# &end[UpcomingDeadlines]


# &begin[ViewPosting]
@router.get("/{posting_id}", response_model=PostingRead)
def get_posting(posting_id: int, db: Session = Depends(get_db)):
    posting = service.get_posting(db, posting_id)
    if posting is None:
        raise _not_found()
    return posting
# &end[ViewPosting]


# &begin[UpdatePosting]
@router.patch("/{posting_id}", response_model=PostingRead)
def update_posting(posting_id: int, payload: PostingUpdate, db: Session = Depends(get_db)):
    try:
        posting = service.update_posting(db, posting_id, payload)
    except UnknownCompany as exc:  # &line[PostingCompany]
        raise _unknown_company(exc) from exc  # &line[PostingCompany]
    except InvalidSalaryRange as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if posting is None:
        raise _not_found()
    return posting
# &end[UpdatePosting]


# &begin[DeletePosting]
@router.delete("/{posting_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_posting(posting_id: int, db: Session = Depends(get_db)):
    if not service.delete_posting(db, posting_id):
        raise _not_found()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
# &end[DeletePosting]


# &begin[ApplyToPosting]
@router.post(
    "/{posting_id}/apply", response_model=ApplicationRead, status_code=status.HTTP_201_CREATED
)
def apply_to_posting(
    posting_id: int, payload: ApplyToPosting | None = None, db: Session = Depends(get_db)
):
    payload = payload or ApplyToPosting()
    try:
        application = service.apply_to_posting(db, posting_id, payload.applied_on)
    except PostingAlreadyApplied as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    if application is None:
        raise _not_found()
    return application
# &end[ApplyToPosting]
