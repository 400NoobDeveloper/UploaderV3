import asyncio
import os
from typing import Callable

from aiohttp import ClientSession, TCPConnector
from aiofiles import open as aopen
from aiofiles.os import remove as aremove, rename as arename

from core.config import config


class SegmentedDownloader:
    def __init__(self, session: ClientSession):
        self.session = session
        self._lock = asyncio.Lock()
        self._progress_callback: Callable | None = None
        self._progress_lock = asyncio.Lock()

    async def set_progress_callback(self, callback: Callable) -> None:
        self._progress_callback = callback

    async def download(self, url: str, output_path: str, headers: dict | None = None) -> int:
        await self._lock.acquire()
        try:
            size = await self._get_size(url, headers)
            if size is None:
                raise ValueError("Could not determine file size")

            if size < config.SEGMENTS * 1024 * 1024:
                await self._download_stream(url, output_path, headers)
                return size

            await self._download_segmented(url, output_path, size, headers)
            return size
        finally:
            self._lock.release()

    async def _get_size(self, url: str, headers: dict | None) -> int | None:
        try:
            async with self.session.head(url, allow_redirects=True, timeout=10, headers=headers or {}) as resp:
                if resp.status == 200:
                    return int(resp.headers.get("Content-Length", 0))
        except Exception:
            pass
        try:
            async with self.session.get(url, allow_redirects=True, timeout=10, headers=headers or {}, params={"Range": "bytes=0-0"}) as resp:
                if resp.status == 206:
                    return int(resp.headers.get("Content-Range", 0).split("-")[1])
                elif resp.status == 200:
                    return int(resp.headers.get("Content-Length", 0))
        except Exception:
            pass
        return None

    async def _download_stream(self, url: str, output_path: str, headers: dict | None) -> None:
        temp_path = output_path + ".tmp"
        try:
            async with self.session.get(url, allow_redirects=True, timeout=60, headers=headers or {}) as resp:
                if resp.status != 200:
                    raise ValueError(f"Download failed with status {resp.status}")
                async with aopen(temp_path, "wb") as f:
                    async for chunk in resp.content.iter_chunked(65536):
                        await f.write(chunk)
                        await self._report_progress(temp_path, await f.tell())
            await arename(temp_path, output_path)
        except Exception:
            await aremove(temp_path)
            raise

    async def _download_segmented(self, url: str, output_path: str, size: int, headers: dict | None) -> None:
        temp_path = output_path + ".tmp"
        segments = max(config.SEGMENTS, 1)
        segment_size = size // segments
        offsets = [i * segment_size for i in range(segments)]

        await safe_remove(temp_path)
        await aopen(temp_path, "wb")

        for i in range(segments):
            start = offsets[i]
            end = min(start + segment_size - 1, size - 1) if i < segments - 1 else size - 1
            range_header = f"bytes={start}-{end}"
            headers = headers or {}
            headers["Range"] = range_header

            retries = 3
            for attempt in range(retries):
                try:
                    async with self.session.get(url, allow_redirects=True, timeout=30, headers=headers) as resp:
                        if resp.status == 206:
                            async with aopen(temp_path, "rb+") as f:
                                f.seek(start)
                                async for chunk in resp.content.iter_chunked(65536):
                                    await f.write(chunk)
                                    await self._report_progress(temp_path, await f.tell())
                            break
                except Exception:
                    if attempt == retries - 1:
                        raise
                    await asyncio.sleep(2 ** attempt)

        await aremove(output_path)
        await arename(temp_path, output_path)

    async def _report_progress(self, path: str, downloaded: int) -> None:
        if self._progress_callback:
            try:
                total = await self._get_size_from_path(path)
                if total:
                    await self._progress_callback(downloaded, total)
            except Exception:
                pass

    async def _get_size_from_path(self, path: str) -> int:
        try:
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(None, os.path.getsize, path)
        except Exception:
            return 0


async def safe_remove(path: str) -> None:
    try:
        await aremove(path)
    except FileNotFoundError:
        pass
    except Exception:
        pass


downloader = SegmentedDownloader(ClientSession(connector=TCPConnector(ssl=False)))
