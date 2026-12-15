#!/usr/bin/env python3
"""
Uploader Class - Telegram file upload functionality
"""

from typing import Any, Dict, List, Optional, Tuple
from telethon import TelegramClient
from core.config import Config
import logging
import os
from pathlib import Path
from datetime import datetime

logger = logging.getLogger(__name__)


class Uploader:
    """Handles file uploads to Telegram"""
    
    def __init__(self, bot_token: str):
        self.token = bot_token
        self.client = TelegramClient('session', bot_token)
        self.max_file_size = 50 * 1024 * 1024  # 50MB
        self.uploaded_files = []
        
    async def connect(self):
        """Connect to Telegram"""
        try:
            await self.client.start()
            logger.info("Connected to Telegram")
            return True
        except Exception as e:
            logger.error(f"Failed to connect: {e}")
            return False
    
    async def disconnect(self):
        """Disconnect from Telegram"""
        try:
            await self.client.close()
            logger.info("Disconnected from Telegram")
        except Exception as e:
            logger.error(f"Error disconnecting: {e}")
    
    async def upload_file(
        self,
        file_path: str,
        chat_id: int,
        caption: Optional[str] = None,
        filename: Optional[str] = None,
        timeout: int = 60
    ) -> Optional[Any]:
        """Upload a file to Telegram"""
        try:
            # Check file size
            file_size = os.path.getsize(file_path)
            if file_size > self.max_file_size:
                raise ValueError(f"File too large: {file_size} bytes")
            
            # Open file
            with open(file_path, 'rb') as f:
                file = await self.client.upload_file(
                    file,
                    caption=caption,
                    filename=filename
                )
            
            # Upload to Telegram
            message = await self.client.send_file(
                chat_id,
                file,
                caption=caption,
                filename=filename,
                progress_callback=self._progress_callback,
                timeout=timeout
            )
            
            self.uploaded_files.append({
                'file_path': file_path,
                'message_id': message.id,
                'file_size': file_size,
                'upload_time': datetime.now()
            })
            
            return message
            
        except Exception as e:
            logger.error(f"Failed to upload file: {e}")
            return None
    
    async def upload_multiple_files(
        self,
        file_paths: List[str],
        chat_id: int,
        batch_size: int = 10
    ) -> List[Any]:
        """Upload multiple files"""
        messages = []
        
        for i, file_path in enumerate(file_paths):
            try:
                message = await self.upload_file(
                    file_path,
                    chat_id,
                    caption=f"Uploading file {i+1}/{len(file_paths)}"
                )
                if message:
                    messages.append(message)
                    
                # Progress update
                progress = (i + 1) / len(file_paths) * 100
                logger.info(f"Upload progress: {progress:.1f}%")
                
            except Exception as e:
                logger.error(f"Failed to upload {file_path}: {e}")
                continue
        
        return messages
    
    async def upload_from_url(
        self,
        url: str,
        chat_id: int,
        timeout: int = 60
    ) -> Optional[Any]:
        """Upload file from URL"""
        try:
            # Download file from URL
            import requests
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            
            # Save temporary file
            temp_path = f"/tmp/download_{hash(url)}.bin"
            with open(temp_path, 'wb') as f:
                f.write(response.content)
            
            # Upload file
            message = await self.upload_file(
                temp_path,
                chat_id,
                filename=f"download_{hash(url)}.bin"
            )
            
            # Clean up temp file
            os.remove(temp_path)
            
            return message
            
        except Exception as e:
            logger.error(f"Failed to upload from URL: {e}")
            return None
    
    def _progress_callback(self, current: int, total: int):
        """Progress callback for file upload"""
        if total > 0:
            progress = (current / total) * 100
            logger.info(f"Upload progress: {progress:.1f}%")
    
    def get_uploaded_files(self) -> List[Dict[str, Any]]:
        """Get list of uploaded files"""
        return self.uploaded_files
    
    def get_upload_stats(self) -> Dict[str, Any]:
        """Get upload statistics"""
        return {
            'total_uploaded': len(self.uploaded_files),
            'total_size': sum(
                f['file_size'] for f in self.uploaded_files
            )
        }


class UploadManager:
    """Manages file uploads"""
    
    def __init__(self, bot_token: str):
        self.uploader = Uploader(bot_token)
        self.uploaded_files = []
        self.max_retries = 3
        
    async def upload_with_retry(
        self,
        file_path: str,
        chat_id: int,
        caption: Optional[str] = None
    ) -> Optional[Any]:
        """Upload file with retry logic"""
        for attempt in range(self.max_retries):
            try:
                message = await self.uploader.upload_file(
                    file_path,
                    chat_id,
                    caption=caption
                )
                
                if message:
                    self.uploaded_files.append(message)
                    return message
                
            except Exception as e:
                logger.error(f"Attempt {attempt+1} failed: {e}")
                if attempt == self.max_retries - 1:
                    raise
        
        return None
    
    def get_max_file_size(self) -> int:
        """Get maximum allowed file size"""
        return self.uploader.max_file_size
    
    async def bulk_upload(self, files: List[str], chat_id: int):
        """Upload multiple files"""
        messages = []
        for file_path in files:
            message = await self.upload_with_retry(
                file_path,
                chat_id
            )
            if message:
                messages.append(message)
        return messages
