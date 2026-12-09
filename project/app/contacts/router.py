from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.contacts import service
from app.contacts.schemas import ContactCreate, ContactRead, ContactUpdate
from app.contacts.service import UnknownCompany  # &line[ContactCompany]
from app.core.db import get_db
# &begin[ApplicationReferral]
from app.applications import service as application_service
from app.applications.schemas import ApplicationRead
# &end[ApplicationReferral]

router = APIRouter(prefix="/contacts", tags=["contacts"])


def _not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Contact not found")


# &begin[ContactCompany]
def _unknown_company(exc: UnknownCompany) -> HTTPException:
    return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc))
# &end[ContactCompany]


# &begin[CreateContact]
@router.post("", response_model=ContactRead, status_code=status.HTTP_201_CREATED)
def create_contact(payload: ContactCreate, db: Session = Depends(get_db)):
    # &begin[ContactCompany]
    try:
        return service.create_contact(db, payload)
    except UnknownCompany as exc:
        raise _unknown_company(exc) from exc
    # &end[ContactCompany]
# &end[CreateContact]


# &begin[ListContacts]
@router.get("", response_model=list[ContactRead])
def list_contacts(db: Session = Depends(get_db)):
    return service.list_contacts(db)
# &end[ListContacts]


# &begin[ViewContact]
@router.get("/{contact_id}", response_model=ContactRead)
def get_contact(contact_id: int, db: Session = Depends(get_db)):
    contact = service.get_contact(db, contact_id)
    if contact is None:
        raise _not_found()
    return contact
# &end[ViewContact]


# &begin[UpdateContact]
@router.patch("/{contact_id}", response_model=ContactRead)
def update_contact(contact_id: int, payload: ContactUpdate, db: Session = Depends(get_db)):
    # &begin[ContactCompany]
    try:
        contact = service.update_contact(db, contact_id, payload)
    except UnknownCompany as exc:
        raise _unknown_company(exc) from exc
    # &end[ContactCompany]
    if contact is None:
        raise _not_found()
    return contact
# &end[UpdateContact]


# &begin[DeleteContact]
@router.delete("/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_contact(contact_id: int, db: Session = Depends(get_db)):
    if not service.delete_contact(db, contact_id):
        raise _not_found()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
# &end[DeleteContact]


# &begin[ApplicationReferral]
@router.get("/{contact_id}/referrals", response_model=list[ApplicationRead])
def list_referrals(contact_id: int, db: Session = Depends(get_db)):
    applications = application_service.list_referrals(db, contact_id)
    if applications is None:
        raise _not_found()
    return applications
# &end[ApplicationReferral]
