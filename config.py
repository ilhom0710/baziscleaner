from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))


@dataclass(frozen=True)
class Config:
    bot_token: str
    max_file_mb: int = 15
    work_dir: Path = Path(__file__).with_name("tmp")

    @property
    def max_file_bytes(self) -> int:
        return self.max_file_mb * 1024 * 1024


def load_config() -> Config:
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError(
            "BOT_TOKEN is not set. Create .env file (see .env.example) and put your Telegram bot token there."
        )
    max_mb = int(os.getenv("MAX_FILE_MB", "15"))
    work_dir = Path(os.getenv("WORK_DIR", str(Path(__file__).with_name("tmp"))))
    return Config(bot_token=token, max_file_mb=max_mb, work_dir=work_dir)
