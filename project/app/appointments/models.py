from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, Enum, ForeignKey, String
from sqlalchemy import Integer  # &line[AppointmentDuration]
from sqlalchemy.orm import Mapped, mapped_column, relationship

from sqlalchemy import Column, Table, func  # &line[AppointmentContacts]

from app.contacts.models import Contact  # &line[AppointmentContacts]
from app.core.db import Base
from app.appointments import migrations  # noqa: F401  &line[Appointments]


# &begin[AppointmentType]
class AppointmentType(StrEnum):
    INTERVIEW = "interview"
    PHONE_CALL = "phone_call"
    ASSESSMENT_CENTER = "assessment_center"
# &end[AppointmentType]


# &begin[AppointmentContacts]
appointment_contacts = Table(
    "appointment_contacts",
    Base.metadata,
    Column("appointment_id", ForeignKey("appointments.id", ondelete="CASCADE"), primary_key=True),
    Column("contact_id", ForeignKey("contacts.id", ondelete="CASCADE"), primary_key=True, index=True),
)
# &end[AppointmentContacts]


class Appointment(Base):
    __tablename__ = "appointments"

    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), index=True
    )
    # Always stored in UTC (SQLite drops the offset, so it is re-attached on read).
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    # &begin[AppointmentType]
    type: Mapped[AppointmentType] = mapped_column(
        Enum(
            AppointmentType,
            name="appointment_type",
            values_callable=lambda e: [member.value for member in e],
            validate_strings=True,
        )
    )
    # &end[AppointmentType]
    # &begin[AppointmentDuration]
    # Length in minutes; None when unknown.
    duration_minutes: Mapped[int | None] = mapped_column(Integer, default=None)
    # &end[AppointmentDuration]
    # &begin[AppointmentLocation]
    # A physical address, a meeting link, or both (e.g. a hybrid assessment center).
    location: Mapped[str | None] = mapped_column(String(500), default=None)
    meeting_link: Mapped[str | None] = mapped_column(String(2048), default=None)
    # &end[AppointmentLocation]
    notes: Mapped[str | None] = mapped_column(String(2000), default=None)
    outcome: Mapped[str | None] = mapped_column(String(2000), default=None)  # &line[AppointmentOutcome]

    application: Mapped["Application"] = relationship(back_populates="appointments")  # noqa: F821
    # &begin[AppointmentContacts]
    # The people I met there.
    contacts: Mapped[list[Contact]] = relationship(
        secondary=appointment_contacts,
        lazy="selectin",
        order_by=(func.lower(Contact.name), Contact.id),
    )
    # &end[AppointmentContacts]
