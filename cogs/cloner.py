from operator import indexOf
from discord.user import User


import os
from typing import Any, Tuple


from datetime import datetime, timedelta

from discord import Color, DiscordException, DiscordServerError, Embed, HTTPException, NotFound, TextChannel, PartialMessageable, User, File, Emoji, VoiceChannel
from discord.abc import MISSING, Messageable, PrivateChannel
from discord.ext.commands import Bot, ChannelNotFound, ChannelNotReadable, Cog, Context, command, is_owner, max_concurrency

import config
from core.constants import MAX_FILE_SIZE, MAX_MESSAGE_LENGTH
from core.types import Message
from core.utils import get_image_type, retry_if_timed_out, timestamp_to_datetime, wrap_url
from logger import Logger

from core.iterator import ArchiveStatisticsError, ArchivedMessageIterator, IterStatsType
from core.webhooks import WebhookManager

logger = Logger()

DELETED_USER_ID = 456226577798135808

class Cloner(Cog):

    def __init__(self, client: Bot):
        self.client = client
        self.logger = Logger()

    @is_owner()
    @command(name="clonehere")
    @max_concurrency(1)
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
        if not isinstance(output_channel, TextChannel) and not isinstance(output_channel, VoiceChannel):
            raise ChannelNotReadable(output_channel)

        # Get guild emojis
        emoji_mapping: dict[str, Emoji] = dict(zip(
            list(map(lambda x: x.name, list(ctx.guild.emojis))),
            list(ctx.guild.emojis)
        ))

        # Setup archived message iterator
        message_iterator: ArchivedMessageIterator = ArchivedMessageIterator(channel_id, start_message_id, limit, remove_blacklisted=True)

        # Setup webhook manager
        manager: WebhookManager = await WebhookManager.new(channel=output_channel, purpose="Message cloning")

        # Delete command msg
        await ctx.message.delete()

        # Write messages
        for message in message_iterator:

            # TODO: handle message types properly
            if message.type != "Default":
                continue
            if not message.content and not message.attachments and not message.embeds:
                continue

            # Get user (fetch user if not found)
            user_id: int = message.author.id
            user: User | None = self.client.get_user(user_id) if user_id != DELETED_USER_ID else None
            if not user and user_id != DELETED_USER_ID:
                try:
                    user = await retry_if_timed_out(self.client.fetch_user, user_id)
                except (NotFound, DiscordServerError) as err:
                    # Could be a webhook (?): last attempt at fetching a user (hardcoded)
                    user = await self.hardcoded_webhook_author_fetch(user_id)

                    if not user:
                        self.logger.debug(f"User {message.author.name} ({message.author.id}) not found")
            
            # Handle files
            files: list[File] = []
            for file in message.attachments:

                # Skip files above the upload limit
                if file.is_too_big():
                    message.attachments.remove(file)
                    self.logger.error(f"File exceeds max size: {file.url}")
                    continue

                try:
                    files.append(File(
                        fp=os.path.join(config.archive_directory, file.url),
                        filename=file.fileName
                    ))
                except FileNotFoundError:
                    self.logger.error(f"File not found {os.path.join(config.archive_directory, file.url)}")
                    pass
            
            embeds: list[Embed] = []
            embed_asset_count: int = 0
            has_embed_assets = False
            has_missing_embed_assets = False

            def get_embed_asset(path: str, override_count: bool = False) -> str | None:
                # I've LITTERALY JUST learnt that this keyword exists.. after years of programming in python... wtf
                nonlocal embed_asset_count, has_embed_assets, has_missing_embed_assets

                if not path:
                    return None
                
                if not override_count:
                    embed_asset_count += 1

                filename = path.replace('assets/', '')
                path = os.path.join(config.archive_directory, path)
                if "." not in filename[-5:]: # if it does not have an extension
                    filename = filename+get_image_type(path)


                # An invalid resource has the following:
                # {"message":"Invalid resource \"https://example.com\""}
                # This is quite possibly the dumbest way to check but it's for embed assets and it's fast
                # which are always gonna be images so it kinda works
                try:
                    if os.path.getsize(path) > MAX_FILE_SIZE:
                        has_missing_embed_assets = True
                        return None

                    with open(file=path, mode="r", encoding="utf-8") as file:
                        if file.read(2).strip() == '{"':
                            has_missing_embed_assets = True
                            return None
                except (UnicodeDecodeError, FileNotFoundError):
                    pass # It fails on non text: good ..or.. it cant open the file: bad..but okay

                # Add asset to files
                has_embed_assets = True
                try:
                    files.append(File(
                        fp=path,
                        filename=filename
                    ))
                except FileNotFoundError:
                    self.logger.error(f"File not found {path}")
                    has_missing_embed_assets = True
                    return None
                
                # Return attachment url
                return f"attachment://{filename}"

            for embed in message.embeds:
                # Extract thumbnail out of embed if it is the only content
                if embed.thumbnail and not embed.title and not embed.description and not embed.fields:
                    get_embed_asset(path=embed.thumbnail.url, override_count=True)
                    continue

                new_embed: Embed = Embed(
                    title=embed.title,
                    description=embed.description or "_ _",
                    url=embed.url,
                    timestamp=timestamp_to_datetime(embed.timestamp) if embed.timestamp else None,
                    color=Color.from_str(embed.color) if embed.color else None,
                )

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

            # Skip message if the sole content was an unavailable file
            if not message.content and not embeds and not files:
                continue

            # TODO: Potentially fallback to uploading avatars if the user isn"t found ?
            avatar_url: str | None = user.avatar.url if user and user.avatar else None
            user_exists: bool | None = user and user.name != "Deleted User" and not user.bot


            def format_username_spades(name:str):
                return name if '♤' in name else f'♤ {name} ♤'
            
            def format_display_and_username():
                return f"{display_name}  ({user_name})"
            
            def format_username_only():
                return f"{user_name}"

            def format_username_params() -> tuple[str, str, str]:
                display_name: str = format_username_spades(user.display_name) if user_exists else message.author.nickname
                user_name: str =            user.name if user_exists else message.author.name
                creation_time = timestamp_to_datetime(message.timestamp).strftime("%d/%m/%Y %H:%M")
                return display_name, user_name, creation_time

            display_name, user_name, creation_time = format_username_params()
            formatted_username: str = format_username_only()
            if user_exists:
                if len(format_display_and_username()) < 60:
                    formatted_username = format_display_and_username()
                elif len(formatted_username) == len(formatted_username[:53]):
                    formatted_username = format_username_spades(formatted_username[:53])
                else:
                    formatted_username = format_username_spades(formatted_username[:53])+"..."
            
            webhook_username = f"{formatted_username} at {creation_time}"

            text_content: str = message.content
            if has_embed_assets and len(files)-len(message.attachments) == embed_asset_count:
                text_content += "\n-# ♤ Note: additional embed assets have been attached for preservation"
            if has_missing_embed_assets:
                text_content += "\n-# ♤ Note: some embed assets may be missing due to archive failure or big filesize"

            # Process emojis in message text
            for emoji in message.inlineEmojis:
                if emoji.name not in emoji_mapping.keys():
                    continue

                text_content = text_content.replace(
                    f":{emoji.name}:",
                    str(emoji_mapping[emoji.name])
                )
            
            # Wrap urls to prevent discord from rescanning
            text_content = wrap_url(text_content)

            # Chunk text content into multiple messages if it is too long
            while len(text_content) >= MAX_MESSAGE_LENGTH:
                await manager.send(content=text_content[:MAX_MESSAGE_LENGTH], username=webhook_username, avatar_url=avatar_url)
                text_content = text_content[MAX_MESSAGE_LENGTH:]
            try:
                await manager.send(
                    content=text_content,
                    username=webhook_username,
                    avatar_url=avatar_url,
                    files=files,
                    embeds=embeds,
                )
            except HTTPException as err:
                self.logger.error(err)
        
        # Cleanup
        await manager.cleanup()


        stats: IterStatsType = message_iterator.statistics
        if not stats.start_time or not stats.end_time:
            self.logger.error(f"Statistics missing start and end times: \n{stats}")
            raise ArchiveStatisticsError()
        

        # Prepare summary embed
        path_header: str = f"{message_iterator.guild_name} / "
        if message_iterator.channel_category:
            path_header += f"{message_iterator.channel_category} / "
        path_header += f"#{message_iterator.channel_name}"

        message_header: str
        if stats.messages_processed == 0:
            if not start_message_id:
                message_header = f"The channel #{message_iterator.channel_name} has no archived messages"
            else:
                message_header = f"Failed to find message ID:{start_message_id} in #{message_iterator.channel_name}"
        elif start_message_id:
            message_header = f"After message ID:{start_message_id} / Skipped message(s): {stats.messages_skipped}"
        else:
            message_header = "Cloned all messages in channel"

        finish_embed: Embed
        if stats.messages_processed == 0:
            error_title:str
            if not start_message_id:
                error_title = "No messages found... I think it's just an empty channel :o"
            else:
                error_title = "Message not found.. you sure this is the right channel ;3 ?"
            
            finish_embed = Embed(
                title=error_title,
                color=Color.from_str("#ff2626"),
            )

            finish_embed.set_author(name=path_header)
            finish_embed.add_field(name="", value=message_header, inline=False)

        else:
            finish_embed = Embed(
                title=f"",
                color=Color.from_str("#00b0e1"),
            )

            finish_embed.set_author(name=path_header)

            elapsed_time: timedelta = stats.end_time - stats.start_time
            msgs_per_sec: float = round(stats.messages_processed/elapsed_time.seconds, 2)
            cloned_messages: str = f"{stats.messages_processed}"
            if stats.messages_blacklisted > 0:
                cloned_messages += f" ({stats.messages_blacklisted} blacklisted)"

            finish_embed.add_field(name="", value=message_header, inline=False)
            finish_embed.add_field(name="Processed message(s)", value=cloned_messages, inline=True)
            finish_embed.add_field(name="Elapsed time", value=f"{str(elapsed_time)[:-7]} ({msgs_per_sec} msgs/s)", inline=True)

            finish_embed.add_field(name="", value="", inline=False)
            finish_embed.add_field(name="", value=f"Started cloning on <t:{int(stats.start_time.timestamp())}:f>", inline=True)

        # finish_embed.set_footer(text=f"♤ Bot by Suppy :3")

        await ctx.message.channel.send(embed=finish_embed)


    async def hardcoded_webhook_author_fetch(self, user_id: int) -> User | None:
        match(user_id):
            case 473230881549582346: # Mee6 webhook on the modlog channel
                user_id = 159985870458322944
            case _:
                return None
                
        try:
            return await retry_if_timed_out(self.client.fetch_user, user_id)
        except (NotFound, DiscordServerError) as err:
            return None


async def setup(client: Bot):
    await client.add_cog(Cloner(client))
