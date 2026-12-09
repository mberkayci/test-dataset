from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, StringConstraints, field_validator

NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
OptionalStr = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]
Notes = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]


def _lower(value: str) -> str:
    return value.lower()


Email = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, max_length=320, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    ),
    AfterValidator(_lower),
]
Phone = Annotated[
    str,
    StringConstraints(strip_whitespace=True, max_length=50, pattern=r"^\+?[0-9 ()./-]{3,}$"),
]


def _blank_is_none(value: str | None) -> str | None:
    return value or None


# &begin[CreateContact]
class ContactCreate(BaseModel):
    name: NonEmptyStr
    role: OptionalStr | None = None
    email: Email | None = None
    phone: Phone | None = None
    notes: Notes | None = None
    company_id: int | None = None  # &line[ContactCompany]

    @field_validator("role", "notes")
    @classmethod
    def blank_is_none(cls, value: str | None) -> str | None:
        return _blank_is_none(value)
# &end[CreateContact]


# &begin[UpdateContact]
class ContactUpdate(BaseModel):
    """Partial update: only fields present in the request body are changed."""

    name: NonEmptyStr | None = None
    role: OptionalStr | None = None
    email: Email | None = None
    phone: Phone | None = None
    notes: Notes | None = None
    company_id: int | None = None  # &line[ContactCompany]

    @field_validator("name", mode="before")
    @classmethod
    def reject_null(cls, value):
        # Name is required; the other fields may be cleared with null.
        if value is None:
            raise ValueError("field cannot be null")
        return value

    @field_validator("role", "notes")
    @classmethod
    def blank_is_none(cls, value: str | None) -> str | None:
        return _blank_is_none(value)
# &end[UpdateContact]


class ContactRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    role: str | None
    email: str | None
    phone: str | None
    notes: str | None
    # &begin[ContactCompany]
    company_id: int | None
    company_name: str | None
    # &end[ContactCompany]
