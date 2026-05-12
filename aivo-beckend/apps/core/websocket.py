import logging
from typing import Optional

from fastapi import WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)


class WebSocketManager:
    """
    Haydovchilar bilan real-time WebSocket ulanishlarini boshqaradi.
    
    Qo'llab-quvvatlaydi:
    - Haydovchiga shaxsiy xabar yuborish
    - Barcha ulanishlarga broadcast
    - Ulanish holatini kuzatish
    """

    def __init__(self):
        # { driver_id: WebSocket }
        self.active_connections: dict[str, WebSocket] = {}

    async def connect(self, driver_id: str, websocket: WebSocket) -> None:
        """Yangi WebSocket ulanishni qabul qiladi va ro'yxatga qo'shadi."""
        await websocket.accept()
        self.active_connections[driver_id] = websocket
        logger.info(f"Driver {driver_id} connected. Total: {len(self.active_connections)}")

    def disconnect(self, driver_id: str) -> None:
        """Haydovchini aktiv ulanishlar ro'yxatidan o'chiradi."""
        self.active_connections.pop(driver_id, None)
        logger.info(f"Driver {driver_id} disconnected. Total: {len(self.active_connections)}")

    async def send_personal_message(
        self, driver_id: str, data: dict
    ) -> bool:
        """
        Bitta haydovchiga JSON xabar yuboradi.
        Ulanish topilmasa False qaytaradi.
        """
        websocket = self.active_connections.get(driver_id)
        if websocket is None:
            return False
        try:
            await websocket.send_json(data)
            return True
        except Exception as exc:
            logger.warning(f"Send to {driver_id} failed: {exc}")
            self.disconnect(driver_id)
            return False

    async def broadcast(self, data: dict) -> None:
        """Barcha ulanishlarga JSON xabar yuboradi."""
        disconnected: list[str] = []
        for driver_id, websocket in self.active_connections.items():
            try:
                await websocket.send_json(data)
            except Exception as exc:
                logger.warning(f"Broadcast to {driver_id} failed: {exc}")
                disconnected.append(driver_id)

        for driver_id in disconnected:
            self.disconnect(driver_id)

    async def broadcast_traffic(self, traffic_data: dict) -> None:
        """
        Real-time trafik ma'lumotini barcha haydovchilarga yuboradi.
        Convenience wrapper for broadcast().
        """
        await self.broadcast({"type": "traffic_update", "data": traffic_data})

    async def send_trip_update(self, driver_id: str, trip_data: dict) -> bool:
        """Haydovchiga trip yangilanishi haqida xabar yuboradi."""
        return await self.send_personal_message(
            driver_id,
            {"type": "trip_update", "data": trip_data},
        )

    async def send_navigation_update(
        self, driver_id: str, navigation_data: dict
    ) -> bool:
        """Haydovchiga navigatsiya yangilanishi yuboradi."""
        return await self.send_personal_message(
            driver_id,
            {"type": "navigation_update", "data": navigation_data},
        )

    def is_connected(self, driver_id: str) -> bool:
        """Haydovchi hozir ulanganmi tekshiradi."""
        return driver_id in self.active_connections

    @property
    def connected_count(self) -> int:
        """Hozir ulangan haydovchilar soni."""
        return len(self.active_connections)


# Global singleton — barcha router va servicelar shu instansiyani ishlatadi
ws_manager = WebSocketManager()