from datetime import UTC, datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints, field_validator
from pydantic import Field, HttpUrl  # &line[AppointmentLocation]
from pydantic import Field  # &line[AppointmentContacts]

from app.appointments.models import AppointmentType  # &line[AppointmentType]

Notes = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]
Location = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]  # &line[AppointmentLocation]
DurationMinutes = Annotated[int, Field(ge=1, le=24 * 60)]  # &line[AppointmentDuration]


def _to_utc(value: datetime) -> datetime:
    # Times without an offset are taken as UTC; times with one are converted to UTC.
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


# &begin[AddAppointment]
class AppointmentCreate(BaseModel):
    scheduled_at: datetime
    type: AppointmentType  # &line[AppointmentType]
    duration_minutes: DurationMinutes | None = None  # &line[AppointmentDuration]
    # &begin[AppointmentLocation]
    location: Location | None = None
    meeting_link: HttpUrl | None = None
    # &end[AppointmentLocation]
    notes: Notes | None = None
    contact_ids: list[int] = Field(default_factory=list)  # &line[AppointmentContacts]
    # No outcome here: it is filled in afterwards via update.

    @field_validator("scheduled_at")
    @classmethod
    def normalize_scheduled_at(cls, value: datetime) -> datetime:
        return _to_utc(value)

    @field_validator("notes")
    @classmethod
    def blank_notes_is_none(cls, value: str | None) -> str | None:
        return value or None

    # &begin[AppointmentLocation]
    @field_validator("location")
    @classmethod
    def blank_location_is_none(cls, value: str | None) -> str | None:
        return value or None
    # &end[AppointmentLocation]
# &end[AddAppointment]


# &begin[UpdateAppointment]
class AppointmentUpdate(BaseModel):
    """Partial update: only fields present in the request body are changed."""

    scheduled_at: datetime | None = None
    type: AppointmentType | None = None  # &line[AppointmentType]
    duration_minutes: DurationMinutes | None = None  # &line[AppointmentDuration]
    # &begin[AppointmentLocation]
    location: Location | None = None
    meeting_link: HttpUrl | None = None
    # &end[AppointmentLocation]
    notes: Notes | None = None
    outcome: Notes | None = None  # &line[AppointmentOutcome]
    # &begin[AppointmentContacts]
    # Replaces the whole list; send [] to remove everyone.
    contact_ids: list[int] | None = None

    @field_validator("contact_ids", mode="before")
    @classmethod
    def reject_null_contacts(cls, value):
        if value is None:
            raise ValueError("use [] to remove all contacts")
        return value
    # &end[AppointmentContacts]

    @field_validator("scheduled_at", "type", mode="before")
    @classmethod
    def reject_null(cls, value):
        # These columns are required; the optional ones may be cleared with null.
        if value is None:
            raise ValueError("field cannot be null")
        return value

    @field_validator("scheduled_at")
    @classmethod
    def normalize_scheduled_at(cls, value: datetime) -> datetime:
        return _to_utc(value)

    @field_validator("notes")
    @classmethod
    def blank_notes_is_none(cls, value: str | None) -> str | None:
        return value or None

    # &begin[AppointmentLocation]
    @field_validator("location")
    @classmethod
    def blank_location_is_none(cls, value: str | None) -> str | None:
        return value or None
    # &end[AppointmentLocation]

    # &begin[AppointmentOutcome]
    @field_validator("outcome")
    @classmethod
    def blank_outcome_is_none(cls, value: str | None) -> str | None:
        return value or None
    # &end[AppointmentOutcome]
# &end[UpdateAppointment]


# &begin[AppointmentContacts]
class AppointmentContactRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    role: str | None
# &end[AppointmentContacts]


class AppointmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    application_id: int
    scheduled_at: datetime
    type: AppointmentType  # &line[AppointmentType]
    duration_minutes: int | None  # &line[AppointmentDuration]
    # &begin[AppointmentLocation]
    location: str | None
    meeting_link: str | None
    # &end[AppointmentLocation]
    notes: str | None
    outcome: str | None  # &line[AppointmentOutcome]
    contacts: list[AppointmentContactRead]  # &line[AppointmentContacts]

    @field_validator("scheduled_at")
    @classmethod
    def assume_utc(cls, value: datetime) -> datetime:
        return _to_utc(value)


# &begin[UpcomingAppointments]
class UpcomingAppointmentRead(AppointmentRead):
    """An appointment plus enough of its application to tell them apart in one list."""

    company_name: str
    position: str
# &end[UpcomingAppointments]
