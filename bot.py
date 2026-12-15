#!/usr/bin/env python3
"""
DiskwalaBot - Telegram Bot Entry Point
UploaderV3 Main Bot
"""

import os
import sys
import logging

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pyrogram import Client

from core.config import config
from core.dbmain import MongoDBManager
from handlers.uploader import Uploader
from handlers.download import SegmentedDownloader
from handlers.resolver import LinkResolver
from handlers.callback import CallbackHandler

# Plugin modules are imported for their @filters.command side-effects
from plugins import settings as _settings_plugin  # noqa: F401
from plugins import bsetting as _bsetting_plugin   # noqa: F401
from plugins import usettings as _usettings_plugin # noqa: F401

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


class DiskwalaBot:
    """Main Bot Class"""

    def __init__(self):
        self.db = MongoDBManager()
        self.uploader = Uploader(config.BOT_TOKEN)
        self.downloader = SegmentedDownloader(config.BOT_TOKEN)
        self.resolver = LinkResolver(config.BOT_TOKEN)
        self.callback_handler = CallbackHandler(config.BOT_TOKEN)

        self.client = Client(
            name="diskwala_bot",
            api_id=config.API_ID,
            api_hash=config.API_HASH,
            bot_token=config.BOT_TOKEN,
            plugins=dict(root="plugins"),
        )

    def run(self):
        logger.info("DiskwalaBot starting...")
        self.client.run()
        logger.info("DiskwalaBot stopped.")


def main():
    token = config.BOT_TOKEN or (sys.argv[1] if len(sys.argv) > 1 else None)
    if not token:
        print("Usage: BOT_TOKEN=<token> python bot.py <bot_token>")
        sys.exit(1)
    DiskwalaBot().run()


if __name__ == "__main__":
    main()
