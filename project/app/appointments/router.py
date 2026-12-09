from datetime import UTC, datetime  # &line[UpcomingAppointments]

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.appointments import service
from app.appointments.schemas import AppointmentCreate, AppointmentRead, AppointmentUpdate
from app.appointments.schemas import UpcomingAppointmentRead  # &line[UpcomingAppointments]
from app.appointments.service import AppointmentNotAllowed  # &line[AddAppointment]
from app.appointments.service import UnknownContacts  # &line[AppointmentContacts]

router = APIRouter(prefix="/applications/{application_id}/appointments", tags=["appointments"])
overview_router = APIRouter(prefix="/appointments", tags=["appointments"])  # &line[UpcomingAppointments]


def _application_not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found")


def _appointment_not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")


# &begin[AddAppointment]
@router.post("", response_model=AppointmentRead, status_code=status.HTTP_201_CREATED)
def add_appointment(application_id: int, payload: AppointmentCreate, db: Session = Depends(get_db)):
    try:
        appointment = service.add_appointment(db, application_id, payload)
    except AppointmentNotAllowed as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    # &begin[AppointmentContacts]
    except UnknownContacts as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    # &end[AppointmentContacts]
    if appointment is None:
        raise _application_not_found()
    return appointment
# &end[AddAppointment]


# &begin[ListAppointments]
@router.get("", response_model=list[AppointmentRead])
def list_appointments(application_id: int, db: Session = Depends(get_db)):
    appointments = service.list_appointments(db, application_id)
    if appointments is None:
        raise _application_not_found()
    return appointments
# &end[ListAppointments]


# &begin[UpdateAppointment]
@router.patch("/{appointment_id}", response_model=AppointmentRead)
def update_appointment(
    application_id: int,
    appointment_id: int,
    payload: AppointmentUpdate,
    db: Session = Depends(get_db),
):
    # &begin[AppointmentContacts]
    try:
        appointment = service.update_appointment(db, application_id, appointment_id, payload)
    except UnknownContacts as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    # &end[AppointmentContacts]
    if appointment is None:
        raise _appointment_not_found()
    return appointment
# &end[UpdateAppointment]


# &begin[DeleteAppointment]
@router.delete("/{appointment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_appointment(application_id: int, appointment_id: int, db: Session = Depends(get_db)):
    if not service.delete_appointment(db, application_id, appointment_id):
        raise _appointment_not_found()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
# &end[DeleteAppointment]


# &begin[UpcomingAppointments]
@overview_router.get("/upcoming", response_model=list[UpcomingAppointmentRead])
def list_upcoming_appointments(db: Session = Depends(get_db)):
    appointments = service.list_upcoming_appointments(db, now=datetime.now(UTC))
    return [
        UpcomingAppointmentRead(
            **AppointmentRead.model_validate(a).model_dump(),
            company_name=a.application.company_name,
            position=a.application.position,
        )
        for a in appointments
    ]
# &end[UpcomingAppointments]
