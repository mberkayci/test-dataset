from datetime import date
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, StringConstraints, field_validator, model_validator

from app.postings.models import PostingSource

NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Notes = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]
Salary = Annotated[int, Field(ge=0)]


def check_salary_range(salary_min: int | None, salary_max: int | None) -> None:
    if salary_min is not None and salary_max is not None and salary_min > salary_max:
        raise ValueError("salary_min must not be greater than salary_max")


# &begin[CreatePosting]
class PostingCreate(BaseModel):
    position: NonEmptyStr
    company_id: int  # &line[PostingCompany]
    url: HttpUrl
    source: PostingSource
    salary_min: Salary | None = None
    salary_max: Salary | None = None
    deadline: date | None = None
    notes: Notes | None = None

    @field_validator("notes")
    @classmethod
    def blank_notes_is_none(cls, value: str | None) -> str | None:
        return value or None

    @model_validator(mode="after")
    def valid_salary_range(self) -> "PostingCreate":
        check_salary_range(self.salary_min, self.salary_max)
        return self
# &end[CreatePosting]


# &begin[UpdatePosting]
class PostingUpdate(BaseModel):
    """Partial update: only fields present in the request body are changed."""

    position: NonEmptyStr | None = None
    company_id: int | None = None  # &line[PostingCompany]
    url: HttpUrl | None = None
    source: PostingSource | None = None
    salary_min: Salary | None = None
    salary_max: Salary | None = None
    deadline: date | None = None
    notes: Notes | None = None

    @field_validator("position", "company_id", "url", "source", mode="before")
    @classmethod
    def reject_null(cls, value):
        # These columns are required; salary, deadline and notes may be cleared with null.
        if value is None:
            raise ValueError("field cannot be null")
        return value

    @field_validator("notes")
    @classmethod
    def blank_notes_is_none(cls, value: str | None) -> str | None:
        return value or None
# &end[UpdatePosting]


class PostingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    position: str
    # &begin[PostingCompany]
    company_id: int
    company_name: str
    # &end[PostingCompany]
    url: str
    source: PostingSource
    salary_min: int | None
    salary_max: int | None
    deadline: date | None
    notes: str | None
    application_id: int | None  # &line[ApplyToPosting]


# &begin[ApplyToPosting]
class ApplyToPosting(BaseModel):
    """Everything else (company, position, link, source) is taken from the posting."""

    applied_on: date = Field(default_factory=date.today)
# &end[ApplyToPosting]
