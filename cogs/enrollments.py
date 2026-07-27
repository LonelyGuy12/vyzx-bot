"""
cogs/enrollments.py
────────────────────────────────────────────────────────────────
Commands: /my-courses, /enroll, /unenroll, /check-enrollment
"""

import discord
from discord.ext import commands

from utils.api import api

STATUS_EMOJI = {
    "active": "✅",
    "completed": "🏆",
    "cancelled": "❌",
    "pending": "⏳",
}


class Enrollments(commands.Cog):
    """Enrollment management commands."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    def _token(self, user_id: int) -> str | None:
        return self.bot.token_store.get(user_id)

    def _require_login(self, interaction: discord.Interaction) -> str | None:
        """Returns token or None; caller must check and respond if None."""
        return self._token(interaction.user.id)

    # /my-courses
    @discord.app_commands.command(
        name="my-courses", description="List the courses you're enrolled in."
    )
    @discord.app_commands.describe(
        status="Filter by enrollment status",
        page="Page number (default 1)",
    )
    @discord.app_commands.choices(
        status=[
            discord.app_commands.Choice(name="Active", value="active"),
            discord.app_commands.Choice(name="Completed", value="completed"),
            discord.app_commands.Choice(name="Cancelled", value="cancelled"),
        ]
    )
    async def my_courses(
        self,
        interaction: discord.Interaction,
        status: discord.app_commands.Choice[str] | None = None,
        page: int = 1,
    ) -> None:
        token = self._require_login(interaction)
        if not token:
            await interaction.response.send_message("🔒 Please `/login` first.", ephemeral=True)
            return

        await interaction.response.defer(ephemeral=True)
        limit = 8
        skip = (page - 1) * limit
        api_status, data = await api.list_my_enrollments(
            token, skip=skip, limit=limit, status=status.value if status else None
        )

        if api_status != 200 or not isinstance(data, dict):
            await interaction.followup.send("❌ Failed to fetch enrollments.", ephemeral=True)
            return

        enrollments = data.get("items") or data.get("enrollments") or []
        total = data.get("total", len(enrollments))

        if not enrollments:
            await interaction.followup.send("📭 You have no enrollments yet. Use `/enroll <course_id>` to get started!")
            return

        embed = discord.Embed(
            title="🎓 My Enrollments",
            description=f"Page **{page}** · {total} total",
            color=discord.Color.blurple(),
        )

        for enr in enrollments:
            course = enr.get("course") or {}
            enr_status = enr.get("status", "active")
            emoji = STATUS_EMOJI.get(enr_status, "•")
            progress = enr.get("progress_percentage")
            progress_str = f" · {progress:.0f}% done" if progress is not None else ""
            embed.add_field(
                name=f"{emoji} {course.get('title') or enr.get('course_id', 'Unknown')}",
                value=(
                    f"Status: **{enr_status.capitalize()}**{progress_str}\n"
                    f"Enrollment ID: `{enr.get('id', '?')}`"
                ),
                inline=False,
            )

        total_pages = max(1, (total + limit - 1) // limit)
        embed.set_footer(text=f"Page {page}/{total_pages}")
        await interaction.followup.send(embed=embed, ephemeral=True)

    # /enroll
    @discord.app_commands.command(
        name="enroll", description="Enroll in a VyzX Academy course."
    )
    @discord.app_commands.describe(course_id="The course ID (from /courses)")
    async def enroll(self, interaction: discord.Interaction, course_id: str) -> None:
        token = self._require_login(interaction)
        if not token:
            await interaction.response.send_message("🔒 Please `/login` first.", ephemeral=True)
            return

        await interaction.response.defer(ephemeral=True)
        status, data = await api.enroll(course_id, token)

        if status in (200, 201):
            course_title = (data.get("course") or {}).get("title") if isinstance(data, dict) else None
            name = f'**{course_title}**' if course_title else f'course `{course_id}`'
            await interaction.followup.send(
                f"🎉 Successfully enrolled in {name}! Use `/lessons {course_id}` to start learning.",
                ephemeral=True,
            )
        else:
            detail = data.get("detail", "Enrollment failed.") if isinstance(data, dict) else str(data)
            await interaction.followup.send(f"❌ {detail}", ephemeral=True)

    # /unenroll
    @discord.app_commands.command(
        name="unenroll", description="Cancel an enrollment by its enrollment ID."
    )
    @discord.app_commands.describe(enrollment_id="The enrollment ID (from /my-courses)")
    async def unenroll(self, interaction: discord.Interaction, enrollment_id: str) -> None:
        token = self._require_login(interaction)
        if not token:
            await interaction.response.send_message("🔒 Please `/login` first.", ephemeral=True)
            return

        await interaction.response.defer(ephemeral=True)
        status, data = await api.cancel_enrollment(enrollment_id, token)

        if status == 200:
            await interaction.followup.send("✅ Enrollment cancelled.", ephemeral=True)
        else:
            detail = data.get("detail", "Failed to cancel.") if isinstance(data, dict) else str(data)
            await interaction.followup.send(f"❌ {detail}", ephemeral=True)

    # /check-enrollment
    @discord.app_commands.command(
        name="check-enrollment", description="Check if you're enrolled in a course."
    )
    @discord.app_commands.describe(course_id="The course ID to check")
    async def check_enrollment(self, interaction: discord.Interaction, course_id: str) -> None:
        token = self._require_login(interaction)
        if not token:
            await interaction.response.send_message("🔒 Please `/login` first.", ephemeral=True)
            return

        await interaction.response.defer(ephemeral=True)
        status, data = await api.check_enrollment(course_id, token)

        enrolled = False
        if status == 200 and isinstance(data, dict):
            enrolled = data.get("enrolled") or data.get("is_enrolled") or False

        if enrolled:
            await interaction.followup.send(f"✅ You **are** enrolled in course `{course_id}`.", ephemeral=True)
        else:
            await interaction.followup.send(
                f"❌ You are **not** enrolled in course `{course_id}`. Use `/enroll {course_id}` to join.",
                ephemeral=True,
            )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Enrollments(bot))
