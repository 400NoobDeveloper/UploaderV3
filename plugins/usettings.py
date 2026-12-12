from pyrogram import filters
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from core.dbmain import get_user_settings, update_user_setting
from handlers.callback import get_settings_markup


@filters.command("usettings")
async def usettings_cmd(client, message: Message) -> None:
    user_id = message.from_user.id
    settings = await get_user_settings(user_id)

    text = f"**Your Settings:**\n\n"
    text += f"• Upload as Video: {settings['upload_as_video']}\n"
    text += f"• Upload as Audio: {settings['upload_as_audio']}\n"
    text += f"• Split Files: {settings['split_files']}\n"
    text += f"• Caption Template: {settings['caption_template']}\n"
    text += f"• Filename Prefix: {settings['filename_prefix']}\n"
    text += f"• Filename Suffix: {settings['filename_suffix']}\n"

    await message.reply(text, reply_markup=get_settings_markup())
