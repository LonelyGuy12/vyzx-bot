"""
cogs/general.py
─────────────────────────────────────────────────────────────────
A sample Cog that groups general-purpose commands.
Add more commands here or create new cog files in this folder.
"""

import discord
from discord.ext import commands


class General(commands.Cog):
    """General-purpose commands."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    # ── Slash Commands ────────────────────────────────────────────
    @discord.app_commands.command(name="ping", description="Check the bot's latency.")
    async def ping(self, interaction: discord.Interaction) -> None:
        latency_ms = round(self.bot.latency * 1000)
        await interaction.response.send_message(
            f"🏓 Pong! Latency: **{latency_ms} ms**", ephemeral=True
        )

    @discord.app_commands.command(name="hello", description="Say hello to the bot.")
    async def hello(self, interaction: discord.Interaction) -> None:
        await interaction.response.send_message(
            f"👋 Hello, {interaction.user.mention}!", ephemeral=True
        )

    # ── Prefix Commands ───────────────────────────────────────────
    @commands.command(name="ping", help="Check the bot's latency.")
    async def ping(self, ctx: commands.Context) -> None:
        latency_ms = round(self.bot.latency * 1000)
        await ctx.send(f"🏓 Pong! Latency: **{latency_ms} ms**")

    @commands.command(name="info", help="Display basic bot information.")
    async def info(self, ctx: commands.Context) -> None:
        embed = discord.Embed(
            title="Bot Info",
            color=discord.Color.blurple(),
        )
        embed.add_field(name="Guilds", value=len(self.bot.guilds))
        embed.add_field(name="Latency", value=f"{round(self.bot.latency * 1000)} ms")
        await ctx.send(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(General(bot))
