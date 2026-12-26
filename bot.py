from __future__ import annotations

import asyncio
import logging

from aiogram import Bot

from config import load_config
from handlers import make_dispatcher

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("baziscleaner")


async def main() -> None:
    config = load_config()
    bot = Bot(token=config.bot_token)
    dp = make_dispatcher()
    dp["config"] = config

    # If switching from webhook hosting back to local polling, clear the webhook.
    try:
        await bot.delete_webhook(drop_pending_updates=True)
    except Exception as exc:
        log.warning("Could not delete webhook: %s", exc)

    log.info("Bot started (polling)")
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
