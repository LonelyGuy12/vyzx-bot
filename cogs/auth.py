"""
cogs/auth.py
────────────────────────────────────────────────────────────────
Auth commands: login (modal), logout, profile.
Tokens are stored in-memory per Discord user ID on bot.token_store.
"""

import discord
from discord.ext import commands

from utils.api import api


# ── Modal ─────────────────────────────────────────────────────────
class LoginModal(discord.ui.Modal, title="🔐 Login to VyzX Academy"):
    email = discord.ui.TextInput(
        label="Email",
        placeholder="you@example.com",
        style=discord.TextStyle.short,
    )
    password = discord.ui.TextInput(
        label="Password",
        placeholder="••••••••",
        style=discord.TextStyle.short,
        min_length=1,
    )

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        status, data = await api.login(
            str(self.email.value), str(self.password.value)
        )

        if status == 200 and isinstance(data, dict):
            token = data.get("access_token") or data.get("token")
            if token:
                interaction.client.token_store[interaction.user.id] = token
                await interaction.followup.send(
                    "✅ Logged in successfully! Your session is now active.",
                    ephemeral=True,
                )
                return
        detail = data.get("detail", "Invalid credentials.") if isinstance(data, dict) else str(data)
        await interaction.followup.send(f"❌ Login failed: {detail}", ephemeral=True)


# ── Cog ───────────────────────────────────────────────────────────
class Auth(commands.Cog):
    """Authentication commands for VyzX Academy."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    def _token(self, user_id: int) -> str | None:
        return self.bot.token_store.get(user_id)

    # /login
    @discord.app_commands.command(name="login", description="Log in to your VyzX Academy account.")
    async def login(self, interaction: discord.Interaction) -> None:
        if self.bot.token_store.get(interaction.user.id):
            await interaction.response.send_message(
                "⚠️ You're already logged in. Use `/logout` first to switch accounts.",
                ephemeral=True,
            )
            return
        await interaction.response.send_modal(LoginModal())

    # /logout
    @discord.app_commands.command(name="logout", description="Log out of your VyzX Academy session.")
    async def logout(self, interaction: discord.Interaction) -> None:
        if interaction.user.id in self.bot.token_store:
            del self.bot.token_store[interaction.user.id]
            await interaction.response.send_message("👋 Logged out successfully.", ephemeral=True)
        else:
            await interaction.response.send_message(
                "⚠️ You're not logged in.", ephemeral=True
            )

    # /profile
    @discord.app_commands.command(name="profile", description="View your VyzX Academy profile.")
    async def profile(self, interaction: discord.Interaction) -> None:
        token = self._token(interaction.user.id)
        if not token:
            await interaction.response.send_message(
                "🔒 You need to `/login` first.", ephemeral=True
            )
            return
        await interaction.response.defer(ephemeral=True)
        status, data = await api.get_me(token)
        if status != 200 or not isinstance(data, dict):
            await interaction.followup.send("❌ Failed to fetch profile.", ephemeral=True)
            return

        embed = discord.Embed(
            title=f"👤 {data.get('full_name', 'Unknown')}",
            color=discord.Color.blurple(),
        )
        embed.add_field(name="Email", value=data.get("email", "—"), inline=False)
        embed.add_field(name="User ID", value=data.get("id", "—"), inline=True)
        embed.add_field(name="Verified", value="✅" if data.get("is_verified") else "❌", inline=True)
        embed.add_field(name="Role", value=data.get("role", "student").capitalize(), inline=True)
        if data.get("avatar_url"):
            embed.set_thumbnail(url=data["avatar_url"])
        await interaction.followup.send(embed=embed, ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Auth(bot))
