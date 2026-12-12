import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class Config:
    API_ID: int
    API_HASH: str
    BOT_TOKEN: str
    MONGO_URI: str
    DB_NAME: str = "urlupload"
    OWNER_ID: int
    ADMINS: list[int]
    PREMIUM_SESSION: Optional[str] = None
    LOG_CHANNEL: Optional[int] = None
    PORT: int = 8080
    DOWNLOAD_DIR: str = "downloads"
    MAX_CONCURRENT_TASKS: int = 3
    SEGMENTS: int = 8
    SPLIT_SIZE: float = 1.95


def load_config() -> Config:
    api_id = int(os.getenv("API_ID"))
    api_hash = os.getenv("API_HASH")
    bot_token = os.getenv("BOT_TOKEN")
    mongo_uri = os.getenv("MONGO_URI")
    db_name = os.getenv("DB_NAME", "urlupload")
    owner_id = int(os.getenv("OWNER_ID"))
    admins_raw = os.getenv("ADMINS", "")
    admins = [int(x.strip()) for x in admins_raw.split() if x.strip()]
    premium_session = os.getenv("PREMIUM_SESSION")
    log_channel = os.getenv("LOG_CHANNEL")
    if log_channel:
        log_channel = int(log_channel)
    port = int(os.getenv("PORT", "8080"))
    download_dir = os.getenv("DOWNLOAD_DIR", "downloads")
    max_concurrent = int(os.getenv("MAX_CONCURRENT_TASKS", "3"))
    segments = int(os.getenv("SEGMENTS", "8"))
    split_size = float(os.getenv("SPLIT_SIZE", "1.95"))

    if not api_id or not api_hash or not bot_token or not mongo_uri or not owner_id or not admins:
        raise ValueError("Missing required environment variables: API_ID, API_HASH, BOT_TOKEN, MONGO_URI, OWNER_ID, ADMINS")

    return Config(
        API_ID=api_id,
        API_HASH=api_hash,
        BOT_TOKEN=bot_token,
        MONGO_URI=mongo_uri,
        DB_NAME=db_name,
        OWNER_ID=owner_id,
        ADMINS=admins,
        PREMIUM_SESSION=premium_session,
        LOG_CHANNEL=log_channel,
        PORT=port,
        DOWNLOAD_DIR=download_dir,
        MAX_CONCURRENT_TASKS=max_concurrent,
        SEGMENTS=segments,
        SPLIT_SIZE=split_size,
    )


config = load_config()
