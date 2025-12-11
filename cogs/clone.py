from discord.webhook.async_ import Webhook
from typing import Callable, List, Literal
from discord import TextChannel, PartialMessageable, webhook
from discord.abc import Messageable, PrivateChannel
from discord.ext.commands import Bot, ChannelNotFound, ChannelNotReadable, Cog, Context, command, is_owner

from logger import Logger

from utils.webhooks import WebhookManager

logger = Logger()

class Clone(Cog):

    def __init__(self, client: Bot):
        self.client = client
        self.logger = Logger()


    @command(name="cloneme")
    async def clone_me(self, ctx:Context):

        channel: Messageable = ctx.channel

        # Is channel valid
        if channel is None or isinstance(channel, PrivateChannel) or isinstance(channel, PartialMessageable):
            raise ChannelNotFound(channel.id)
        if not isinstance(channel, TextChannel):
            raise ChannelNotReadable(channel)


        # Setup webhook manager
        manager: WebhookManager = await WebhookManager.new(channel, "Message cloning")
       
        # Write messages
        await manager.send(content="teeest :3", username=f"{ctx.author.display_name} V2", avatar_url=ctx.author.display_avatar.url)
        
        # Cleanup
        await manager.cleanup()

        await ctx.message.reply("I cloned you x3", mention_author = False)





async def setup(client: Bot):
    await client.add_cog(Clone(client))
