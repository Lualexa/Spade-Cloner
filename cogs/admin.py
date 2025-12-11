import sys, discord
from typing import Callable, Literal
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
    def __init__(self, client: commands.Bot):
        self.client = client
        self.critical_modules = ["error"]

    # Management commands
    @commands.command()
    @commands.is_owner()
    async def load_module(self, ctx, module:str):
        response = await catch_module_errors(
            module,
            ["loading", "loaded"],
            lambda: self.client.load_extension(f"cogs.{module}")
        )

        print(response)

        await ctx.message.reply(response, mention_author = False)

    @commands.command()
    @commands.is_owner()
    async def unload_module(self, ctx, module:str):
        if module in self.critical_modules:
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
    async def reload_module(self, ctx, module:str):
        if module in self.critical_modules:
            raise CriticalCog

        response = await catch_module_errors(
            module,
            ["reloading", "reloaded"],
            lambda: self.client.reload_extension(f"cogs.{module}")
        )

        print(response)

        await ctx.message.reply(response, mention_author = False)


    @commands.command()
    @commands.is_owner()
    async def set_status(self, ctx, name:str, visibillity:str):
        valid_visibilities: list[str] = ["online", "idle", "dnd", "invisible"]
        if len(name) > 64:
            await ctx.message.reply(f"The name is too long...", mention_author = False)
            return

        if visibillity not in valid_visibilities:
            await ctx.message.reply(f"That's invalid! Use one of these: `{valid_visibilities}`", mention_author = False)
            return


        default_activity = discord.Activity(name=name, type=0)
        await self.client.change_presence(status=discord.Status(visibillity), activity=default_activity)

        await ctx.message.reply("Done x3", mention_author = False)


async def setup(client: commands.Bot):
    await client.add_cog(Admin(client))
