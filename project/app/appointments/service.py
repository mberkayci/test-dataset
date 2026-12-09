from datetime import datetime  # &line[UpcomingAppointments]

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.orm import joinedload  # &line[UpcomingAppointments]

from app.applications.models import Application
from app.applications.states import ApplicationState  # &line[AddAppointment]
from app.appointments.models import Appointment
from app.appointments.schemas import AppointmentCreate, AppointmentUpdate
from app.contacts.models import Contact  # &line[AppointmentContacts]


# &begin[AppointmentLocation]
def _plain_link(data: dict) -> dict:
    # HttpUrl objects can't be stored directly; keep the link as text.
    if data.get("meeting_link") is not None:
        data["meeting_link"] = str(data["meeting_link"])
    return data
# &end[AppointmentLocation]


# &begin[AppointmentContacts]
class UnknownContacts(Exception):
    def __init__(self, contact_ids: list[int]):
        self.contact_ids = contact_ids
        super().__init__(f"Contact(s) {', '.join(map(str, contact_ids))} do not exist.")


def _resolve_contacts(db: Session, contact_ids: list[int]) -> list[Contact]:
    """The contacts with these ids (duplicates ignored). Raises UnknownContacts."""
    wanted = set(contact_ids)
    found = list(db.scalars(select(Contact).where(Contact.id.in_(wanted)))) if wanted else []
    missing = sorted(wanted - {c.id for c in found})
    if missing:
        raise UnknownContacts(missing)
    return found
# &end[AppointmentContacts]


def _get_owned(db: Session, application_id: int, appointment_id: int) -> Appointment | None:
    """The appointment, but only if it belongs to the given application."""
    appointment = db.get(Appointment, appointment_id)
    if appointment is None or appointment.application_id != application_id:
        return None
    return appointment


# &begin[AddAppointment]
# Adding an appointment never changes the application's state; closed applications take no appointments.
_NO_APPOINTMENTS_IN = frozenset({ApplicationState.REJECTED, ApplicationState.WITHDRAWN})


class AppointmentNotAllowed(Exception):
    def __init__(self, state: ApplicationState):
        self.state = state
        super().__init__(f"Cannot schedule an appointment for an application in state '{state}'.")
# &end[AddAppointment]


# &begin[AddAppointment]
def add_appointment(
    db: Session, application_id: int, payload: AppointmentCreate
) -> Appointment | None:
    """None if the application doesn't exist."""
    application = db.get(Application, application_id)
    if application is None:
        return None
    if application.state in _NO_APPOINTMENTS_IN:
        raise AppointmentNotAllowed(application.state)
    data = payload.model_dump()
    data = _plain_link(data)  # &line[AppointmentLocation]
    data["contacts"] = _resolve_contacts(db, data.pop("contact_ids"))  # &line[AppointmentContacts]
    appointment = Appointment(application_id=application_id, **data)
    db.add(appointment)
    db.commit()
    db.refresh(appointment)
    return appointment
# &end[AddAppointment]


# &begin[ListAppointments]
def list_appointments(db: Session, application_id: int) -> list[Appointment] | None:
    """All appointments of an application, earliest first; None if it doesn't exist."""
    if db.get(Application, application_id) is None:
        return None
    stmt = (
        select(Appointment)
        .where(Appointment.application_id == application_id)
        .order_by(Appointment.scheduled_at, Appointment.id)
    )
    return list(db.scalars(stmt))
# &end[ListAppointments]


# &begin[UpdateAppointment]
def update_appointment(
    db: Session, application_id: int, appointment_id: int, payload: AppointmentUpdate
) -> Appointment | None:
    appointment = _get_owned(db, application_id, appointment_id)
    if appointment is None:
        return None
    data = payload.model_dump(exclude_unset=True)
    data = _plain_link(data)  # &line[AppointmentLocation]
    # &begin[AppointmentContacts]
    if "contact_ids" in data:
        data["contacts"] = _resolve_contacts(db, data.pop("contact_ids"))
    # &end[AppointmentContacts]
    for field, value in data.items():
        setattr(appointment, field, value)
    db.commit()
    db.refresh(appointment)
    return appointment
# &end[UpdateAppointment]


# &begin[DeleteAppointment]
def delete_appointment(db: Session, application_id: int, appointment_id: int) -> bool:
    appointment = _get_owned(db, application_id, appointment_id)
    if appointment is None:
        return False
    db.delete(appointment)
    db.commit()
    return True
# &end[DeleteAppointment]


# &begin[UpcomingAppointments]
def list_upcoming_appointments(db: Session, now: datetime) -> list[Appointment]:
    """Appointments of all applications starting at or after `now` (UTC), earliest first."""
    stmt = (
        select(Appointment)
        .where(Appointment.scheduled_at >= now)
        .options(joinedload(Appointment.application))
        .order_by(Appointment.scheduled_at, Appointment.id)
    )
    return list(db.scalars(stmt))
# &end[UpcomingAppointments]
