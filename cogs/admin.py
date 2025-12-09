import sys, discord
from discord.ext import commands




class CriticalCog(Exception):
    pass

class Admin(commands.Cog):
    def __init__(self, client):
        self.client = client
        self.critical_cogs = ["admin", "error"]

    # Management commands
    @commands.command()
    @commands.is_owner()
    async def load(self, ctx, module):
        try:
            self.client.load_extension(f"cogs.{module}")
        except commands.errors.ExtensionNotFound:
            response = f"Module {module} does not exist"
        except commands.errors.ExtensionAlreadyLoaded:
            response = f"Module {module} is already loaded"
        except commands.errors.ExtensionFailed as err:
            response = f"Failed loading module {module}"
            print(f"{response}: {err}")
        else:
            response = f"Successfully loaded {module}"
            print(response)

        await ctx.message.reply(response, mention_author = False)

    @commands.command()
    @commands.is_owner()
    async def unload(self, ctx, module):
        if module in self.critical_cogs:
            raise CriticalCog
        try:
            self.client.unload_extension(f"cogs.{module}")
        except commands.errors.ExtensionNotFound:
            response = f"Module {module} does not exist."
        except commands.errors.ExtensionNotLoaded:
            response = f"Module {module} is not loaded."
        else:
            response = f"Successfully unloaded {module}"
            print(response)

        await ctx.message.reply(response, mention_author = False)

    @commands.command()
    @commands.is_owner()
    async def reload(self, ctx, module):
        if module in self.critical_cogs:
            raise CriticalCog
        try:
            self.client.reload_extension(f"cogs.{module}")
        except commands.errors.ExtensionNotFound:
            response = f"Module {module} does not exist"
        except commands.errors.ExtensionNotLoaded:
            response = f"Module {module} is not loaded"
        except commands.errors.ExtensionFailed as err:
            response = f"Failed reloading module {module}"
            print(f"{response}: {err}")
        else:
            response = f"Successfully reloaded {module}"
            print(response)

        await ctx.message.reply(response, mention_author = False)


async def setup(client):
    await client.add_cog(Admin(client))
