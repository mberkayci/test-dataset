from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column
# &begin[ContactCompany]
from sqlalchemy import ForeignKey
from sqlalchemy.orm import relationship
# &end[ContactCompany]

from app.companies.models import Company  # &line[ContactCompany]
from app.core.db import Base


class Contact(Base):
    __tablename__ = "contacts"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    role: Mapped[str | None] = mapped_column(String(200), default=None)
    email: Mapped[str | None] = mapped_column(String(320), default=None)
    phone: Mapped[str | None] = mapped_column(String(50), default=None)
    notes: Mapped[str | None] = mapped_column(String(2000), default=None)
    # &begin[ContactCompany]
    # Optional: not every contact works at a tracked company.
    company_id: Mapped[int | None] = mapped_column(
        ForeignKey("companies.id", ondelete="SET NULL"), index=True, default=None
    )
    # Joined eagerly: every read of a contact shows its company's name.
    company: Mapped[Company | None] = relationship(lazy="joined")

    @property
    def company_name(self) -> str | None:
        return self.company.name if self.company else None
    # &end[ContactCompany]
