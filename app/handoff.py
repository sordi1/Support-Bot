import logging

import httpx

from .config import settings

logger = logging.getLogger("handoff")


def notify_human(session_id: str, reason: str, last_message: str) -> None:
    logger.warning("Handoff solicitado [session=%s]: %s", session_id, reason)

    if not settings.handoff_webhook_url:
        return

    try:
        httpx.post(
            settings.handoff_webhook_url,
            json={
                "session_id": session_id,
                "reason": reason,
                "last_message": last_message,
            },
            timeout=5.0,
        )
    except httpx.HTTPError:
        logger.exception("Falha ao notificar webhook de handoff")
