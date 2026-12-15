from pyrogram import filters
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton


def get_settings_markup() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("⚙️ User Settings", callback_data="usettings")],
        [InlineKeyboardButton("🛠 Bot Settings", callback_data="bsettings")],
    ])


def get_help_markup() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📖 Help", callback_data="help")],
        [InlineKeyboardButton("⚙️ Settings", callback_data="settings")],
    ])


START_TEXT = """
👋 Welcome to **DiskwalaV1**!

Send me download links to upload files to Telegram.

**Commands:**
/start - Start the bot
/help - Show help
/settings - View settings
"""

HELP_TEXT = """
**Available Commands:**

/start - Start the bot
/help - Show this help message
/settings - View your settings
/usettings - Manage per-user preferences
/bsetting - Admin-only bot configuration

**Features:**
- Upload files from URLs
- Split large files automatically
- Custom thumbnails and captions
- Video/audio/document upload modes
"""


@filters.command(["start", "help"])
async def start_cmd(client, message: Message) -> None:
    await message.reply(START_TEXT, reply_markup=get_help_markup())


@filters.command("settings")
async def settings_cmd(client, message: Message) -> None:
    await message.reply("Settings", reply_markup=get_settings_markup())
