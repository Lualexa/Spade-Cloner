from datetime import datetime
import os

import config


def timestamp_to_datetime(timestamp: str) -> datetime:
    return datetime.strptime(timestamp, "%Y-%m-%dT%H:%M:%S.%f%z")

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