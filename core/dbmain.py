from motor.motor_asyncio import AsyncIOMotorClient


async def get_motor_client() -> AsyncIOMotorClient:
    client = AsyncIOMotorClient(config.MONGO_URI)
    db = client[config.DB_NAME]
    return client, db


async def add_user(user_id: int) -> bool:
    client, db = await get_motor_client()
    collection = db.users
    result = await collection.update_one(
        {"user_id": user_id},
        {"$set": {"user_id": user_id, "is_banned": False}},
        upsert=True,
    )
    return result.upserted_id is not None


async def get_user(user_id: int) -> dict:
    client, db = await get_motor_client()
    collection = db.users
    user = await collection.find_one({"user_id": user_id})
    return user if user else {"user_id": user_id, "is_banned": False}


async def get_user_settings(user_id: int) -> dict:
    client, db = await get_motor_client()
    collection = db.settings
    settings = await collection.find_one({"user_id": user_id})
    if settings is None:
        return {
            "user_id": user_id,
            "upload_as_video": False,
            "upload_as_audio": False,
            "caption_template": "{filename} - Uploaded via DiskwalaV1",
            "filename_prefix": "",
            "filename_suffix": "",
            "split_files": False,
            "custom_thumbnail": None,
        }
    return settings


async def update_user_setting(
    user_id: int,
    setting_name: str,
    value,
) -> bool:
    client, db = await get_motor_client()
    collection = db.settings
    result = await collection.update_one(
        {"user_id": user_id},
        {"$set": {setting_name: value}},
        upsert=True,
    )
    return result.modified_count > 0 or result.upserted_id is not None


async def ban_user(user_id: int) -> bool:
    client, db = await get_motor_client()
    collection = db.users
    result = await collection.update_one(
        {"user_id": user_id},
        {"$set": {"is_banned": True}},
    )
    return result.modified_count > 0


async def unban_user(user_id: int) -> bool:
    client, db = await get_motor_client()
    collection = db.users
    result = await collection.update_one(
        {"user_id": user_id},
        {"$set": {"is_banned": False}},
    )
    return result.modified_count > 0


async def is_banned(user_id: int) -> bool:
    user = await get_user(user_id)
    return user.get("is_banned", False)


async def total_users() -> int:
    client, db = await get_motor_client()
    return await db.users.count_documents({})


async def all_user_ids() -> list[int]:
    client, db = await get_motor_client()
    return [user["user_id"] async for user in db.users.find({})]


async def get_bot_settings(setting_name: str) -> any:
    client, db = await get_motor_client()
    collection = db.settings
    settings = await collection.find_one({"user_id": -1})
    if settings is None:
        return None
    return settings.get(setting_name)


async def set_bot_setting(setting_name: str, value) -> bool:
    client, db = await get_motor_client()
    collection = db.settings
    result = await collection.update_one(
        {"user_id": -1},
        {"$set": {setting_name: value}},
        upsert=True,
    )
    return result.modified_count > 0 or result.upserted_id is not None
