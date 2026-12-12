import asyncio
from typing import Optional

from pyrogram import Client as PyrogramClient
from TgCrypto import crypto


class BotClient:
    def __init__(self, token: str, plugins_dir: str = "plugins"):
        self.token = token
        self.plugins_dir = plugins_dir
        self.client: Optional[PyrogramClient] = None
        self._initialized = False

    async def initialize(self) -> None:
        if self._initialized:
            return
        self.client = PyrogramClient(
            name="diskwala_bot",
            api_id=config.API_ID,
            api_hash=config.API_HASH,
            bot_token=self.token,
            plugins=dict(root=self.plugins_dir),
        )
        self._initialized = True

    async def start(self) -> None:
        if self.client is None:
            await self.initialize()
        await self.client.start()

    async def stop(self) -> None:
        if self.client:
            await self.client.stop()

    @property
    def is_active(self) -> bool:
        return self.client is not None and self.client.is_userbot


class PremiumClient:
    def __init__(self, session_name: str):
        self.session_name = session_name
        self.client: Optional[PyrogramClient] = None
        self._initialized = False

    async def initialize(self) -> None:
        if self._initialized:
            return
        self.client = PyrogramClient(
            name=self.session_name,
            api_id=config.API_ID,
            api_hash=config.API_HASH,
            plugins=dict(root="plugins"),
        )
        await self.client.connect()
        self._initialized = True

    async def start(self) -> None:
        if self.client is None:
            await self.initialize()
        await self.client.start()

    async def stop(self) -> None:
        if self.client:
            await self.client.disconnect()

    @property
    def is_active(self) -> bool:
        return self.client is not None and self.client.is_userbot


def get_premium_client() -> Optional[PremiumClient]:
    if config.PREMIUM_SESSION:
        return PremiumClient(config.PREMIUM_SESSION)
    return None


async def check_premium_active() -> bool:
    premium_client = get_premium_client()
    if premium_client is None:
        return False
    await premium_client.initialize()
    await premium_client.start()
    active = premium_client.is_active
    if active:
        await premium_client.stop()
    return active


async def get_upload_client(file_size: int) -> PyrogramClient:
    if file_size > 2 * 1024 * 1024 * 1024:
        premium_client = get_premium_client()
        if premium_client and await check_premium_active():
            return premium_client.client
    return BotClient(config.BOT_TOKEN).client
