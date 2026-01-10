import sys
from discord.ext.commands import Bot, Cog, CommandNotFound, Context

from logger import Logger


class GlobalErrorHandler(Cog):
    def __init__(self, client: Bot):
        self.client = client
        self.logger = Logger()

    @Cog.listener()
    async def on_command_error(self, ctx:Context, error):

        self.logger.opt(exception=error).error("Something went wrong")

        # Get original error if error has a cause
        if error.__cause__:
            error = getattr(error, "__cause__", error)

        # Ignore command not found
        if isinstance(error, CommandNotFound):
            return

        answer: str = self.GeneralError(error)

        # Get the handler for this error
        error_handler = getattr(self, type(error).__name__, None)
        if error_handler:
            answer = error_handler(error)
        elif not ctx.cog or ctx.cog._get_overridden_method(ctx.cog.cog_command_error) is not None:
            return

        print(answer)
        await ctx.channel.send(content=answer)

    # API Error
    def HTTPException(self, error) -> str:
        return f"Discord API Error: {error}"

    # General error
    def GeneralError(self, error) -> str:
        return f"Something went wrong..."

    # Errors being handled
    def BotMissingPermissions(self, error) -> str:
        return f"I can't do {error.missing_perms} stuff.."

    def MissingRequiredArgument(self, error) -> str:
        return f"I need this parameter too `{error.param}` :3"

    def TooManyArguments(self, error) -> str:
        return "Too many arguments!"

    def BadArgument(self, error) -> str:
        return f"Invalid argument, {error}"

    def ChannelNotFound(self, error) -> str:
        return f"Could not find channel `{error.argument}`"

    def ChannelNotReadable(self, error) -> str:
        return f"I can't interact with that channel"

    def MessageNotFound(self, error) -> str:
        return f"I can't find this message.. `{error.argument}`"

    def MaxConcurrencyReached(self, error) -> str:
        return f"I'm already doing something.. hold on ;-;"

    def NotOwner(self, error) -> str:
        return "no"

    # Pydantic
    def ValidationError(self, error) -> str:
        return "There was a mismatch with the archived data structure.. check logs :/"

    # Custom

    def CriticalCog(self, error) -> str:
        return "That's a critical module, I'm not unloading that >:3"
    
    # ============= Webhooks =============
    def NoWebhook(self, error) -> str:
        return "Something went wrong and the code tried to do webhook operations with no webhook..."
    
    # ============= Archive ==============
    def ArchiveDirectoryNotFound(self, error) -> str:
        return "The archive directory wasn't set (Config file issues)"

    def ArchiveLoadingFaied(self, error) -> str:
        return "Some archive metadata failed to load.. :/"
    
    def NoArchiveChannelStream(self, error) -> str:
        return "Something went very wrong and the channel stream is null ??"

    def NoArchiveChannelID(self, error) -> str:
        return "No channel ID passed"

    def InvalidArchivedChannelID(self, error) -> str:
        return "That.. isn't a valid channel ID"

    def ChannelNotArchived(self, error) -> str:
        return "This channel isn't in the archive (or maybe you sent the wrong ID ?)"

    def ArchiveStatisticsError(self, error) -> str:
        return "It finished but the statistics are corrupt for some reason"


async def setup(bot: Bot):
    await bot.add_cog(GlobalErrorHandler(bot))
