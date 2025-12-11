import asyncio
from typing import List, Sequence
import discord
from discord.utils import MISSING

class WebhookSender:
    def __init__(self, webhook: discord.Webhook):
        self.webhook = webhook
        self._lock = asyncio.Lock()

    async def send(
        self,
        content: str | None = None,
        username: str | None = None,
        avatar_url: str | None = None,
        files: Sequence[discord.File] | None = None,
        embeds: List[discord.Embed] | None = None,
    ):
        async with self._lock:
            while True:
                try:
                    return await self.webhook.send(
                        content=content or MISSING,
                        username=username or MISSING,
                        avatar_url=avatar_url,
                        files=files or MISSING,
                        embeds=embeds or MISSING
                    )
                except discord.HTTPException as e:
                    if e.status == 429:  # ratelimited
                        retry_after = getattr(e, "retry_after", 1)  # fallback 1s
                        print(f"Webhook ratelimited, retrying after {retry_after} sec")
                        await asyncio.sleep(retry_after)
                    else:
                        raise
