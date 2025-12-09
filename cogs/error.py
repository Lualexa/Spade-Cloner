import sys
from discord.ext import commands


class GlobalErrorHandler(commands.Cog):
    def __init__(self, client: commands.Bot):
        self.client = client

    @commands.Cog.listener()
    async def on_command_error(self, ctx, error):

        # Get original error if error has a cause
        if error.__cause__:
            error = getattr(error, "__cause__", error)

        # Ignore command not found
        if isinstance(error, commands.CommandNotFound):
            return

        # Get the handler for this error
        error_handler = getattr(self, type(error).__name__, None)
        if error_handler:
            answer = error_handler(error)
        else:
            if ctx.cog and ctx.cog._get_overridden_method(ctx.cog.cog_command_error) is None:
                answer = "Something went wrong"
            else:
                print(type(error), error)
                return

        await ctx.message.reply(answer, mention_author = False)

    # Errors being handled
    def BotMissingPermissions(self, error):
        return f"I do not have the {error.missing_perms} permission to do that"

    def MissingRequiredArgument(self, error):
        return f"Missing parameter {error.param}"

    def TooManyArguments(self, error):
        return "Too many arguments"

    def BadArgument(self, error):
        return f"Invalid argument, {error}"

    def ChannelNotFound(self, error):
        return f"Could not fetch channel `{error.argument}`"

    def ChannelNotReadable(self, error):
        return f"I do not have permission to read that channel"

    def MessageNotFound(self, error):
        return f"Could not fetch message `{error.argument}`"

    def MaxConcurrencyReached(self, error):
        return f"Sorry, This command was busy"

    def NotOwner(self, error):
        return "no"

    def DatabaseError(self, error):
        return f"Database error: `{error.args[0]}`"

    def CriticalCog(self, error):
        return "Cannot unload a critical cog"


async def setup(bot: commands.Bot):
    await bot.add_cog(GlobalErrorHandler(bot))
