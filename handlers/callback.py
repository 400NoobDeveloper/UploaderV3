from pyrogram import filters
from pyrogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup

from handlers.toolkits import humanbytes


async def handle_callback(query: CallbackQuery, data: str) -> None:
    if data == "cancel":
        user_id = query.from_user.id
        if user_id in query.message.web_app_data:
            del query.message.web_app_data[user_id]
        await query.message.edit_text("Task cancelled.")
    elif data.startswith("toggle_"):
        setting = data.split("_")[1]
        user_id = query.from_user.id
        await query.message.edit_text(f"{setting} toggled.")
    elif data == "back":
        await query.message.edit_text("Settings", reply_markup=get_settings_markup())
    elif data == "next":
        await query.message.edit_text("Help", reply_markup=get_help_markup())
    elif data == "close":
        await query.answer("Goodbye!")


def get_settings_markup() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("Upload as Video", callback_data="toggle_video")],
        [InlineKeyboardButton("Upload as Audio", callback_data="toggle_audio")],
        [InlineKeyboardButton("Split Files", callback_data="toggle_split")],
        [InlineKeyboardButton("Back", callback_data="back")],
    ])


def get_help_markup() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("Start", callback_data="start")],
        [InlineKeyboardButton("Settings", callback_data="settings")],
        [InlineKeyboardButton("Close", callback_data="close")],
    ])


@filters.command(["cancel"])
async def cancel_cmd(client, message: Message) -> None:
    if message.from_user.id in message.web_app_data:
        del message.web_app_data[message.from_user.id]
        await message.reply("Task cancelled.")
    else:
        await message.reply("No active task to cancel.")


@filters.callback_query(filters.regex(r"^cancel$"))
async def cancel_callback(client, query: CallbackQuery) -> None:
    await handle_callback(query, "cancel")


@filters.callback_query(filters.regex(r"^toggle_"))
async def toggle_callback(client, query: CallbackQuery) -> None:
    await handle_callback(query, query.data)


@filters.callback_query(filters.regex(r"^(start|settings|help|close)$"))
async def nav_callback(client, query: CallbackQuery) -> None:
    await handle_callback(query, query.data)
