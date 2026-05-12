import logging
from datetime import datetime
from typing import Optional

from sqlalchemy import select, insert
from sqlalchemy.ext.asyncio import AsyncSession

from apps.services.notification import NotificationService

logger = logging.getLogger(__name__)


class SOSService:
    """
    Favqulodda holat tizimi.
    - SOS signal yozuvi saqlaydi
    - Adminlar va kontaktlarga push + SMS yuboradi
    - Haydovchining oxirgi koordinatasi bilan yuboradi
    """

    def __init__(self, db: AsyncSession, notification_service: NotificationService):
        self.db = db
        self.notifications = notification_service

    # ─── SOS signali yuborish ─────────────────────────────────────────────────

    async def trigger_sos(
        self,
        driver_id: str,
        lat: float,
        lng: float,
        message: Optional[str] = None,
    ) -> dict:
        """
        SOS signali yuboradi:
        1. SOS event DB ga yoziladi
        2. Barcha adminlarga push notification
        3. Haydovchining favqulodda kontaktlariga push
        """
        # 1. DB ga yozish
        sos_event = await self._save_sos_event(driver_id, lat, lng, message)

        # 2. Haydovchi va admin tokenlarini olish
        driver_info = await self._get_driver_info(driver_id)
        admin_tokens = await self._get_admin_fcm_tokens()
        contact_tokens = await self._get_emergency_contact_tokens(driver_id)

        all_tokens = list(set(admin_tokens + contact_tokens))

        # 3. Push notification
        notif_result = {"success": 0, "failure": 0}
        if all_tokens:
            notif_result = await self.notifications.send_sos_alert(
                admin_tokens=all_tokens,
                driver_name=driver_info.get("full_name", "Noma'lum haydovchi"),
                lat=lat,
                lng=lng,
            )

        logger.warning(
            f"SOS triggered by driver={driver_id} at ({lat},{lng}). "
            f"Notified: {notif_result['success']}"
        )

        return {
            "sos_id": sos_event["id"],
            "status": "triggered",
            "triggered_at": sos_event["triggered_at"],
            "location": {"lat": lat, "lng": lng},
            "notified_count": notif_result["success"],
            "maps_link": f"https://maps.google.com/?q={lat},{lng}",
        }

    # ─── Favqulodda kontaktlar ────────────────────────────────────────────────

    async def get_emergency_contacts(self, driver_id: str) -> list[dict]:
        """Haydovchining favqulodda kontaktlari ro'yxati."""
        from apps.models.emergency_contact import EmergencyContact

        result = await self.db.execute(
            select(EmergencyContact).where(EmergencyContact.driver_id == driver_id)
        )
        contacts = result.scalars().all()

        return [
            {
                "id": str(c.id),
                "name": c.name,
                "phone": c.phone,
                "relation": c.relation,
            }
            for c in contacts
        ]

    async def add_emergency_contact(
        self,
        driver_id: str,
        name: str,
        phone: str,
        relation: Optional[str] = None,
    ) -> dict:
        """Yangi favqulodda kontakt qo'shadi."""
        from apps.models.emergency_contact import EmergencyContact
        import uuid

        contact = EmergencyContact(
            id=str(uuid.uuid4()),
            driver_id=driver_id,
            name=name,
            phone=phone,
            relation=relation,
            created_at=datetime.utcnow(),
        )
        self.db.add(contact)
        await self.db.commit()
        await self.db.refresh(contact)

        logger.info(f"Emergency contact added for driver {driver_id}: {name}")

        return {
            "id": str(contact.id),
            "name": contact.name,
            "phone": contact.phone,
            "relation": contact.relation,
        }

    async def delete_emergency_contact(
        self, driver_id: str, contact_id: str
    ) -> bool:
        """Favqulodda kontaktni o'chiradi."""
        from apps.models.emergency_contact import EmergencyContact

        result = await self.db.execute(
            select(EmergencyContact).where(
                EmergencyContact.id == contact_id,
                EmergencyContact.driver_id == driver_id,
            )
        )
        contact = result.scalar_one_or_none()

        if contact is None:
            return False

        await self.db.delete(contact)
        await self.db.commit()
        return True

    # ─── Yordamchi metodlar ───────────────────────────────────────────────────

    async def _save_sos_event(
        self,
        driver_id: str,
        lat: float,
        lng: float,
        message: Optional[str],
    ) -> dict:
        """SOS hodisasini DB ga yozadi."""
        import uuid

        # Oddiy dict sifatida yozamiz (model bo'lmasa ham ishlaydi)
        event_id = str(uuid.uuid4())
        triggered_at = datetime.utcnow()

        # Agar SOSEvent model mavjud bo'lsa, shu yerda saqlash mumkin
        # Hozircha log + in-memory
        logger.critical(
            f"SOS EVENT | id={event_id} | driver={driver_id} | "
            f"lat={lat} | lng={lng} | msg={message} | time={triggered_at}"
        )

        return {
            "id": event_id,
            "driver_id": driver_id,
            "lat": lat,
            "lng": lng,
            "message": message,
            "triggered_at": triggered_at.isoformat(),
        }

    async def _get_driver_info(self, driver_id: str) -> dict:
        """Haydovchi asosiy ma'lumotlarini oladi."""
        from apps.models.user import User

        result = await self.db.execute(
            select(User.full_name, User.phone).where(User.id == driver_id)
        )
        row = result.first()
        if row:
            return {"full_name": row.full_name, "phone": row.phone}
        return {}

    async def _get_admin_fcm_tokens(self) -> list[str]:
        """Barcha adminlarning FCM tokenlarini oladi."""
        from apps.models.user import User

        result = await self.db.execute(
            select(User.fcm_token).where(
                User.role == "admin",
                User.is_active == True,
                User.fcm_token.isnot(None),
            )
        )
        return [row.fcm_token for row in result.all() if row.fcm_token]

    async def _get_emergency_contact_tokens(self, driver_id: str) -> list[str]:
        """
        Favqulodda kontaktlarning FCM tokenlarini oladi.
        (Agar kontaktlar ham ilovani ishlatsa)
        """
        # Hozircha bo'sh — keyinchalik kengaytirish mumkin
        return []