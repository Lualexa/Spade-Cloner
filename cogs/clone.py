from discord.file import File


import os
from typing import Any


from datetime import datetime

from discord import NotFound, TextChannel, PartialMessageable, User, File
from discord.abc import MISSING, Messageable, PrivateChannel
from discord.ext.commands import Bot, ChannelNotFound, ChannelNotReadable, Cog, Context, command, is_owner

import config
from core.types import Message
from logger import Logger

from core.iterator import ArchivedChannelIterator
from core.webhooks import WebhookManager

logger = Logger()

class Clone(Cog):

    def __init__(self, client: Bot):
        self.client = client
        self.logger = Logger()


    @command(name="cloneme")
    async def clone_me(self, ctx:Context):

        output_channel: Messageable = ctx.channel

        # Is channel valid
        if output_channel is None or isinstance(output_channel, PrivateChannel) or isinstance(output_channel, PartialMessageable):
            raise ChannelNotFound(output_channel.id)
        if not isinstance(output_channel, TextChannel):
            raise ChannelNotReadable(output_channel)


        # Setup webhook manager
        manager: WebhookManager = await WebhookManager.new(output_channel, "Message cloning")
       
        # Write messages
        await manager.send(content="teeest :3", username=f"{ctx.author.display_name} V2", avatar_url=ctx.author.display_avatar.url)
        
        # Cleanup
        await manager.cleanup()

        await ctx.message.reply("I cloned you x3", mention_author = False)


    @command(name="clonehere")
    async def clonehere(self, ctx:Context, channel_id: int, limit:int):

        output_channel: Messageable = ctx.channel

        # Is channel valid
        if output_channel is None or isinstance(output_channel, PrivateChannel) or isinstance(output_channel, PartialMessageable):
            raise ChannelNotFound(output_channel.id)
        if not isinstance(output_channel, TextChannel):
            raise ChannelNotReadable(output_channel)


        # Setup webhook manager
        manager: WebhookManager = await WebhookManager.new(channel=output_channel, purpose="Message cloning")
       
        # Write messages
        # TODO: start_message_id parameter
        for i, message in enumerate[Message](ArchivedChannelIterator(channel_id)):

            # Stop if the limit is hit
            if i >= limit:
                break

            # TODO: handle bots properly (embeds etc)
            if message.author.isBot:
                continue

            # TODO: handle message types properly
            if message.type != "Default":
                continue

            # Get user (fetch user if not found)
            user_id: int = message.author.id
            user: User | None = self.client.get_user(user_id)
            if not user:
                try:
                    user = await self.client.fetch_user(user_id)
                except NotFound as err:
                    self.logger.debug(f"User {message.author.name} ({message.author.id}) not found")


            # TODO: Potentially fallback to uploading avatars if the user isn"t found ?
            avatar_url: str | None = user.avatar.url if user else None
            display_name: str = user.display_name if user else message.author.nickname
            user_name: str = user.name if user else message.author.name

            creation_time = datetime.strptime(
                message.timestamp, "%Y-%m-%dT%H:%M:%S.%f%z"
            ).strftime("%d/%m/%Y %H:%M")

            # TODO: split messages where content is too long
            content: str = message.content

            # TODO: check if size cap is per file or per file bundle
            # TODO: ignore files higher than size cap
            files: list[File] = [File(
                fp=os.path.join(config.archive_directory, file.url),
                filename=file.fileName
            ) for file in message.attachments]

            await manager.send(
                content=content,
                username=f"{display_name}  ({user_name}) at {creation_time}",
                avatar_url=avatar_url,
                files=files,
            )
        
        # Cleanup
        await manager.cleanup()

        await ctx.message.reply("Finished :3", mention_author = False)




async def setup(client: Bot):
    await client.add_cog(Clone(client))
