from sqlalchemy import func, select
from sqlalchemy import update  # &line[ApplicationReferral]
from sqlalchemy import delete  # &line[AppointmentContacts]
from sqlalchemy.orm import Session

from app.companies.models import Company  # &line[ContactCompany]
from app.applications.models import Application  # &line[ApplicationReferral]
from app.appointments.models import appointment_contacts  # &line[AppointmentContacts]
from app.contacts.models import Contact
from app.contacts.schemas import ContactCreate, ContactUpdate


# &begin[ContactCompany]
class UnknownCompany(Exception):
    def __init__(self, company_id: int):
        self.company_id = company_id
        super().__init__(f"Company {company_id} does not exist.")


def _ensure_company_exists(db: Session, company_id: int | None) -> None:
    if company_id is not None and db.get(Company, company_id) is None:
        raise UnknownCompany(company_id)
# &end[ContactCompany]


# &begin[CreateContact]
def create_contact(db: Session, payload: ContactCreate) -> Contact:
    _ensure_company_exists(db, payload.company_id)  # &line[ContactCompany]
    contact = Contact(**payload.model_dump())
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return contact
# &end[CreateContact]


# &begin[ListContacts]
def list_contacts(db: Session) -> list[Contact]:
    stmt = select(Contact).order_by(func.lower(Contact.name), Contact.id)
    return list(db.scalars(stmt))
# &end[ListContacts]


# &begin[ViewContact]
def get_contact(db: Session, contact_id: int) -> Contact | None:
    return db.get(Contact, contact_id)
# &end[ViewContact]


# &begin[UpdateContact]
def update_contact(db: Session, contact_id: int, payload: ContactUpdate) -> Contact | None:
    """None if the contact doesn't exist. Raises UnknownCompany for a bad company_id."""
    contact = db.get(Contact, contact_id)
    if contact is None:
        return None
    changes = payload.model_dump(exclude_unset=True)
    # &begin[ContactCompany]
    if "company_id" in changes:
        _ensure_company_exists(db, changes["company_id"])
    # &end[ContactCompany]
    for field, value in changes.items():
        setattr(contact, field, value)
    db.commit()
    db.refresh(contact)
    return contact
# &end[UpdateContact]


# &begin[DeleteContact]
def delete_contact(db: Session, contact_id: int) -> bool:
    """False if the contact doesn't exist."""
    contact = db.get(Contact, contact_id)
    if contact is None:
        return False
    # Referrals and appointments outlive the contact; they just lose the link.
    # &begin[ApplicationReferral]
    db.execute(
        update(Application)
        .where(Application.referred_by_contact_id == contact_id)
        .values(referred_by_contact_id=None)
    )
    # &end[ApplicationReferral]
    db.execute(delete(appointment_contacts).where(appointment_contacts.c.contact_id == contact_id))  # &line[AppointmentContacts]
    db.delete(contact)
    db.commit()
    return True
# &end[DeleteContact]
