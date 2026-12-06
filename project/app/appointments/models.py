from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, Enum, ForeignKey, String
from sqlalchemy import Integer  # &line[AppointmentDuration]
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.appointments import migrations  # noqa: F401  &line[Appointments]


# &begin[AppointmentType]
class AppointmentType(StrEnum):
    INTERVIEW = "interview"
    PHONE_CALL = "phone_call"
    ASSESSMENT_CENTER = "assessment_center"
# &end[AppointmentType]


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
