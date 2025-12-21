import os
from pydantic import BaseModel
from typing_extensions import Self

from datetime import datetime

import asyncio, discord, ijson
from discord.errors import HTTPException
from typing import Any, BinaryIO, Generator, List
from discord.utils import MISSING
from discord import TextChannel, Webhook

import config
from core import utils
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

class ArchiveStatisticsError(Exception):
    pass

class ArchiveLoadingFaied(Exception):
    pass


class IterStatsType(BaseModel):
    start_time: datetime | None = None
    end_time:   datetime | None = None

    messages_skipped: int
    messages_processed: int
    messages_blacklisted: int


class ArchivedMessageIterator:
    def __init__(self,
        channel_id: int,
        start_message_id: int | None = None,
        limit: int | None = None,
        remove_blacklisted: bool = True,
    ) -> None:
        self.logger = Logger()

        if not config.archive_directory:
            raise ArchiveDirectoryNotFound()

        if not channel_id:
            raise NoArchiveChannelID()

        # Params
        self.channel_id: int = channel_id
        self.start_message_id: int | None = start_message_id
        self.limit: int | None = limit
        self.remove_blacklisted: bool = remove_blacklisted
        
        # Metadata
        self.guild_id: int
        self.guild_name: str
        self.channel_name: str
        self.channel_category: str
        self.exported_at: datetime

        # Statistics
        self.statistics: IterStatsType

        # Load corresponding channel file
        self.channel_filename: str = self.__find_channel_filename(channel_id)
        self.channel_path: str = os.path.join(config.archive_directory, self.channel_filename)
        self.__channel_stream: BinaryIO = open(self.channel_path, "rb")

        # Load metadata
        self.__load_metadata()



    def __load_metadata(self):
        
        if not self.__channel_stream:
            raise NoArchiveChannelStream()

        for prefix, event, value in ijson.parse(self.__channel_stream):
            # Message array block found, break out for message iterator to continue
            if prefix == "messages" and event == "start_array":
                break
            
            if prefix == "guild.id" and event == "string":
                self.guild_id = int(value)

            elif prefix == "guild.name" and event == "string":
                self.guild_name = value

            elif prefix == "channel.name" and event == "string":
                self.channel_name = value

            elif prefix == "channel.category" and event == "string":
                self.channel_category = value

            elif prefix == "exportedAt" and event == "string":
                self.exported_at = datetime.fromisoformat(value.split(".")[0])
        
        # Rewing file pointer for iteration :3
        self.__channel_stream.seek(0)

        if not self.channel_name or not self.guild_id or not self.guild_name or not self.exported_at:
            raise ArchiveLoadingFaied()


    def __iter__(self) -> Generator[Message, Any, None]:
        if not self.__channel_stream:
            raise NoArchiveChannelStream()
        
        self.statistics = IterStatsType(
            start_time=datetime.now(),
            end_time=None,
            messages_skipped=0,
            messages_processed=0,
            messages_blacklisted=0,
        )

        skip_to: int | None = self.start_message_id
        
        try:
            for raw_message in ijson.items(self.__channel_stream, "messages.item"):
                if self.limit and self.statistics.messages_processed >= self.limit:
                    break
                if skip_to and int(raw_message["id"]) != self.start_message_id:
                    self.statistics.messages_skipped += 1
                    continue
                else: skip_to = None
                
                message = Message(**raw_message)
                self.statistics.messages_processed += 1

                # Ignore blacklisted messages
                if self.remove_blacklisted and message.is_blacklisted():
                    self.logger.info(f"Skipping message ID {message.id}: blacklisted contents")
                    self.statistics.messages_blacklisted += 1
                    continue

                yield message
        finally:
            self.statistics.end_time = datetime.now()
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