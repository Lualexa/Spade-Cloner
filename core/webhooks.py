from discord.channel import TextChannel, VoiceChannel


from typing_extensions import Self


import asyncio, discord
from discord.errors import HTTPException
from typing import List, Sequence
from discord.utils import MISSING
from discord import TextChannel, VoiceChannel, Webhook

from logger import Logger

class NoWebhook(Exception):
    pass

class WebhookManager:

    def __init__(self, channel:TextChannel | VoiceChannel, purpose: str) -> None:
        self._lock = asyncio.Lock()
        self.logger = Logger()

        # Webhook
        self.channel: TextChannel | VoiceChannel = channel
        self.webhook: Webhook | None
        self.purpose: str = purpose

        # Rate limiting
        self.message_delay = 1.4
        self.file_delay = 3

    # Webhook manager factory
    @classmethod
    async def new(cls, channel:TextChannel | VoiceChannel, purpose: str) -> Self:
        self = cls(channel, purpose)
        self.webhook = None
        self.webhook = await self.get_webhook()
        return self


    async def send(
        self,
        content: str | None = None,
        username: str | None = None,
        avatar_url: str | None = None,
        files: Sequence[discord.File] | None = None,
        embeds: List[discord.Embed] | None = None,
    ):
        if not self.webhook:
            raise NoWebhook()

        async with self._lock:
            sent = False
            while not sent:
                try:
                    await self.webhook.send(
                        content=content or MISSING,
                        username=username or MISSING,
                        avatar_url=avatar_url,
                        files=files or MISSING,
                        embeds=embeds or MISSING,
                    )
                except asyncio.TimeoutError as err:
                    self.logger.warning("Webhook delivery timed out.. waiting 10 seconds")
                    await asyncio.sleep(10)
                else: sent = True


            await asyncio.sleep(self.message_delay if not files else self.file_delay)


    async def get_webhook(self) -> Webhook:
        if self.webhook:
            await self.webhook.delete(reason="Cleanup")
            self.webhook = None
        
        self.logger.debug(f"Adding webhook to {self.channel.name}")

        existing_webhooks: List[Webhook] = await self.channel.webhooks()

        if len(existing_webhooks) != 0:
            self.logger.debug("")
            return existing_webhooks[0]

        return await self.channel.create_webhook(name="Spade webhook", reason=self.purpose)


    async def cleanup(self) -> None:
        self.logger.debug(f"Cleaning up webhooks in {self.channel.name}")

        if self.webhook:
            await self.webhook.delete(reason="Cleanup")
            self.webhook = None

        existing_webhooks: List[Webhook] = await self.channel.webhooks()

        for webhook in existing_webhooks:
            await webhook.delete(reason="Cleanup")