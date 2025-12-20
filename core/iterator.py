from ijson import items


import os
from typing_extensions import Self


import asyncio, discord, ijson
from discord.errors import HTTPException
from typing import Any, BinaryIO, Generator, List
from discord.utils import MISSING
from discord import TextChannel, Webhook

import config
from core.types import Message
from logger import Logger


class ArchiveDirectoryNotFound(Exception):
    pass

class NoArchiveChannelStream(Exception):
    pass

class NoArchiveChannelID(Exception):
    pass

class InvalidArchivedChannelID(Exception):
    pass

class ChannelNotArchived(Exception):
    pass



class ArchivedChannelIterator:
    def __init__(self, channel_id: int, start_message_id: int | None = None) -> None:
        self.logger = Logger()

        if not config.archive_directory:
            raise ArchiveDirectoryNotFound()

        if not channel_id:
            raise NoArchiveChannelID()

        # Params
        self.channel_id: int = channel_id
        self.start_message_id: int | None = start_message_id

        # Load corresponding channel file
        self.channel_filename: str = self.__find_channel_filename(channel_id)
        self.channel_path: str = os.path.join(config.archive_directory, self.channel_filename)
        self.__channel_stream: BinaryIO = open(self.channel_path, "rb")


    def __iter__(self) -> Generator[Message, Any, None]:
        if not self.__channel_stream:
            raise NoArchiveChannelStream()

        skip_to: int | None = self.start_message_id
        
        for raw_message in  ijson.items(self.__channel_stream, "messages.item"):
            if skip_to and int(raw_message["id"]) != self.start_message_id:
                continue
            else: skip_to = None
            
            yield Message(**raw_message)
        
        self.__cleanup()


    def __find_channel_filename(self, channel_id:int) -> str:
        for filename in os.listdir(config.archive_directory):
            if str(channel_id) in filename:
                return filename
        raise ChannelNotArchived()


    def __cleanup(self) -> None:
        if not self.__channel_stream:
            raise NoArchiveChannelStream()
        
        self.__channel_stream.close()
        del self.__channel_stream