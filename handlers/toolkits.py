import asyncio
import os
import shutil
import tempfile
from typing import Optional

import aiohttp
from aiofiles import open as aopen
from aiofiles.os import remove as aremove, mkdir as amkdir, rmdir as armdir
from PIL import Image
from hachoir.parser import createParser
from hachoir.metadata import extractMetadata
from hachoir.metadata.ffmpeg import extractMetadataFFmpeg
from pyrogram.types import Message

from core.config import config


def humanbytes(size: int) -> str:
    if size == 0:
        return "0 Bytes"
    units = ["Bytes", "KB", "MB", "GB", "TB"]
    i = 0
    while size >= 1024 and i < len(units) - 1:
        size /= 1024
        i += 1
    return f"{size:.2f} {units[i]}"


def human_time(seconds: float) -> str:
    if seconds < 60:
        return f"{int(seconds)}s"
    elif seconds < 3600:
        mins = int(seconds / 60)
        secs = int(seconds % 60)
        return f"{mins}m {secs}s"
    else:
        hours = int(seconds / 3600)
        mins = int((seconds % 3600) / 60)
        return f"{hours}h {mins}m"


async def build_progress_bar(downloaded: int, total: int) -> str:
    percent = (downloaded / total) * 100 if total > 0 else 100
    filled = int(40 * percent / 100)
    empty = 40 - filled
    bar = "█" * filled + "░" * empty
    return f"[{bar}] {percent:.1f}% | {humanbytes(downloaded)} / {humanbytes(total)}"


async def safe_mkdir(path: str) -> None:
    try:
        await amkdir(path, exist_ok=True)
    except Exception:
        pass


async def safe_rmdir(path: str) -> None:
    try:
        await armdir(path)
    except FileNotFoundError:
        pass
    except Exception:
        pass


async def safe_remove(path: str) -> None:
    try:
        await aremove(path)
    except FileNotFoundError:
        pass
    except Exception:
        pass


async def cleanup_temp_files() -> None:
    download_dir = config.DOWNLOAD_DIR
    if os.path.exists(download_dir):
        for item in os.listdir(download_dir):
            item_path = os.path.join(download_dir, item)
            if os.path.isfile(item_path):
                await safe_remove(item_path)
            elif os.path.isdir(item_path):
                await safe_rmdir(item_path)


async def get_thumbnail_frame(video_path: str, frame_time: float = 1.0) -> Optional[Image.Image]:
    try:
        metadata = extractMetadataFFmpeg(video_path)
        if metadata is not None:
            duration = metadata.get("duration")
            if duration:
                frame_time = min(frame_time, duration / 2)
        else:
            duration = 1.0
        frame_time = max(0.5, frame_time)
        process = asyncio.create_subprocess_exec(
            "ffmpeg",
            "-ss", str(frame_time),
            "-i", video_path,
            "-vframes", "1",
            "-vf", "scale=512:-1",
            "-y",
            "-f", "png",
            "-",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await process.communicate()
        if process.returncode == 0 and stdout:
            image_data = Image.open(io.BytesIO(stdout))
            return image_data
    except Exception:
        pass
    return None


import io


async def generate_thumbnail(video_path: str) -> Optional[Image.Image]:
    thumbnail = await get_thumbnail_frame(video_path)
    if thumbnail is None:
        try:
            metadata = extractMetadata(video_path)
            if metadata is not None:
                duration = metadata.get("duration")
                if duration:
                    frame_time = duration / 2
                else:
                    frame_time = 1.0
            else:
                frame_time = 1.0
            process = asyncio.create_subprocess_exec(
                "ffmpeg",
                "-ss", str(frame_time),
                "-i", video_path,
                "-vframes", "1",
                "-vf", "scale=512:-1",
                "-y",
                "-f", "png",
                "-",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await process.communicate()
            if process.returncode == 0 and stdout:
                image_data = Image.open(io.BytesIO(stdout))
                return image_data
        except Exception:
            pass
    return None


async def run_ffmpeg(input_path: str, output_path: str, *args) -> bool:
    try:
        process = await asyncio.create_subprocess_exec(
            "ffmpeg",
            "-y",
            *args,
            input_path,
            output_path,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        await process.wait()
        return process.returncode == 0
    except Exception:
        return False


async def health_server():
    server = None
    stop_event = asyncio.Event()

    async def handler(request):
        if stop_event.is_set():
            return web.Response(text="Server stopped", status=503)
        return web.Response(text="OK")

    async def start():
        nonlocal server
        app = web.Application()
        app.router.add_get("/", handler)
        server = web.AppRunner(app)
        await server.setup()
        site = web.TCPSite(server, "0.0.0.0", config.PORT)
        await site.start()

    async def stop():
        nonlocal server
        if server:
            await server.cleanup()
            stop_event.set()


import web


health_server_started = False


async def start_health_server() -> None:
    global health_server_started
    if not health_server_started:
        await health_server().start()
        health_server_started = True


async def stop_health_server() -> None:
    await health_server().stop()
    global health_server_started
    health_server_started = False
