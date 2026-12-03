from typing import Any


import asyncio
from datetime import datetime
import os
import re

from discord.ext.commands import CommandInvokeError

import config
from logger import Logger

logger = Logger()

URL_WRAP_REGEX = re.compile(r"(https?://[^\s<>]+)")


def timestamp_to_datetime(timestamp: str) -> datetime:
    try:
        return datetime.strptime(timestamp, "%Y-%m-%dT%H:%M:%S.%f%z")
    except ValueError:
        return datetime.fromisoformat(timestamp)


def get_archived_channels() -> list[int]:
    channels: list[int] = []
    for filename in os.listdir(config.archive_directory):
        if not filename.endswith(".json"):
            continue

        channel_id = ""
        for char in filename[filename.index("[")+1:]:
            if char == "]":
                channels.append(int(channel_id))
                break
            channel_id += char

    return channels

def get_image_type(path: str) -> str:
    try:
        with open(path, "rb") as f:
            header = f.read(12)
    except FileNotFoundError:
        return ""


    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    elif header.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    elif header[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    elif header.startswith(b"BM"):
        return "bmp"
    elif header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        return "webp"
    else:
        return "png" # and pray that discord handles it


def wrap_url(text: str) -> str:
    return URL_WRAP_REGEX.sub(r"<\1>", text)

async def retry_if_timed_out(async_action, *args, **kwargs) -> Any | None:
    success = False
    while not success:
        try:
            return await async_action(*args, **kwargs)
        except (asyncio.TimeoutError, CommandInvokeError) as err:
            logger.warning("API request timed out.. waiting 10 seconds")
            await asyncio.sleep(10)
        else: success = True