import sys, discord
from typing import Callable
from discord.ext import commands


async def catch_module_errors(module_name:str, op_name: list[str], op_func: Callable):
    try:
        await op_func()
    except commands.errors.ExtensionNotFound:
        response = f"Module {module_name} does not exist"
    except commands.errors.ExtensionNotLoaded:
        response = f"Module {module_name} is not loaded"
    except commands.errors.ExtensionFailed as err:
        response = f"Failed {op_name[0]} module {module_name}: {err}"
    else:
        response = f"Successfully {op_name[1]} {module_name}"
    return response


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
        response = await catch_module_errors(
            module,
            ["loading", "loaded"],
            lambda: self.client.load_extension(f"cogs.{module}")
        )

        print(response)

        await ctx.message.reply(response, mention_author = False)

    @commands.command()
    @commands.is_owner()
    async def unload(self, ctx, module):
        if module in self.critical_cogs:
            raise CriticalCog
        
        response = await catch_module_errors(
            module,
            ["unloading", "unloaded"],
            lambda: self.client.unload_extension(f"cogs.{module}")
        )

        print(response)

        await ctx.message.reply(response, mention_author = False)

    @commands.command()
    @commands.is_owner()
    async def reload(self, ctx, module):
        if module in self.critical_cogs:
            raise CriticalCog

        response = await catch_module_errors(
            module,
            ["loading", "loaded"],
            lambda: self.client.reload_extension(f"cogs.{module}")
        )

        print(response)

        await ctx.message.reply(response, mention_author = False)


async def setup(client):
    await client.add_cog(Admin(client))
