#!/usr/bin/env python3
"""
MongoDB Database Manager
"""

import motor.motor_asyncio
from typing import Any, Dict, List, Optional
from core.config import Config
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class MongoDBManager:
    """MongoDB Database Manager"""
    
    def __init__(self):
        self.config = Config.get()
        self.client = None
        self.db = None
        self._connect()
    
    def _connect(self):
        """Connect to MongoDB"""
        try:
            self.client = motor.motor_asyncio.AsyncIOMotorClient(self.config['mongo']['uri'])
            self.db = self.client[self.config['mongo']['database']]
            logger.info("Connected to MongoDB successfully")
        except Exception as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
    
    async def _close(self):
        """Close MongoDB connection"""
        if self.client:
            self.client.close()
            logger.info("MongoDB connection closed")
    
    async def create_collection(self, collection_name: str):
        """Create a collection if it doesn't exist"""
        try:
            if collection_name not in self.db.list_collection_names():
                await self.db.create_collection(collection_name)
                logger.info(f"Created collection: {collection_name}")
        except Exception as e:
            logger.error(f"Failed to create collection: {e}")
    
    async def insert_user(self, user_data: Dict[str, Any]):
        """Insert user data"""
        try:
            collection = self.db.get_collection('users')
            result = await collection.insert_one(user_data)
            logger.info(f"Inserted user: {result.inserted_id}")
            return result
        except Exception as e:
            logger.error(f"Failed to insert user: {e}")
            return None
    
    async def get_user(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Get user by ID"""
        try:
            collection = self.db.get_collection('users')
            user = await collection.find_one({'user_id': user_id})
            return user
        except Exception as e:
            logger.error(f"Failed to get user: {e}")
            return None
    
    async def update_user(self, user_id: int, updates: Dict[str, Any]):
        """Update user data"""
        try:
            collection = self.db.get_collection('users')
            result = await collection.update_one(
                {'user_id': user_id},
                {'$set': updates}
            )
            return result.modified_count
        except Exception as e:
            logger.error(f"Failed to update user: {e}")
            return 0
    
    async def ban_user(self, user_id: int, reason: str = "Ban"):
        """Ban a user"""
        try:
            collection = self.db.get_collection('bans')
            await collection.insert_one({
                'user_id': user_id,
                'reason': reason,
                'timestamp': datetime.now(),
                'status': 'active'
            })
            logger.info(f"Banned user: {user_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to ban user: {e}")
            return False
    
    async def unban_user(self, user_id: int) -> bool:
        """Unban a user"""
        try:
            collection = self.db.get_collection('bans')
            result = await collection.update_one(
                {'user_id': user_id},
                {'$set': {'status': 'ban'}}
            )
            return result.modified_count > 0
        except Exception as e:
            logger.error(f"Failed to unban user: {e}")
            return False
    
    async def get_ban_list(self) -> List[Dict[str, Any]]:
        """Get banned users list"""
        try:
            collection = self.db.get_collection('bans')
            users = await collection.find({'status': 'active'}).to_list()
            return users
        except Exception as e:
            logger.error(f"Failed to get banned users: {e}")
            return []
    
    async def get_bot_settings(self) -> Optional[Dict[str, Any]]:
        """Get bot settings"""
        try:
            collection = self.db.get_collection('bot_settings')
            settings = await collection.find_one({})
            return settings
        except Exception as e:
            logger.error(f"Failed to get bot settings: {e}")
            return None
    
    async def update_bot_settings(self, settings: Dict[str, Any]):
        """Update bot settings"""
        try:
            collection = self.db.get_collection('bot_settings')
            await collection.update_one({}, {'$set': settings}, upsert=True)
            logger.info("Updated bot settings")
            return True
        except Exception as e:
            logger.error(f"Failed to update bot settings: {e}")
            return False
    
    async def get_user_settings(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Get user settings"""
        try:
            collection = self.db.get_collection('user_settings')
            settings = await collection.find_one({'user_id': user_id})
            return settings
        except Exception as e:
            logger.error(f"Failed to get user settings: {e}")
            return None
    
    async def update_user_settings(self, user_id: int, settings: Dict[str, Any]):
        """Update user settings"""
        try:
            collection = self.db.get_collection('user_settings')
            await collection.update_one(
                {'user_id': user_id},
                {'$set': settings},
                upsert=True
            )
            logger.info(f"Updated settings for user: {user_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to update user settings: {e}")
            return False
    
    async def delete_user(self, user_id: int):
        """Delete user data"""
        try:
            collection = self.db.get_collection('users')
            await collection.delete_one({'user_id': user_id})
            logger.info(f"Deleted user: {user_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete user: {e}")
            return False
    
    async def get_all_users(self) -> List[Dict[str, Any]]:
        """Get all users"""
        try:
            collection = self.db.get_collection('users')
            users = await collection.find({}).to_list()
            return users
        except Exception as e:
            logger.error(f"Failed to get all users: {e}")
            return []
    
    async def close(self):
        """Close database connection"""
        await self._close()


async def main():
    """Example usage"""
    db = MongoDBManager()
    
    # Insert a user
    user_data = {
        'user_id': 123456789,
        'username': 'test_user',
        'first_name': 'Test User',
        'created_at': '2024-01-01T00:00:00+00:00'
    }
    await db.insert_user(user_data)
    
    # Get user
    user = await db.get_user(123456789)
    print(f"User: {user}")
    
    # Close connection
    await db.close()
