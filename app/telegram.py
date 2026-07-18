import logging

import httpx

from .config import settings

logger = logging.getLogger("telegram")

TELEGRAM_API = "https://api.telegram.org/bot{token}/{method}"


def send_message(chat_id: int, text: str) -> None:
    if not settings.telegram_bot_token:
        logger.warning("TELEGRAM_BOT_TOKEN nao configurado; mensagem nao enviada: %s", text)
        return

    url = TELEGRAM_API.format(token=settings.telegram_bot_token, method="sendMessage")
    try:
        httpx.post(url, json={"chat_id": chat_id, "text": text}, timeout=10.0)
    except httpx.HTTPError:
        logger.exception("Falha ao enviar mensagem no Telegram")


def parse_update(update: dict) -> tuple[int, str] | None:
    message = update.get("message") or update.get("edited_message")
    if not message:
        return None
    chat_id = message.get("chat", {}).get("id")
    text = message.get("text")
    if chat_id is None or not text:
        return None
    return chat_id, text
