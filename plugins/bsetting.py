from pyrogram import Client, filters
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton

from core.config import config
from core.dbmain import MongoDBManager


# ---- Inline markup (self-contained) ----
def get_bot_settings_markup() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("👥 User Count", callback_data="bset:users")],
        [InlineKeyboardButton("🔄 Refresh", callback_data="bset:refresh")],
    ])


def _is_admin(user_id: int) -> bool:
    admins = [config.OWNER_ID, *getattr(config, "ADMINS", [])]
    return user_id in admins


def _db() -> MongoDBManager:
    return MongoDBManager()


async def _user_count() -> int:
    db = _db()
    users = await db.get_all_users()
    return len(users)


def _settings_text(user_count: int) -> str:
    text = "**Bot Settings:**\n\n"
    text += f"• Total Users: {user_count}\n"
    text += f"• Max Concurrent Tasks: {config.MAX_CONCURRENT_TASKS}\n"
    text += f"• Split Size: {config.SPLIT_SIZE} GB\n"
    text += f"• Segments: {config.SEGMENTS}\n"
    text += f"• Owner ID: `{config.OWNER_ID}`\n"
    return text


@Client.on_message(filters.command("bsetting"))
async def bsetting_cmd(client, message: Message) -> None:
    if message.from_user is None:
        return
    if not _is_admin(message.from_user.id):
        await message.reply("This command is only for admins.")
        return

    count = await _user_count()
    await message.reply(_settings_text(count), reply_markup=get_bot_settings_markup())


@Client.on_callback_query(filters.regex(r"^bset:(users|refresh)$"))
async def bsetting_cb(client, query) -> None:
    if not _is_admin(query.from_user.id):
        await query.answer("Admins only.", show_alert=True)
        return

    count = await _user_count()
    await query.answer("Refreshed")
    await query.message.edit_text(
        _settings_text(count),
        reply_markup=get_bot_settings_markup(),
    )
