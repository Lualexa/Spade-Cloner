import os, discord
from discord.ext import commands

intents = discord.Intents.default()
intents.message_content = True

activity = discord.Activity(name="Archiving and stuff.. :3", type=0)

client = commands.Bot(
    command_prefix = "♤",
    intents=intents,
    owner_ids = [
        int(user) for user in open("admin.list", "r").read().split("\n")
    ],
)


# Discord events
@client.event
async def on_ready():
    print(f"[{client.user}]")
    await client.change_presence(status=discord.Status.invisible, activity=activity)

    # Clean command tree
    # client.tree.clear_commands(guild=None)
    await client.tree.sync(guild=discord.Object(id=1396660533632958636))

    # Load all cogs
    try:
        for cog in os.listdir("./cogs"):
            if cog.endswith(".py"):
                await client.load_extension(f"cogs.{cog[:-3]}")
                print(f"Cog loaded: {cog[:-3]}")
    except Exception as e:
        print(f"Failed to load cogs: {e}")

client.run(open("token.txt", "r").read())
