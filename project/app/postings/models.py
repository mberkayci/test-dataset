from datetime import date
from enum import StrEnum

from sqlalchemy import Date, Enum, Integer, String
from sqlalchemy.orm import Mapped, mapped_column
# &begin[PostingCompany]
from sqlalchemy import ForeignKey
from sqlalchemy.orm import relationship

from app.companies.models import Company
# &end[PostingCompany]
from app.core.db import Base
# &begin[ApplyToPosting]
from typing import TYPE_CHECKING

from sqlalchemy.orm import relationship

if TYPE_CHECKING:
    from app.applications.models import Application
# &end[ApplyToPosting]


class PostingSource(StrEnum):
    """Where I found the posting."""

    LINKEDIN = "linkedin"
    COMPANY_WEBSITE = "company_website"
    JOB_BOARD = "job_board"
    REFERRAL = "referral"
    OTHER = "other"


class Posting(Base):
    __tablename__ = "postings"

    id: Mapped[int] = mapped_column(primary_key=True)
    position: Mapped[str] = mapped_column(String(200))
    # &begin[PostingCompany]
    company_id: Mapped[int] = mapped_column(
        ForeignKey("companies.id", ondelete="RESTRICT"), index=True
    )
    # Joined eagerly: every read of a posting shows its company's name.
    company: Mapped[Company] = relationship(lazy="joined")
    # &end[PostingCompany]
    url: Mapped[str] = mapped_column(String(2048))
    source: Mapped[PostingSource] = mapped_column(
        Enum(
            PostingSource,
            name="posting_source",
            values_callable=lambda e: [member.value for member in e],
            validate_strings=True,
        )
    )
    # Yearly gross salary range; either bound may be missing.
    salary_min: Mapped[int | None] = mapped_column(Integer, default=None)
    salary_max: Mapped[int | None] = mapped_column(Integer, default=None)
    deadline: Mapped[date | None] = mapped_column(Date, default=None, index=True)
    notes: Mapped[str | None] = mapped_column(String(2000), default=None)
    # &begin[ApplyToPosting]
    # Read-only back-reference; the link itself is stored on applications.posting_id.
    application: Mapped["Application | None"] = relationship(
        viewonly=True, uselist=False, lazy="selectin"
    )
    # &end[ApplyToPosting]

    # &begin[PostingCompany]
    @property
    def company_name(self) -> str:
        return self.company.name
    # &end[PostingCompany]

    # &begin[ApplyToPosting]
    @property
    def application_id(self) -> int | None:
        return self.application.id if self.application else None
    # &end[ApplyToPosting]
