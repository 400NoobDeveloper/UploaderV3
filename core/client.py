#!/usr/bin/env python3
"""
Bot Client Implementation
"""

import asyncio
import logging
import os
from typing import Any, Dict, List, Optional
from telethon import TelegramClient
from core.config import Config

logger = logging.getLogger(__name__)


class BotClient:
    """Base Telegram Client"""
    
    def __init__(self, token: str):
        self.token = token
        self.client = TelegramClient('session', token)
        self.is_connected = False
        
    async def connect(self):
        """Connect to Telegram"""
        try:
            await self.client.start()
            self.is_connected = True
            logger.info("Connected to Telegram successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to connect: {e}")
            return False
    
    async def disconnect(self):
        """Disconnect from Telegram"""
        try:
            await self.client.close()
            self.is_connected = False
            logger.info("Disconnected from Telegram")
        except Exception as e:
            logger.error(f"Error disconnecting: {e}")
    
    async def send_message(self, chat_id: int, text: str) -> Optional[Any]:
        """Send a message to a chat"""
        try:
            message = await self.client.send_message(chat_id, text)
            return message
        except Exception as e:
            logger.error(f"Failed to send message: {e}")
            return None
    
    async def get_messages(self, chat_id: int, limit: int = 10) -> List[Any]:
        """Get messages from a chat"""
        try:
            messages = []
            async for message in self.client.iter_messages(chat_id, limit=limit):
                messages.append(message)
            return messages
        except Exception as e:
            logger.error(f"Failed to get messages: {e}")
            return []
    
    async def download_file(self, file_id: str, save_path: str) -> Optional[str]:
        """Download a file from Telegram"""
        try:
            message = await self.client.get_messages(file_id)
            content = await message.download()
            with open(save_path, 'wb') as f:
                f.write(content)
            return save_path
        except Exception as e:
            logger.error(f"Failed to download file: {e}")
            return None


class PremiumClient(BotClient):
    """Premium Client with enhanced features"""
    
    def __init__(self, token: str):
        super().__init__(token)
        self.premium_features = True
        self.upload_limit = 4 * 1024 * 1024 * 1024  # 4GB
        self.download_limit = 2 * 1024 * 1024 * 1024  # 2GB
        
    async def upload_file(self, file_path: str, chat_id: int) -> Optional[Any]:
        """Upload a file to Telegram"""
        try:
            with open(file_path, 'rb') as f:
                file = await self.client.upload_file(f)
                message = await self.client.send_file(
                    chat_id,
                    file,
                    attributes=[
                        {'filename': os.path.basename(file_path)}
                    ]
                )
            return message
        except Exception as e:
            logger.error(f"Failed to upload file: {e}")
            return None
    
    async def get_upload_client(self, file_size: int):
        """Get appropriate upload client based on file size"""
        if file_size < 100 * 1024 * 1024:  # 100MB
            return self.upload_file
        else:
            # Use different method for large files
            return self._upload_large_file


class BotClientFactory:
    """Factory for creating bot clients"""
    
    @staticmethod
    def create_client(token: str, premium: bool = False) -> 'BotClient':
        """Create appropriate bot client"""
        if premium:
            return PremiumClient(token)
        return BotClient(token)


def get_upload_client(file_size: int):
    """Determine upload client based on file size"""
    if file_size < 100 * 1024 * 1024:  # 100MB
        return BotClient
    else:
        return PremiumClient
