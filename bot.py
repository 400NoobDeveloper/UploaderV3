#!/usr/bin/env python3
"""
DiskwalaBot - Telegram Bot Entry Point
UploaderV3 Main Bot
"""

import os
import sys
import logging
from typing import Optional

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.config import Config
from core.dbmain import DatabaseManager
from handlers.uploader import Uploader
from handlers.download import SegmentedDownloader
from handlers.resolver import LinkResolver
from handlers.callback import CallbackHandler
from plugins.settings import SettingsPlugin
from plugins.bsetting import BotSettingsPlugin
from plugins.usettings import UserSettingsPlugin

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DiskwalaBot:
    """Main Bot Class"""
    
    def __init__(self, token: str):
        self.token = token
        self.db = DatabaseManager()
        self.uploader = Uploader(token)
        self.downloader = SegmentedDownloader(token)
        self.resolver = LinkResolver(token)
        self.callback_handler = CallbackHandler(token)
        
        # Initialize plugins
        self.settings_plugin = SettingsPlugin(self)
        self.bot_settings_plugin = BotSettingsPlugin(self)
        self.user_settings_plugin = UserSettingsPlugin(self)
        
        self.is_running = False
        
    def start(self):
        """Start the bot"""
        self.is_running = True
        logger.info("DiskwalaBot starting...")
        # Initialize bot and start polling
        # (Bot initialization logic would go here)
        logger.info("DiskwalaBot is running!")
        
    def stop(self):
        """Stop the bot"""
        self.is_running = False
        logger.info("DiskwalaBot stopping...")
        
    def handle_message(self, message):
        """Handle incoming messages"""
        # Route to appropriate handler
        if message.get('type') == 'callback':
            return self.callback_handler.handle_callback(message)
        elif message.get('type') == 'download':
            return self.downloader.process_download(message)
        elif message.get('type') == 'upload':
            return self.uploader.process_upload(message)
        else:
            logger.warning(f"Unknown message type: {message.get('type')}")
            return None
    
    def run(self):
        """Run the bot main loop"""
        try:
            self.start()
            # Main loop would be here
            while self.is_running:
                # Bot logic
                pass
        except Exception as e:
            logger.error(f"Error in bot main loop: {e}")
        finally:
            self.stop()


def main():
    """Main entry point"""
    if len(sys.argv) < 2:
        print("Usage: python bot.py <bot_token>")
        sys.exit(1)
    
    bot_token = sys.argv[1]
    bot = DiskwalaBot(bot_token)
    
    # Run bot
    bot.run()


if __name__ == "__main__":
    main()
