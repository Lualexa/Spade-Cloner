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


    @command(name="messagelength")
    async def message_length(self, ctx:Context, length:int):

        await ctx.message.reply("#"*length, mention_author = False)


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


async def setup(client: Bot):
    await client.add_cog(Clone(client))
