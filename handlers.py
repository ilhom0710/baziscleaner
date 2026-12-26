from __future__ import annotations

import asyncio
import io
import logging
from collections import defaultdict

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import BufferedInputFile, Message

from cleaner import clean_b3d, is_supported
from config import Config

log = logging.getLogger("baziscleaner")

WELCOME = (
    "👋 Привет!\n\n"
    "Я помогаю привести файлы БАЗИС (.b3d, .fr3d, .f3d) в состояние, "
    "в котором они корректно открываются и принимаются в работе.\n\n"
    "Как это работает:\n"
    "📥 Отправьте файл (.b3d, .fr3d, .f3d)\n"
    "⚙️ Автоматическая обработка\n"
    "📤 Получаете готовый результат\n\n"
    "Просто пришлите файл — отвечу готовым файлом с тем же именем.\n\n"
    "/help — краткая справка • /status — состояние сервиса"
)

HELP = (
    "ℹ️ Как пользоваться\n\n"
    "1. Отправьте файл БАЗИС документом (не сжатием/архивом): .b3d, .fr3d или .f3d.\n"
    "2. Бот уберёт маркеры, мешающие открытию файла, и вернёт очищенный файл.\n"
    "3. Имя файла сохраняется.\n\n"
    f"Максимальный размер файла: {15} МБ.\n"
    "Без регистрации и ограничений — может пользоваться любой."
)

router = Router()

# Protect RAM/CPU when many users send files at once, and serialize per user
# so a retried webhook delivery cannot process the same file twice.
_global_sem = asyncio.Semaphore(3)
_user_locks: dict[int, asyncio.Lock] = defaultdict(asyncio.Lock)
_recent_files: dict[str, bool] = {}
_recent_order: list[str] = []
RECENT_MAX = 500


def _seen_recently(key: str) -> bool:
    if key in _recent_files:
        return True
    _recent_files[key] = True
    _recent_order.append(key)
    if len(_recent_order) > RECENT_MAX:
        old = _recent_order.pop(0)
        _recent_files.pop(old, None)
    return False


def get_config(message: Message) -> Config:
    cfg = message.bot.data.get("config")  # type: ignore[attr-defined]
    if isinstance(cfg, Config):
        return cfg
    from config import load_config

    return load_config()


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    await message.answer(WELCOME)


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    cfg = get_config(message)
    await message.answer(HELP.replace("Максимальный размер файла: 15 МБ.", f"Максимальный размер файла: {cfg.max_file_mb} МБ."))


@router.message(Command("status"))
async def cmd_status(message: Message) -> None:
    cfg = get_config(message)
    await message.answer("✅ Сервис работает. Лимит одного файла: {} МБ. Форматы: .b3d, .fr3d, .f3d".format(cfg.max_file_mb))


@router.message(F.document)
async def handle_document(message: Message) -> None:
    doc = message.document
    cfg = get_config(message)

    if not doc or not doc.file_name:
        await message.answer("Не удалось прочитать файл. Отправьте .b3d, .fr3d или .f3d документом.")
        return

    filename = doc.file_name
    if not is_supported(filename):
        await message.answer("Поддерживаются только файлы БАЗИС: .b3d, .fr3d, .f3d")
        return

    if doc.file_size and doc.file_size > cfg.max_file_bytes:
        await message.answer(
            f"Файл слишком большой ({doc.file_size / 1024 / 1024:.1f} МБ). "
            f"Максимальный размер: {cfg.max_file_mb} МБ."
        )
        return

    user_id = message.from_user.id if message.from_user else 0
    dedupe_key = f"{doc.file_unique_id}:{doc.file_size}:{user_id}"
    if _seen_recently(dedupe_key):
        return  # webhook retry — already handled

    status = await message.answer("⚙️ Обрабатываю файл...")
    try:
        async with _user_locks[user_id], _global_sem:
            await _process(bot=message.bot, message=message, config=cfg, filename=filename, doc=doc)
    except Exception:
        log.exception("Failed to process file: %s", filename)
        await message.answer("❌ Не удалось обработать файл. Проверьте, что файл не повреждён, и попробуйте ещё раз.")
    finally:
        try:
            await status.delete()
        except Exception:
            pass


async def _process(bot: Bot, message: Message, config: Config, filename: str, doc) -> None:
    tg_file = await bot.get_file(doc.file_id)
    buf = io.BytesIO()
    await bot.download_file(tg_file.file_path, destination=buf, timeout=60)
    result = clean_b3d(buf.getvalue())
    buf.close()

    if result.changed:
        markers = ", ".join(f"{k}: {v}" for k, v in result.markers.items())
        caption = f"✅ Файл готов.\nУбрано маркеров: {result.markers_total}" + (
            f"\n({markers})" if markers else ""
        )
    else:
        caption = (
            "✅ Файл обработан.\n"
            "Маркеры лицензии/HardwareKey в этом файле не найдены — возвращаю файл в исходном виде."
        )

    await message.answer_document(
        document=BufferedInputFile(result.data, filename=filename),
        caption=caption,
    )


@router.message()
async def fallback(message: Message) -> None:
    await message.answer("Отправьте файл .b3d, .fr3d или .f3d документом. /help — справка")


def make_dispatcher() -> Dispatcher:
    dp = Dispatcher()
    dp.include_router(router)
    return dp
