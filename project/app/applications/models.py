from datetime import date
from datetime import UTC, datetime  # &line[StateHistory]
from enum import StrEnum

from sqlalchemy import Date, Enum, String
from sqlalchemy import DateTime, ForeignKey  # &line[StateHistory]
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.orm import relationship  # &line[StateHistory]
# &begin[ApplicationCompany]
from sqlalchemy import ForeignKey
from sqlalchemy.orm import relationship
# &end[ApplicationCompany]

from app.applications.states import ApplicationState  # &line[ApplicationState]
from app.companies.models import Company  # &line[ApplicationCompany]
from app.core.db import Base
from app.applications import migrations  # noqa: F401  &line[ApplicationCompany]
from app.appointments.models import Appointment  # &line[Appointments]
from app.contacts.models import Contact  # &line[ApplicationReferral]


class ApplicationSource(StrEnum):
    LINKEDIN = "linkedin"
    COMPANY_WEBSITE = "company_website"
    JOB_BOARD = "job_board"
    REFERRAL = "referral"
    OTHER = "other"


class Application(Base):
    __tablename__ = "applications"

    id: Mapped[int] = mapped_column(primary_key=True)
    # &begin[ApplicationCompany]
    company_id: Mapped[int] = mapped_column(
        ForeignKey("companies.id", ondelete="RESTRICT"), index=True
    )
    # Joined eagerly: every read of an application shows its company's name.
    company: Mapped[Company] = relationship(lazy="joined")
    # &end[ApplicationCompany]
    position: Mapped[str] = mapped_column(String(200))
    job_url: Mapped[str | None] = mapped_column(String(2048), default=None)
    source: Mapped[ApplicationSource] = mapped_column(
        Enum(
            ApplicationSource,
            name="application_source",
            values_callable=lambda e: [member.value for member in e],
            validate_strings=True,
        )
    )
    applied_on: Mapped[date] = mapped_column(Date, default=date.today)
    # &begin[ApplicationReferral]
    # The contact who referred me; only set when source is "referral".
    referred_by_contact_id: Mapped[int | None] = mapped_column(
        ForeignKey("contacts.id", ondelete="SET NULL"), index=True, default=None
    )
    referred_by: Mapped[Contact | None] = relationship(lazy="joined")
    # &end[ApplicationReferral]
    # &begin[ApplyToPosting]
    # The saved posting this application was created from; a posting is applied to at most once.
    posting_id: Mapped[int | None] = mapped_column(
        ForeignKey("postings.id", ondelete="SET NULL"), unique=True, index=True, default=None
    )
    # &end[ApplyToPosting]
    # &begin[ApplicationState]
    state: Mapped[ApplicationState] = mapped_column(
        Enum(
            ApplicationState,
            name="application_state",
            values_callable=lambda e: [member.value for member in e],
            validate_strings=True,
        ),
        default=ApplicationState.APPLIED,
        server_default=ApplicationState.APPLIED.value,
        index=True,
    )
    # &end[ApplicationState]
    # &begin[StateHistory]
    state_changes: Mapped[list["StateChangeRecord"]] = relationship(
        back_populates="application",
        cascade="all, delete-orphan",
        order_by="(StateChangeRecord.changed_at, StateChangeRecord.id)",
    )
    # &end[StateHistory]
    # &begin[Appointments]
    appointments: Mapped[list[Appointment]] = relationship(
        back_populates="application",
        cascade="all, delete-orphan",
        order_by=(Appointment.scheduled_at, Appointment.id),
    )
    # &end[Appointments]

    # &begin[ApplicationCompany]
    @property
    def company_name(self) -> str:
        return self.company.name
    # &end[ApplicationCompany]

    # &begin[ApplicationReferral]
    @property
    def referred_by_name(self) -> str | None:
        return self.referred_by.name if self.referred_by else None
    # &end[ApplicationReferral]


# &begin[StateHistory]
def _state_enum(name: str) -> Enum:
    return Enum(
        ApplicationState,
        name=name,
        values_callable=lambda e: [member.value for member in e],
        validate_strings=True,
    )


def _utcnow() -> datetime:
    return datetime.now(UTC)


class StateChangeRecord(Base):
    __tablename__ = "application_state_changes"

    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), index=True
    )
    from_state: Mapped[ApplicationState] = mapped_column(_state_enum("application_state_from"))
    to_state: Mapped[ApplicationState] = mapped_column(_state_enum("application_state_to"))
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    comment: Mapped[str | None] = mapped_column(String(1000), default=None)

    application: Mapped[Application] = relationship(back_populates="state_changes")
# &end[StateHistory]
