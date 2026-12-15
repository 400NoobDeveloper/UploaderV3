from pyrogram import Client, filters
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton

from core.dbmain import MongoDBManager


# ---- Inline markup (self-contained) ----
def get_settings_markup() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🎬 Upload as Video", callback_data="uset:video")],
        [InlineKeyboardButton("🎧 Upload as Audio", callback_data="uset:audio")],
        [InlineKeyboardButton("✂️ Toggle Split", callback_data="uset:split")],
    ])


def get_help_markup() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📖 Help", callback_data="help")],
        [InlineKeyboardButton("⚙️ Settings", callback_data="settings")],
    ])


# ---- Defaults (used when a user has no row yet) ----
DEFAULT_USER_SETTINGS = {
    "upload_as_video": False,
    "upload_as_audio": False,
    "split_files": True,
    "caption_template": "{filename}",
    "filename_prefix": "",
    "filename_suffix": "",
}


def _db() -> MongoDBManager:
    # Fresh manager per call; motor clients are cheap and async-safe.
    return MongoDBManager()


async def _get_settings(user_id: int) -> dict:
    db = _db()
    settings = await db.get_user_settings(user_id)
    merged = dict(DEFAULT_USER_SETTINGS)
    if settings:
        merged.update({k: v for k, v in settings.items() if k != "_id"})
    return merged


async def _update_setting(user_id: int, key: str, value) -> bool:
    db = _db()
    return await db.update_user_settings(user_id, {key: value})


@Client.on_message(filters.command("usettings"))
async def usettings_cmd(client, message: Message) -> None:
    if message.from_user is None:
        return

    user_id = message.from_user.id
    settings = await _get_settings(user_id)

    text = "**Your Settings:**\n\n"
    text += f"• Upload as Video: {settings['upload_as_video']}\n"
    text += f"• Upload as Audio: {settings['upload_as_audio']}\n"
    text += f"• Split Files: {settings['split_files']}\n"
    text += f"• Caption Template: `{settings['caption_template']}`\n"
    text += f"• Filename Prefix: `{settings['filename_prefix']}`\n"
    text += f"• Filename Suffix: `{settings['filename_suffix']}`\n"

    await message.reply(text, reply_markup=get_settings_markup())


# ---- Callback handlers for the buttons above ----
@Client.on_callback_query(filters.regex(r"^uset:(video|audio|split)$"))
async def usettings_toggle_cb(client, query) -> None:
    user_id = query.from_user.id
    field = query.data.split(":", 1)[1]

    key_map = {
        "video": "upload_as_video",
        "audio": "upload_as_audio",
        "split": "split_files",
    }
    key = key_map[field]

    current = await _get_settings(user_id)
    new_value = not bool(current.get(key, False))
    await _update_setting(user_id, key, new_value)

    await query.answer(f"{key} → {new_value}")

    updated = await _get_settings(user_id)
    text = "**Your Settings:**\n\n"
    text += f"• Upload as Video: {updated['upload_as_video']}\n"
    text += f"• Upload as Audio: {updated['upload_as_audio']}\n"
    text += f"• Split Files: {updated['split_files']}\n"
    text += f"• Caption Template: `{updated['caption_template']}`\n"
    text += f"• Filename Prefix: `{updated['filename_prefix']}`\n"
    text += f"• Filename Suffix: `{updated['filename_suffix']}`\n"

    await query.message.edit_text(text, reply_markup=get_settings_markup())
