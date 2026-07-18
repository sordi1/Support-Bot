import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from . import orders, telegram
from .llm import chat as llm_chat
from .schemas import ChatRequest, ChatResponse

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    orders.init_db()
    yield


app = FastAPI(title="Bot de Atendimento com IA - Loja Nimbus", lifespan=lifespan)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(payload: ChatRequest) -> ChatResponse:
    reply, escalated = llm_chat(payload.session_id, payload.message)
    return ChatResponse(reply=reply, escalated=escalated)


@app.post("/webhook/telegram")
def telegram_webhook(update: dict) -> dict:
    parsed = telegram.parse_update(update)
    if not parsed:
        return {"ok": True}

    chat_id, text = parsed
    reply, _escalated = llm_chat(str(chat_id), text)
    telegram.send_message(chat_id, reply)
    return {"ok": True}
