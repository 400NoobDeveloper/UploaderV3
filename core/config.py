import os
from dataclasses import dataclass, field
from typing import Optional, List


@dataclass
class Config:
    API_ID: int
    API_HASH: str
    BOT_TOKEN: str
    MONGO_URI: str
    OWNER_ID: int
    ADMINS: List[int] = field(default_factory=list)
    DB_NAME: str = "urlupload"
    PREMIUM_SESSION: Optional[str] = None
    LOG_CHANNEL: Optional[int] = None
    PORT: int = 8080
    DOWNLOAD_DIR: str = "downloads"
    MAX_CONCURRENT_TASKS: int = 3
    SEGMENTS: int = 8
    SPLIT_SIZE: float = 1.95


def _env(name: str) -> Optional[str]:
    v = os.getenv(name)
    return v.strip() if v and v.strip() else None


def load_config() -> Config:
    api_id = _env("API_ID")
    api_hash = _env("API_HASH")
    bot_token = _env("BOT_TOKEN")
    mongo_uri = _env("MONGO_URI")
    owner_id = _env("OWNER_ID")

    missing = [n for n, v in {
        "API_ID": api_id, "API_HASH": api_hash, "BOT_TOKEN": bot_token,
        "MONGO_URI": mongo_uri, "OWNER_ID": owner_id,
    }.items() if not v]
    if missing:
        raise ValueError(f"Missing required environment variables: {', '.join(missing)}")

    admins_raw = os.getenv("ADMINS", "") or ""
    admins = [int(x) for x in admins_raw.replace(",", " ").split() if x.strip()]

    log_channel = _env("LOG_CHANNEL")
    return Config(
        API_ID=int(api_id),
        API_HASH=api_hash,
        BOT_TOKEN=bot_token,
        MONGO_URI=mongo_uri,
        OWNER_ID=int(owner_id),
        ADMINS=admins,
        DB_NAME=os.getenv("DB_NAME", "urlupload"),
        PREMIUM_SESSION=_env("PREMIUM_SESSION"),
        LOG_CHANNEL=int(log_channel) if log_channel else None,
        PORT=int(os.getenv("PORT", "8080")),
        DOWNLOAD_DIR=os.getenv("DOWNLOAD_DIR", "downloads"),
        MAX_CONCURRENT_TASKS=int(os.getenv("MAX_CONCURRENT_TASKS", "3")),
        SEGMENTS=int(os.getenv("SEGMENTS", "8")),
        SPLIT_SIZE=float(os.getenv("SPLIT_SIZE", "1.95")),
    )


config = load_config()
