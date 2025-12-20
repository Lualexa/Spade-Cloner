from discord.user import User


import os
from typing import Any, Tuple


from datetime import datetime

from discord import Color, Embed, NotFound, TextChannel, PartialMessageable, User, File, Emoji
from discord.abc import MISSING, Messageable, PrivateChannel
from discord.ext.commands import Bot, ChannelNotFound, ChannelNotReadable, Cog, Context, command, is_owner

import config
from core.constants import MAX_FILE_SIZE, MAX_MESSAGE_LENGTH
from core.types import Message
from core.utils import get_image_type, timestamp_to_datetime
from logger import Logger

from core.iterator import ArchivedChannelIterator
from core.webhooks import WebhookManager

logger = Logger()

class Cloner(Cog):

    def __init__(self, client: Bot):
        self.client = client
        self.logger = Logger()


    @command(name="clonehere")
    async def clonehere(self,
        ctx:Context,
        channel_id: int,
        start_message_id: int | None = None,
        limit:int | None = None
    ):

        output_channel: Messageable = ctx.channel

        # Is channel valid
        if output_channel is None or isinstance(output_channel, PrivateChannel) or isinstance(output_channel, PartialMessageable):
            raise ChannelNotFound(output_channel.id)
        if not isinstance(output_channel, TextChannel):
            raise ChannelNotReadable(output_channel)

        # Get guild emojis
        emoji_mapping: dict[str, Emoji] = dict(zip(
            list(map(lambda x: x.name, list(ctx.guild.emojis))),
            list(ctx.guild.emojis)
        ))

        # Setup webhook manager
        manager: WebhookManager = await WebhookManager.new(channel=output_channel, purpose="Message cloning")
       
        # Write messages
        for i, message in enumerate[Message](ArchivedChannelIterator(channel_id, start_message_id)):

            if limit and i >= limit:
                break
            
            # Ignore blacklisted messages
            if message.is_blacklisted():
                self.logger.info(f"Skipping message ID {message.id}: blacklisted contents")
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
                    # Could be a webhook (?): last attempt at fetching a user (hardcoded)
                    user = await self.hardcoded_webhook_author_fetch(user_id)

                    if not user:
                        self.logger.debug(f"User {message.author.name} ({message.author.id}) not found")
            
            # Handle files
            files: list[File] = []
            for file in message.attachments:

                # Skip files above the upload limit
                if file.is_too_big():
                    self.logger.error(f"File exceeds max size: {file.url}")
                    continue

                files.append(File(
                    fp=os.path.join(config.archive_directory, file.url),
                    filename=file.fileName
                ))
            
            embeds: list[Embed] = []
            has_embed_assets = False
            for embed in message.embeds:

                new_embed: Embed = Embed(
                    title=embed.title,
                    description=embed.description,
                    url=embed.url,
                    timestamp=timestamp_to_datetime(embed.timestamp) if embed.timestamp else None,
                    color=Color.from_str(embed.color) if embed.color else None,
                )

                def get_embed_asset(path: str) -> str | None:
                    # I've LITTERALY JUST learnt that this keyword exists.. after years of programming in python... wtf
                    nonlocal has_embed_assets

                    if not path:
                        return None

                    filename = path.replace('assets/', '')
                    if "." not in filename[-4:]:
                        filename = filename+get_image_type(filename)


                    # An invalid resource has the following:
                    # {"message":"Invalid resource \"https://example.com\""}
                    # This is quite possibly the dumbest way to check but it's for embed assets and it's fast
                    # which are always gonna be images so it kinda works
                    try:
                        with open(file=os.path.join(config.archive_directory, path), mode="r", encoding="utf-8") as file:
                            if file.read(2).strip() == '{"':
                                return None
                    except UnicodeDecodeError:
                        pass # It fails on non text: good

                    # Add asset to files
                    has_embed_assets = True
                    files.append(File(
                        fp=os.path.join(config.archive_directory, path),
                        filename=filename
                    ))
                    
                    # Return attachment url
                    return f"attachment://{filename}"


                if len(embed.images or []) > 0:
                    new_embed.set_image(
                        url=get_embed_asset(path=embed.images[0].url)
                    )

                if embed.thumbnail and embed.thumbnail.url:
                    new_embed.set_thumbnail(
                        url=get_embed_asset(path=embed.thumbnail.url)
                    )

                if embed.footer:
                    new_embed.set_footer(
                        text=embed.footer.text[:2048],
                        icon_url=get_embed_asset(path=embed.footer.iconUrl) if embed.footer.iconUrl else None,
                    )

                if embed.author:
                    new_embed.set_author(
                        name=embed.author.name[:256],
                        url=embed.author.url,
                        icon_url=get_embed_asset(path=embed.author.iconUrl) if embed.author.iconUrl else None,
                    )

                for field in (embed.fields or []):
                    new_embed.add_field(
                        name=field.name,
                        value=field.value,
                        inline=field.isInline
                    )

                embeds.append(new_embed)

            # TODO: Potentially fallback to uploading avatars if the user isn"t found ?
            avatar_url: str | None = user.avatar.url if user and user.avatar else None
            display_name: str = user.display_name if user and user.name != "Deleted User" else message.author.nickname
            user_name: str = user.name if user and user.name != "Deleted User" else message.author.name
            creation_time = timestamp_to_datetime(message.timestamp).strftime("%d/%m/%Y %H:%M")

            formatted_username: str = f"{display_name if '♤' in display_name else f'♤ {display_name} ♤'}  ({user_name}) at {creation_time}"

            text_content: str = message.content
            if has_embed_assets:
                text_content += "\n-# ♤ Note: additional embed assets have been attached for preservation"

            # Process emojis in message text
            for emoji in message.inlineEmojis:
                if emoji.name not in emoji_mapping.keys():
                    continue

                text_content = text_content.replace(
                    f":{emoji.name}:",
                    str(emoji_mapping[emoji.name])
                )
            
            # for file in files:
            #     print("File: ", file.filename)

            # Chunk text content into multiple messages if it is too long
            while len(text_content) >= MAX_MESSAGE_LENGTH:
                await manager.send(content=text_content[:MAX_MESSAGE_LENGTH], username=formatted_username, avatar_url=avatar_url)
                text_content = text_content[MAX_MESSAGE_LENGTH:]

            await manager.send(
                content=text_content,
                username=formatted_username,
                avatar_url=avatar_url,
                files=files,
                embeds=embeds,
            )
        
        # Cleanup
        await manager.cleanup()

        await ctx.message.reply("Finished :3", mention_author = False)


    async def hardcoded_webhook_author_fetch(self, user_id: int) -> User | None:
        match(user_id):
            case 473230881549582346: # Mee6 webhook on the modlog channel
                user_id = 159985870458322944
            case _:
                return None
                
        try:
            return await self.client.fetch_user(user_id)
        except NotFound as err:
            return None


async def setup(client: Bot):
    await client.add_cog(Cloner(client))
