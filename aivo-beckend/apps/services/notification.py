import logging
from typing import Optional

import firebase_admin
from firebase_admin import credentials, messaging

logger = logging.getLogger(__name__)


class NotificationService:
    """
    Firebase Cloud Messaging (FCM) orqali push bildirishnomalar yuboradi.
    Bitta qurilmaga va guruhga yuborish qo'llab-quvvatlanadi.
    """

    def __init__(self, credentials_path: str):
        if not firebase_admin._apps:
            cred = credentials.Certificate(credentials_path)
            firebase_admin.initialize_app(cred)
        self._initialized = True
        logger.info("Firebase FCM initialized")

    # ─── Bitta qurilmaga yuborish ─────────────────────────────────────────────

    async def send_to_device(
        self,
        fcm_token: str,
        title: str,
        body: str,
        data: Optional[dict[str, str]] = None,
        image_url: Optional[str] = None,
    ) -> bool:
        """
        Bitta qurilmaga push bildirishnoma yuboradi.
        Qaytaradi: True (muvaffaqiyat) / False (xato).
        """
        notification = messaging.Notification(
            title=title,
            body=body,
            image=image_url,
        )

        android_config = messaging.AndroidConfig(
            priority="high",
            notification=messaging.AndroidNotification(
                sound="default",
                click_action="FLUTTER_NOTIFICATION_CLICK",
            ),
        )

        apns_config = messaging.APNSConfig(
            payload=messaging.APNSPayload(
                aps=messaging.Aps(sound="default", badge=1),
            )
        )

        message = messaging.Message(
            token=fcm_token,
            notification=notification,
            android=android_config,
            apns=apns_config,
            data=data or {},
        )

        try:
            message_id = messaging.send(message)
            logger.info(f"Notification sent: {message_id}")
            return True
        except Exception as exc:
            logger.error(f"FCM send error: {exc}")
            return False

    # ─── Ko'p qurilmaga yuborish ──────────────────────────────────────────────

    async def send_to_multiple(
        self,
        fcm_tokens: list[str],
        title: str,
        body: str,
        data: Optional[dict[str, str]] = None,
    ) -> dict:
        """
        Bir nechta qurilmaga push bildirishnoma yuboradi.
        Qaytaradi: {"success": n, "failure": m}
        """
        if not fcm_tokens:
            return {"success": 0, "failure": 0}

        messages = [
            messaging.Message(
                token=token,
                notification=messaging.Notification(title=title, body=body),
                data=data or {},
                android=messaging.AndroidConfig(priority="high"),
            )
            for token in fcm_tokens
        ]

        try:
            batch_response = messaging.send_each(messages)
            success = batch_response.success_count
            failure = batch_response.failure_count
            logger.info(f"Batch FCM: success={success}, failure={failure}")
            return {"success": success, "failure": failure}
        except Exception as exc:
            logger.error(f"FCM batch send error: {exc}")
            return {"success": 0, "failure": len(fcm_tokens)}

    # ─── Maxsus bildirishnomalar ──────────────────────────────────────────────

    async def send_trip_assigned(self, fcm_token: str, trip_id: str) -> bool:
        """Haydovchiga yangi buyurtma tayinlandi."""
        return await self.send_to_device(
            fcm_token=fcm_token,
            title="🚖 Yangi buyurtma!",
            body="Sizga yangi sayohat tayinlandi.",
            data={"type": "trip_assigned", "trip_id": trip_id},
        )

    async def send_trip_completed(self, fcm_token: str, net_amount: str) -> bool:
        """Sayohat yakunlandi, daromad qo'shildi."""
        return await self.send_to_device(
            fcm_token=fcm_token,
            title="✅ Sayohat yakunlandi",
            body=f"Daromad: {net_amount} so'm",
            data={"type": "trip_completed", "net_amount": net_amount},
        )

    async def send_sos_alert(
        self,
        admin_tokens: list[str],
        driver_name: str,
        lat: float,
        lng: float,
    ) -> dict:
        """
        SOS signali: barcha adminlarga va kontaktlarga yuboradi.
        """
        maps_link = f"https://maps.google.com/?q={lat},{lng}"
        return await self.send_to_multiple(
            fcm_tokens=admin_tokens,
            title="🆘 SOS SIGNAL!",
            body=f"{driver_name} yordam so'ramoqda!",
            data={
                "type": "sos_alert",
                "driver_name": driver_name,
                "lat": str(lat),
                "lng": str(lng),
                "maps_link": maps_link,
            },
        )

    async def send_daily_summary(
        self,
        fcm_token: str,
        trips: int,
        net_amount: str,
    ) -> bool:
        """Kunlik daromad xulosasini yuboradi."""
        return await self.send_to_device(
            fcm_token=fcm_token,
            title="📊 Kunlik hisobot",
            body=f"Bugun {trips} ta sayohat, daromad: {net_amount} so'm",
            data={"type": "daily_summary"},
        )