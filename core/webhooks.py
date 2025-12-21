from typing_extensions import Self


import asyncio, discord
from discord.errors import HTTPException
from typing import List, Sequence
from discord.utils import MISSING
from discord import TextChannel, Webhook

from logger import Logger

class NoWebhook(Exception):
    pass

class WebhookManager:

    def __init__(self, channel:TextChannel, purpose: str) -> None:
        self._lock = asyncio.Lock()
        self.logger = Logger()

        # Webhook
        self.channel: TextChannel = channel
        self.webhook: Webhook | None
        self.purpose: str = purpose

        # Rate limiting
        self.delay = 1
        self.min_delay = 0.7
        self.max_delay = 2.0

        self.backoff_factor = 1.3
        self.recovery_factor = 0.97


    # Webhook manager factory
    @classmethod
    async def new(cls, channel:TextChannel, purpose: str) -> Self:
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

        try:
            await self.webhook.send(
                content=content or MISSING,
                username=username or MISSING,
                avatar_url=avatar_url,
                files=files or MISSING,
                embeds=embeds or MISSING
            )
            
            # Slightly shorten delay after successful sends
            self.delay = max(self.min_delay, self.delay * self.recovery_factor)

        except HTTPException as e:
            if e.status == 429: # ratelimited
                retry_after = getattr(e, "retry_after", 1)  # fallback to 1s
                self.logger.warning(f"Webhook ratelimited, retrying after {retry_after} sec")
                await asyncio.sleep(retry_after)

                # increase delay after a 429
                self.delay = min(self.max_delay, self.delay * self.backoff_factor)
            
            else:
                # different http error
                raise e

        await asyncio.sleep(self.delay)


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