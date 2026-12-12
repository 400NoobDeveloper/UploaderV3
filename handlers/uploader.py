import asyncio
import os
import re
from typing import Optional

from pyrogram import filters
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message, CallbackQuery

from core.client import BotClient, get_upload_client
from core.config import config
from core.dbmain import is_banned, get_user_settings
from handlers.download import downloader
from handlers.toolkits import (
    humanbytes,
    generate_thumbnail,
    run_ffmpeg,
    safe_mkdir,
    safe_remove,
    cleanup_temp_files,
)
from handlers.resolver import resolver


class Uploader:
    def __init__(self, bot_client: BotClient):
        self.bot_client = bot_client
        self._semaphore = asyncio.Semaphore(config.MAX_CONCURRENT_TASKS)
        self._user_tasks: dict[int, asyncio.Task] = {}
        self._active_tasks = 0
        self._lock = asyncio.Lock()

    async def handle_message(self, message: Message) -> None:
        if await is_banned(message.from_user.id):
            await message.reply("You are banned from using this bot.")
            return

        text = message.text or ""
        if not text:
            if message.document and message.document.file_name.endswith(".txt"):
                text = await message.download()
                if text:
                    await self._process_links(message, text)
                return
            await message.reply("Please send download links or a .txt file with links.")
            return

        await self._process_links(message, text)

    async def _process_links(self, message: Message, text: str) -> None:
        try:
            items = await resolver.resolve(text)
            if not items:
                await message.reply("No valid links found.")
                return

            async with self._semaphore:
                async with self._lock:
                    if self._active_tasks >= config.MAX_CONCURRENT_TASKS:
                        await message.reply("Too many tasks running. Please wait.")
                        return
                    self._active_tasks += 1

                task = asyncio.create_task(self._upload_single(message, items[0]))
                self._user_tasks[message.from_user.id] = task

                await message.reply("Processing...")
                await task

                async with self._lock:
                    self._active_tasks -= 1
                    del self._user_tasks[message.from_user.id]

        except Exception as e:
            await message.reply(f"Error: {str(e)}")
            async with self._lock:
                self._active_tasks -= 1
                if message.from_user.id in self._user_tasks:
                    del self._user_tasks[message.from_user.id]

    async def _upload_single(self, message: Message, item: dict) -> None:
        try:
            settings = await get_user_settings(message.from_user.id)
            output_path = os.path.join(config.DOWNLOAD_DIR, item["name"])
            await safe_mkdir(config.DOWNLOAD_DIR)

            await downloader.set_progress_callback(
                lambda d, t: message.edit_text(f"{await downloader._report_progress(output_path, d)}")
            )

            await downloader.download(item["url"], output_path, item["headers"])

            file_size = item["size"]
            client = await get_upload_client(file_size)

            if settings["split_files"] and file_size > config.SPLIT_SIZE * 1024 * 1024 * 1024:
                await self._split_and_upload(message, output_path, client, settings)
            else:
                await self._upload_file(message, output_path, client, settings)

            await safe_remove(output_path)
            await cleanup_temp_files()

        except Exception as e:
            await message.reply(f"Upload failed: {str(e)}")
            await safe_remove(output_path)
            await cleanup_temp_files()
        finally:
            await downloader.set_progress_callback(None)

    async def _split_and_upload(self, message: Message, output_path: str, client, settings) -> None:
        temp_parts = []
        try:
            parts = await self._split_file(output_path, settings["filename_prefix"], settings["filename_suffix"])
            for i, part in enumerate(parts):
                await safe_mkdir(config.DOWNLOAD_DIR)
                await self._upload_file(message, part, client, settings)
                temp_parts.append(part)

            await safe_remove(output_path)
            for part in temp_parts:
                await safe_remove(part)

        except Exception as e:
            await message.reply(f"Split upload failed: {str(e)}")
            for part in temp_parts:
                await safe_remove(part)
        finally:
            await cleanup_temp_files()

    async def _split_file(self, input_path: str, prefix: str, suffix: str) -> list[str]:
        parts = []
        size = os.path.getsize(input_path)
        chunk_size = config.SPLIT_SIZE * 1024 * 1024 * 1024
        base_name = os.path.splitext(input_path)[0]
        ext = os.path.splitext(input_path)[1]

        for i in range(0, size, chunk_size):
            part_name = f"{prefix}{base_name}.part{i//chunk_size + 1}{suffix}{ext}"
            await run_ffmpeg(f" -ss {i/chunk_size} -i {input_path} -c copy -y {part_name}")
            parts.append(part_name)
        return parts

    async def _upload_file(self, message: Message, file_path: str, client, settings) -> None:
        file_size = os.path.getsize(file_path)
        mime_type = self._guess_mime(file_path)
        is_video = mime_type.startswith("video/")
        is_audio = mime_type.startswith("audio/")

        thumbnail = None
        if is_video:
            thumbnail = await generate_thumbnail(file_path)

        caption = settings["caption_template"].replace("{filename}", os.path.basename(file_path)).replace("{size}", humanbytes(file_size))
        filename = settings["filename_prefix"] + os.path.basename(file_path) + settings["filename_suffix"]

        if is_video:
            if settings["upload_as_video"]:
                await client.send_video(
                    message.chat.id,
                    video=file_path,
                    caption=caption,
                    thumb=thumbnail,
                    supports_streaming=True,
                )
            else:
                await client.send_document(
                    message.chat.id,
                    document=file_path,
                    caption=caption,
                    thumb=thumbnail,
                )
        elif is_audio:
            if settings["upload_as_audio"]:
                await client.send_audio(
                    message.chat.id,
                    audio=file_path,
                    caption=caption,
                )
            else:
                await client.send_document(
                    message.chat.id,
                    document=file_path,
                    caption=caption,
                )
        else:
            await client.send_document(
                message.chat.id,
                document=file_path,
                caption=caption,
            )

    def _guess_mime(self, path: str) -> str:
        ext = os.path.splitext(path)[1].lower()
        mime_map = {
            ".mp4": "video/mp4",
            ".avi": "video/x-msvideo",
            ".mkv": "video/x-matroska",
            ".mov": "video/quicktime",
            ".mp3": "audio/mpeg",
            ".wav": "audio/wav",
            ".flac": "audio/flac",
        }
        return mime_map.get(ext, "application/octet-stream")

    async def cancel_task(self, query: CallbackQuery) -> None:
        user_id = query.from_user.id
        if user_id in self._user_tasks:
            self._user_tasks[user_id].cancel()
            del self._user_tasks[user_id]
            await query.message.edit_text("Task cancelled.")


uploader = Uploader(BotClient(config.BOT_TOKEN))
