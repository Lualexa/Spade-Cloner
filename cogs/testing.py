import json
import os, math
from typing import Any, Tuple

from io import BytesIO
from discord import NotFound, TextChannel, PartialMessageable, User, File, Emoji
from discord.abc import MISSING, Messageable, PrivateChannel
from discord.ext.commands import Bot, ChannelNotFound, ChannelNotReadable, Cog, Context, command, is_owner

import config
from core import utils
from core.constants import MAX_FILE_SIZE, MAX_MESSAGE_LENGTH
from core.types import Message
from logger import Logger

from core.iterator import ArchivedMessageIterator
from core.webhooks import WebhookManager

logger = Logger()

class Testing(Cog):

    def __init__(self, client: Bot):
        self.client = client
        self.logger = Logger()


    @command(name="test_blacklisted")
    async def test_blacklisted(self, ctx:Context):

        blacklisted: list[Message] = []

        # Loop through all archived channels
        for channel_id in utils.get_archived_channels():
            print(f"Starting {channel_id}")
            for i, message in enumerate[Message](ArchivedMessageIterator(channel_id)):

                if message.is_blacklisted():
                    blacklisted.append(message)

            print(f"Finished {channel_id}...")
        
        with open(".testing/blacklisted_messages.log", "wt") as blacklisted_messages:
            blacklisted_messages.writelines([f"{message.author.name}: {message.content}\n" for message in blacklisted])
        
        await ctx.message.reply("Finished! Messages dumped to .testing", mention_author = False)


    @command(name="test_big_filesize")
    async def test_big_filesize(self, ctx:Context):

        too_big: list[Message] = []

        # Loop through all archived channels
        for channel_id in utils.get_archived_channels():
            print(f"Starting {channel_id}")
            for i, message in enumerate[Message](ArchivedMessageIterator(channel_id)):

                if len(message.attachments) == 0:
                    continue
                
                for attachment in message.attachments:
                    if attachment.is_too_big():
                        too_big.append(message)

            print(f"Finished {channel_id}...")
        
        with open(".testing/big_filesize.log", "wt") as blacklisted_messages:
            blacklisted_messages.writelines([f"{message.author.name}: {message.id} - {str(message.attachments)}\n" for message in too_big])
        
        await ctx.message.reply("Finished! Messages dumped to .testing", mention_author = False)


    @command(name="test_file_size")
    async def test_file_size(self, ctx:Context):
        byte_content: BytesIO = BytesIO(initial_bytes=bytes(MAX_FILE_SIZE))

        file = File(
            fp=byte_content,
            filename="biggest.file"
        )

        await ctx.message.reply("This file should be exactly at the maximum size possible", file=file, mention_author = False)


    @command(name="test_message_length")
    async def test_message_length(self, ctx:Context, length:int):

        await ctx.message.reply("#"*length, mention_author = False)
    
    @command(name="test_get_emojis")
    async def test_get_emojis(self, ctx:Context):

        emoji_message = "Here's all the server's emojis :3"
        server_emojis: Tuple[Emoji, ...] = ctx.guild.emojis[:30]
        row_max: int = math.ceil(math.sqrt(len(server_emojis)))

        for i, emoji in enumerate[Emoji](server_emojis):
            if i % row_max == 0: emoji_message += "\n"
            emoji_message += str(emoji)

        await ctx.message.reply(emoji_message, mention_author = False)


    @command(name="test_content_chunking")
    async def test_content_chunking(self, ctx:Context):
        text_content = """
Expedita qui aut dolor quia. Tempora eos porro laboriosam nihil aperiam et et. Consequatur et corrupti dolores est eum officiis ut animi sit. Cupiditate dolor necessitatibus et sint totam labore dolores amet. Est aut cupiditate accusamus.
Similique sint dignissimos adipisci voluptate rerum et sequi. Sed rem error vero autem dolor voluptatum. Natus ut nihil est earum reiciendis. Vel magni in suscipit esse delectus harum cupiditate velit. Voluptates molestias repudiandae.
Aut minima ut voluptatibus quo dolor provident voluptatem consectetur eos. Voluptas aliquam tempora iusto repellat rerum qui doloremque et. Dolor ipsum cum ullam nobis soluta.
Accusantium error sint ipsum voluptatem assumenda ab beatae. Sed est repellat deserunt ut. Aut et libero praesentium et sint at voluptates.
Et labore placeat sed minima et et qui. Quis laudantium repellat. Adipisci dolorum ab sit dolor. Voluptas vel quae adipisci qui. Ratione beatae possimus omnis et nam rerum eveniet adipisci. Sequi ex debitis voluptatem illo labore.
Magni ut magnam qui. Officiis rerum temporibus. Deserunt rerum natus ut assumenda nulla. Qui sed sed temporibus quod similique. Eos dolores aperiam commodi at praesentium incidunt et id quae. Omnis rerum adipisci pariatur quaerat expedita soluta quibusdam.
Est sunt officiis non distinctio soluta totam voluptas labore quas. Unde ut magni sit. Qui illum sit assumenda molestiae ea ut. Quo accusantium iste quibusdam dicta rerum id blanditiis quis possimus.
Error at debitis ut impedit quis sed recusandae enim. Autem sunt delectus facilis et. Aliquam et aliquam similique sint quaerat doloremque maiores odit qui. Dolores ut consequatur ut soluta amet. Quia aut adipisci modi ipsa nisi dignissimos cupiditate nobis ducimus. Harum ut tempora rem officiis ipsum explicabo et.
Neque veniam eius molis et optio aspernatur voluptas sed dolor. Fugit nisi tempore. Voluptas numquam ipsa temporibus nihil rerum molestiae. Eos optio voluptatem tenetur eligendi necessitatibus qui voluptatem error. Itaque nesciunt aliquid distinctio quia in nihil iste ab. Magnam aperiam minus labore.
Id dolorem provident et illo. Temporibus dolores velit et. Voluptatem velit necessitatibus ex amet est harum culpa et nam. Assumenda incidunt assumenda dolorum incidunt qui minima aut adipisci.
At mollitia ut. Consequuntur consequatur animi necessitatibus. Quae enim pariatur sapiente assumenda magni qui. Aut vel accusamus quas. Consequatur accusamus modi pariatur sit voluptate quia ut sit.
Earum est animi facere sed accusamus neque cum ex quis. At nostrum autem. Occaecati delectus a delectus non natus. Nobis nihil aut repellat eum qui dolore explicabo aut nemo. Officia rem neque.
Rerum odio dignissimos est dolor quae rem dignissimos ut. Possimus consequatur nostrum sit omnis quisquam magni voluptates magni alias. Excepturi dolore cupiditate. Est quaerat eum quis sunt adipisci ratione quod non. Quasi ex unde dicta itaque ullam. Ratione omnis exercitationem nemo ipsam culpa.
Non hic qui. Ut fugiat ut sapiente. Eos quo fugit. Fugiat ad nostrum ut est. Consequuntur distinctio harum velit ratione molestias. Est vero in aperiam optio cum qui.
Itaque impedit quisquam ut libero consequatur et qui aperiam. Et repellendus rem molestias voluptas consectetur reiciendis necessitatibus quas in. Et voluptatem pariatur quo. Natus voluptas mollitia voluptates odit. Nemo perspiciatis aliquam iste quo nulla id vel. Ullam facilis expedita non ab doloremque cupiditate ad.
Sit est voluptatem recusandae. Fugiat veniam debitis enim omnis facere aut similique tenetur. Eligendi ad aut aspernatur laboriosam sapiente voluptatibus inventore ea sint. Sunt temporibus dolorum optio quod quasi et fugit. Nemo quisquam voluptatem.
Est omnis perferendis non. Vel non expedita quo enim. Est est esse nam. Placeat quibusdam facilis atque sed illo. Possimus veniam et quia delectus corrupti maiores eum. Dicta non dolor. Fuga ut odio eos iste ipsam corporis reiciendis deleniti. Ut suscipit temporibus totam ea consequatur rem unde minima eos.
Sed maxime iure ea recusandae pariatur placeat inventore. Deleniti sed unde aperiam quo vel ab deserunt. Sapiente animi eius natus tempora rem. Laborum enim et rerum harum. Sunt distinctio ullam. Hic exercitationem voluptas vel dolores et.
        """

        while len(text_content) >= MAX_MESSAGE_LENGTH:
            start_content = text_content[:MAX_MESSAGE_LENGTH]
            await ctx.channel.send(start_content)
            text_content = text_content[MAX_MESSAGE_LENGTH:]

        await ctx.channel.send(text_content)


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

        # Message content
        text_content: str = ctx.message.content.replace("!cloneme", "")

        if not text_content:
            text_content = "You didn't write anything after so... WAWA :3"

        print(text_content)

        # Write messages
        while len(text_content) >= MAX_MESSAGE_LENGTH:
            await manager.send(content=text_content[:MAX_MESSAGE_LENGTH], username=f"{ctx.author.display_name} V2", avatar_url=ctx.author.display_avatar.url)
            text_content = text_content[MAX_MESSAGE_LENGTH:]

        await manager.send(content=text_content, username=f"{ctx.author.display_name} V2", avatar_url=ctx.author.display_avatar.url)
        
        # Cleanup
        await manager.cleanup()

        await ctx.message.reply("I cloned you x3", mention_author = False)


async def setup(client: Bot):
    await client.add_cog(Testing(client))
