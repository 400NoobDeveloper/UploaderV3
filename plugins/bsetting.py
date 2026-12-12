from pyrogram import filters
from pyrogram.types import InlineKeyboardMarkup

from core.dbmain import (
    ban_user, unban_user, total_users, all_user_ids,
    get_bot_settings, set_bot_setting,
)
from handlers.callback import get_help_markup


@filters.command("bsetting")
async def bsetting_cmd(client, message: Message) -> None:
    if message.from_user.id not in [config.OWNER_ID] + config.ADMINS:
        await message.reply("This command is only for admins.")
        return

    text = f"**Bot Settings:**\n\n"
    text += f"• Total Users: {await total_users()}\n"
    text += f"• Max Concurrent Tasks: {config.MAX_CONCURRENT_TASKS}\n"
    text += f"• Split Size: {config.SPLIT_SIZE} GB\n"

    await message.reply(text)
