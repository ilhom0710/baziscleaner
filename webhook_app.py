"""
Webhook server for 24/7 free hosting (Render Free, Cloud Run, etc.).

Render sets RENDER_EXTERNAL_URL automatically (e.g. https://bazis-cleaner.onrender.com).
WEBHOOK_SECRET protects the endpoint from fake requests.
"""

from __future__ import annotations

import asyncio
import logging
import os
from contextlib import asynccontextmanager

from aiogram import Bot, types
from fastapi import FastAPI, Header, HTTPException, Request, Response
from pydantic import ValidationError

from config import load_config
from handlers import make_dispatcher

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("baziscleaner")

config = load_config()
bot = Bot(token=config.bot_token)
dp = make_dispatcher()
dp["config"] = config

WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "change-me-secret").strip()
WEBHOOK_PATH = "/webhook"

_background_tasks: set[asyncio.Task] = set()


def webhook_url() -> str:
    explicit = os.getenv("WEBHOOK_URL", "").strip()
    if explicit:
        return explicit.rstrip("/") + WEBHOOK_PATH
    render_url = os.getenv("RENDER_EXTERNAL_URL", "").strip()
    if render_url:
        return render_url.rstrip("/") + WEBHOOK_PATH
    raise RuntimeError("Set WEBHOOK_URL or RENDER_EXTERNAL_URL for webhook mode")


async def _handle_update(update: types.Update) -> None:
    try:
        await dp.feed_update(bot, update)
    except Exception:
        log.exception("Error while handling update %s", update.update_id)


@asynccontextmanager
async def lifespan(app: FastAPI):
    url = webhook_url()
    await bot.set_webhook(url=url, secret_token=WEBHOOK_SECRET, drop_pending_updates=True)
    log.info("Webhook registered: %s", url)
    try:
        yield
    finally:
        for task in list(_background_tasks):
            task.cancel()
        await bot.session.close()


app = FastAPI(lifespan=lifespan)


@app.get("/")
@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "service": "baziscleaner"}


@app.post(WEBHOOK_PATH)
async def telegram_webhook(
    request: Request,
    x_telegram_bot_api_secret_token: str | None = Header(default=None),
) -> Response:
    if x_telegram_bot_api_secret_token != WEBHOOK_SECRET:
        raise HTTPException(status_code=403, detail="Invalid secret token")

    raw = await request.body()
    try:
        update = types.Update.model_validate_json(raw)
    except ValidationError:
        raise HTTPException(status_code=400, detail="Invalid update")

    # Reply to Telegram immediately; process in background so slow files never
    # cause webhook timeouts or duplicate deliveries.
    task = asyncio.create_task(_handle_update(update))
    _background_tasks.add(task)
    task.add_done_callback(_background_tasks.discard)
    return Response(status_code=200)
