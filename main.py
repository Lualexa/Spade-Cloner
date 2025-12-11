import logging, yaml, os
from typing import Any
from datetime import datetime

import discord
from discord.ext.commands import Bot
from discord.flags import Intents
from logger import Logger

logger: Logger | None = None
config: dict[str, Any] | None = None



def load_config():
    config_filename = "config.yaml"
    with open(config_filename, "r") as file:
        user_config = yaml.safe_load(file)#
        print(user_config)
        return user_config




# Configure intents
intents: Intents = discord.Intents.default()
intents.message_content = True


client = Bot(
    command_prefix = f"!", #"♤",
    intents=intents
)


# Discord events
@client.event
async def on_ready():
    print(f"[{client.user}]")
    default_activity = discord.Activity(name="Archiving and stuff.. :3", type=0)
    await client.change_presence(status=discord.Status.invisible, activity=default_activity)

    # Load all cogs
    try:
        for filename in os.listdir("./cogs"):
            if filename.endswith(".py") and not filename.startswith("_"):
                await client.load_extension(f"cogs.{filename[:-3]}")
                print(f"Module loaded: {filename[:-3]}")
    except Exception as e:
        print(f"Failed to load module: {e}")

    await client.tree.sync()



if __name__ == "__main__":
    file_handler = logging.FileHandler(f'{datetime.now().strftime("%d-%m-%Y")}-discord.log')
    file_handler.setLevel(logging.DEBUG)
    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")

    logger = Logger()
    logger.bind(source="Configuration")
    logger.info("Logging in discord account...")

    config = load_config()

    client.owner_ids = config["Admins"]
    client.run(config["Token"])
