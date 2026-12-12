import asyncio
import signal
import sys
import logging
import os

from pyrogram import Client as PyrogramClient
from core.client import BotClient, get_premium_client, check_premium_active
from core.dbmain import get_motor_client
from core.config import config
from handlers.uploader import uploader
from handlers.callback import handle_callback
from handlers.toolkits import start_health_server, stop_health_server, cleanup_temp_files


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler()],
)


class DiskwalaBot:
    def __init__(self):
        self.bot_client = BotClient(config.BOT_TOKEN)
        self.premium_client = get_premium_client()
        self._shutdown_event = asyncio.Event()
        self._running = False

    async def initialize(self) -> None:
        await self.bot_client.initialize()
        if self.premium_client:
            await self.premium_client.initialize()
        await start_health_server()

    async def start(self) -> None:
        await self.bot_client.start()
        if self.premium_client:
            await self.premium_client.start()
        self._running = True
        logging.info("Bot started successfully")

    async def stop(self) -> None:
        self._running = False
        self._shutdown_event.set()

        logging.info("Shutting down...")

        if self.premium_client:
            await self.premium_client.stop()

        await self.bot_client.stop()
        await stop_health_server()

        await cleanup_temp_files()

        logging.info("Bot stopped")

    async def handle_signals(self) -> None:
        loop = asyncio.get_event_loop()

        for sig in (signal.SIGINT, signal.SIGTERM):
            loop.add_signal_handler(sig, lambda: asyncio.create_task(self.stop()))

        await self._shutdown_event.wait()


async def main() -> None:
    bot = DiskwalaBot()
    await bot.initialize()
    await bot.start()

    try:
        while True:
            await asyncio.sleep(1)
    except asyncio.CancelledError:
        pass
    finally:
        await bot.stop()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
