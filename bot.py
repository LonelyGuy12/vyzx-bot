"""
bot.py – Entry point for the Vyzx Discord bot
─────────────────────────────────────────────────────────────────
Run with:
    python bot.py

Requirements:
    pip install -r requirements.txt
"""

import asyncio
import logging
import os
from pathlib import Path

import discord
from discord.ext import commands
from dotenv import load_dotenv

# ── Environment ───────────────────────────────────────────────────
load_dotenv()
TOKEN: str = os.environ["DISCORD_TOKEN"]

# ── Logging ───────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("vyzx-bot")

# ── Intents ───────────────────────────────────────────────────────
intents = discord.Intents.default()
intents.message_content = True   # required for prefix commands
intents.members = True            # optional: needed for member events


# ── Bot Subclass ──────────────────────────────────────────────────
class VyzxBot(commands.Bot):
    """Custom Bot subclass for clean startup / teardown handling."""

    def __init__(self) -> None:
        super().__init__(
            command_prefix="!",
            intents=intents,
            help_command=commands.DefaultHelpCommand(),
        )
        # Maps Discord user ID → VyzX Academy bearer token (in-memory)
        self.token_store: dict[int, str] = {}

    async def setup_hook(self) -> None:
        """Called once, before the bot connects. Load all cogs here."""
        cogs_dir = Path(__file__).parent / "cogs"
        for cog_file in cogs_dir.glob("*.py"):
            if cog_file.stem.startswith("_"):
                continue  # skip __init__.py and private files
            extension = f"cogs.{cog_file.stem}"
            try:
                await self.load_extension(extension)
                log.info("Loaded cog: %s", extension)
            except Exception as exc:
                log.error("Failed to load cog %s: %s", extension, exc)

        # Sync slash commands to the guild instantly (dev mode).
        # Global sync can take up to 1 hour; guild sync is immediate.
        GUILD_ID = int(os.getenv("DISCORD_GUILD_ID", "1444152857250103336"))
        guild = discord.Object(id=GUILD_ID)
        self.tree.copy_global_to(guild=guild)
        synced = await self.tree.sync(guild=guild)
        log.info("Synced %d slash command(s) to guild %s.", len(synced), GUILD_ID)

    async def on_ready(self) -> None:
        log.info("Logged in as %s (ID: %s)", self.user, self.user.id)
        log.info("Connected to %d guild(s).", len(self.guilds))
        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name="for !help | /ping",
            )
        )

    async def on_command_error(
        self, ctx: commands.Context, error: commands.CommandError
    ) -> None:
        """Global error handler for prefix commands."""
        if isinstance(error, commands.CommandNotFound):
            return  # silently ignore unknown commands
        if isinstance(error, commands.MissingRequiredArgument):
            await ctx.send(f"⚠️ Missing argument: `{error.param.name}`")
        elif isinstance(error, commands.MissingPermissions):
            await ctx.send("🚫 You don't have permission to use this command.")
        else:
            log.error("Unhandled command error: %s", error)
            await ctx.send("❌ An unexpected error occurred.")


# ── Main ──────────────────────────────────────────────────────────
async def main() -> None:
    async with VyzxBot() as bot:
        await bot.start(TOKEN)


if __name__ == "__main__":
    asyncio.run(main())
