from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select

from apps.core.dependencies import CurrentUser, DBSession
from apps.models.driver import Driver
from apps.models.emergency_contact import EmergencyContact

router = APIRouter(prefix="/sos", tags=["SOS"])


class SOSTriggerRequest(BaseModel):
    lat: float
    lng: float
    message: str = "Haydovchi yordam so'ramoqda!"


class SOSTriggerResponse(BaseModel):
    status: str
    message: str
    notified_contacts: int
    maps_link: str


class EmergencyContactRequest(BaseModel):
    name: str
    phone: str
    relation: str = ""


class EmergencyContactResponse(BaseModel):
    id: str
    name: str
    phone: str
    relation: str = ""

    model_config = {"from_attributes": True}


# ─── SOS signal yuborish ─────────────────────────────────────────────────────
@router.post("/trigger", response_model=SOSTriggerResponse)
async def trigger_sos(payload: SOSTriggerRequest, current_user: CurrentUser, db: DBSession):
    result = await db.execute(select(Driver).where(Driver.user_id == current_user.id))
    driver = result.scalar_one_or_none()

    if not driver:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Haydovchi topilmadi")

    # ✅ SOSService ni bu yerda yaratamiz (db kerak bo'lgani uchun singleton emas)
    from apps.services.sos_service import SOSService
    from apps.services.notification import NotificationService
    from apps.config import settings

    notif = NotificationService(credentials_path=settings.FIREBASE_CREDENTIALS_PATH)
    sos_svc = SOSService(db=db, notification_service=notif)

    result_data = await sos_svc.trigger_sos(
        driver_id=str(driver.id),
        lat=payload.lat,
        lng=payload.lng,
        message=payload.message,
    )

    return SOSTriggerResponse(
        status="sent",
        message="SOS signal yuborildi! Yordam yo'lda.",
        notified_contacts=result_data.get("notified_count", 0),
        maps_link=result_data.get("maps_link", f"https://maps.google.com/?q={payload.lat},{payload.lng}"),
    )


# ─── Kontaktlar ro'yxati ──────────────────────────────────────────────────────
@router.get("/contacts", response_model=list[EmergencyContactResponse])
async def get_contacts(current_user: CurrentUser, db: DBSession):
    result = await db.execute(select(Driver.id).where(Driver.user_id == current_user.id))
    driver_id = result.scalar_one_or_none()

    contacts = await db.execute(
        select(EmergencyContact).where(EmergencyContact.driver_id == driver_id)
    )
    return contacts.scalars().all()


# ─── Kontakt qo'shish ─────────────────────────────────────────────────────────
@router.post("/contacts", response_model=EmergencyContactResponse, status_code=201)
async def add_contact(payload: EmergencyContactRequest, current_user: CurrentUser, db: DBSession):
    result = await db.execute(select(Driver.id).where(Driver.user_id == current_user.id))
    driver_id = result.scalar_one_or_none()

    contact = EmergencyContact(
        driver_id=driver_id,
        name=payload.name,
        phone=payload.phone,
        relation=payload.relation,
    )
    db.add(contact)
    await db.commit()
    await db.refresh(contact)
    return contact


# ─── Kontakt o'chirish ────────────────────────────────────────────────────────
@router.delete("/contacts/{contact_id}", status_code=204)
async def delete_contact(contact_id: str, current_user: CurrentUser, db: DBSession):
    result = await db.execute(select(Driver.id).where(Driver.user_id == current_user.id))
    driver_id = result.scalar_one_or_none()

    res = await db.execute(
        select(EmergencyContact).where(
            EmergencyContact.id == contact_id,
            EmergencyContact.driver_id == driver_id,
        )
    )
    contact = res.scalar_one_or_none()
    if not contact:
        raise HTTPException(status_code=404, detail="Kontakt topilmadi")

    await db.delete(contact)
    await db.commit()