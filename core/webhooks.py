from discord.webhook.async_ import Webhook


from discord.channel import TextChannel, VoiceChannel


from typing_extensions import Self


import asyncio, discord
from discord.errors import HTTPException
from typing import Any, AsyncGenerator, Generator, List, NoReturn, Sequence
from discord.utils import MISSING
from discord import TextChannel, VoiceChannel, Webhook

from core.utils import retry_if_timed_out
from logger import Logger

class NoWebhook(Exception):
    pass

class WebhookManager:

    def __init__(self, channel:TextChannel | VoiceChannel, purpose: str) -> None:
        self._lock = asyncio.Lock()
        self.logger = Logger()

        # Webhooks
        self.channel: TextChannel | VoiceChannel = channel
        self.webhooks: list[Webhook] | None = []
        self.webhook_generator: Generator[Webhook, Any]
        self.purpose: str = purpose
        self.webhook_count = 3

        # Important for figuring out which webhook to use
        self.last_username: str | None =    "" 
        self.current_username: str | None = ""

        # Rate limiting
        self.message_delay = 1.6
        self.file_delay = 1.6

    # Webhook manager factory
    @classmethod
    async def new(cls, channel:TextChannel | VoiceChannel, purpose: str) -> Self:
        self = cls(channel, purpose)
        self.webhooks = await self.create_webhooks()
        self.webhook_generator = self.get_webhook_generator()
        return self


    async def send(
        self,
        content: str | None = None,
        username: str | None = None,
        avatar_url: str | None = None,
        files: Sequence[discord.File] | None = None,
        embeds: List[discord.Embed] | None = None,
    ):
        if not self.webhooks:
            raise NoWebhook()
        
        self.last_username = self.current_username
        self.current_username = username

        async with self._lock:
            await retry_if_timed_out(next(self.webhook_generator).send,
                content=content or MISSING,
                username=username or MISSING,
                avatar_url=avatar_url,
                files=files or MISSING,
                embeds=embeds or MISSING
            )

            await asyncio.sleep(self.message_delay if not files else self.file_delay)


    async def create_webhooks(self) -> list[Webhook]:
        # Clean existing webhooks
        await self.cleanup()
        
        self.logger.debug(f"Adding webhooks to {self.channel.name}")

        webhooks: list[Webhook] = []
        for i in range(self.webhook_count):
            webhooks.append(await self.channel.create_webhook(name=f"Spade webhook-{i}", reason=self.purpose))

        return webhooks


    def get_webhook_generator(self) -> Generator[Webhook, Any, NoReturn]:
        current_webhook = 0
        username_repeated = 0

        while self.webhooks and len(self.webhooks) > 0:
            
            if self.current_username != self.last_username or username_repeated > 5:
                current_webhook+=1
                username_repeated =+ 1
            else:
                username_repeated = 0

            if current_webhook == len(self.webhooks):
                current_webhook = 0

            yield self.webhooks[current_webhook]

        raise NoWebhook()
 

    async def cleanup(self) -> None:
        self.logger.debug(f"Cleaning up webhooks in {self.channel.name}")

        if self.webhooks:
            for webhook in self.webhooks:
                await webhook.delete(reason="Cleaning up webhooks")
            self.webhooks = None

        existing_webhooks: List[Webhook] = await self.channel.webhooks()
        for webhook in existing_webhooks:
            await webhook.delete(reason="Cleaning up webhooks")