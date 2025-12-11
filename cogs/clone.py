from typing import Callable, Literal
from discord import TextChannel, PartialMessageable
from discord.abc import PrivateChannel
from discord.ext.commands import Bot, ChannelNotFound, ChannelNotReadable, Cog, Context, command, is_owner

from utils.webhooks import WebhookSender


class Clone(Cog):
    def __init__(self, client: Bot):
        self.client = client

    @command(name="cloneme")
    async def clone_me(self, ctx:Context):

        channel = ctx.channel


        # Create webhook
        if channel is None or isinstance(channel, PrivateChannel) or isinstance(channel, PartialMessageable):
            raise ChannelNotFound(channel.id)

        if not isinstance(channel, TextChannel):
            raise ChannelNotReadable(channel)

        webhook = await channel.create_webhook(name="Spade webhook", reason="Cloning messages")
        sender = WebhookSender(webhook)

        # Write messages
        await sender.send(content="teeest :3", username=f"{ctx.author.display_name} V2", avatar_url=ctx.author.display_avatar.url)
        
        # Cleanup
        await webhook.delete(reason="Cleanup")

        await ctx.message.reply("I cloned you x3", mention_author = False)


async def setup(client: Bot):
    await client.add_cog(Clone(client))
