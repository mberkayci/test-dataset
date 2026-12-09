from contextlib import asynccontextmanager

from fastapi import FastAPI

# &begin[Database]
from app.applications import models  # noqa: F401  (registers models on Base.metadata)
from app.companies import models as company_models  # noqa: F401  &line[Companies]
from app.contacts import models as contact_models  # noqa: F401  &line[Contacts]
from app.postings import models as posting_models  # noqa: F401  &line[Postings]
from app.core.db import init_db
# &end[Database]
from app.applications import router as applications  # &line[Applications]
from app.appointments import router as appointments  # &line[Appointments]
from app.companies import router as companies  # &line[Companies]
from app.contacts import router as contacts  # &line[Contacts]
from app.postings import router as postings  # &line[Postings]

# &begin[Database]
@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield
# &end[Database]


app = FastAPI(lifespan=lifespan)  # &line[Database]
app.include_router(applications.router)  # &line[Applications]
app.include_router(appointments.router)  # &line[Appointments]
app.include_router(appointments.overview_router)  # &line[UpcomingAppointments]
app.include_router(companies.router)  # &line[Companies]
app.include_router(contacts.router)  # &line[Contacts]
app.include_router(postings.router)  # &line[Postings]

@app.get("/")
async def home():
    return {"message": "Hello, World!"}
