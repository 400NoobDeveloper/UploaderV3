import asyncio
import re
from urllib.parse import urlparse, unquote
from aiohttp import ClientSession, TCPConnector

from core.config import config


class LinkResolver:
    def __init__(self):
        self.session = None

    async def initialize(self) -> None:
        if self.session is None:
            self.session = ClientSession(connector=TCPConnector(ssl=False))

    async def close(self) -> None:
        if self.session:
            await self.session.close()

    async def resolve(self, text: str) -> list[dict]:
        await self.initialize()
        lines = text.strip().split("\n")
        items = []
        for line in lines:
            line = line.strip()
            if not line:
                continue
            parsed = await self._parse_line(line)
            if parsed:
                items.append(parsed)
        return items

    async def _parse_line(self, line: str) -> dict | None:
        parts = line.split("|")
        url = parts[0].strip()
        if not url.startswith(("http://", "https://")):
            return None

        custom_name = None
        headers = {}

        if len(parts) > 1:
            remaining = parts[1].strip()
            if " " in remaining:
                custom_name, headers_str = remaining.split(" ", 1)
                custom_name = custom_name.strip()
                for kv in headers_str.split(","):
                    if "=" in kv:
                        k, v = kv.split("=", 1)
                        headers[k.strip()] = v.strip()

        if not custom_name:
            custom_name = await self._get_filename(url)

        size = await self._get_size(url)
        if size is None:
            return None

        return {
            "url": url,
            "name": custom_name,
            "size": size,
            "headers": headers,
        }

    async def _get_filename(self, url: str) -> str:
        parsed = urlparse(url)
        path = unquote(parsed.path)
        filename = os.path.basename(path)
        if not filename:
            ext = os.path.splitext(url)[1]
            if ext:
                filename = f"file{ext}"
            else:
                filename = "file"
        filename = self._sanitize_filename(filename)
        return filename

    async def _get_size(self, url: str) -> int | None:
        try:
            async with self.session.head(url, allow_redirects=True, timeout=10) as resp:
                if resp.status == 200:
                    return int(resp.headers.get("Content-Length", 0))
        except Exception:
            pass
        try:
            async with self.session.get(url, allow_redirects=True, timeout=10, headers={"Range": "bytes=0-0"}) as resp:
                if resp.status == 206:
                    return int(resp.headers.get("Content-Range", 0).split("-")[1])
                elif resp.status == 200:
                    return int(resp.headers.get("Content-Length", 0))
        except Exception:
            pass
        return None

    def _sanitize_filename(self, name: str) -> str:
        name = re.sub(r'[<>:"/\\|?*]', "", name)
        name = name.strip()
        if not name:
            name = "file"
        if len(name) > 200:
            name = name[:197] + "..."
        if not any(c.isalnum() for c in name):
            name = "file"
        return name


resolver = LinkResolver()
