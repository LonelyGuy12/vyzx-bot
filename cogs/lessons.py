"""
cogs/lessons.py
────────────────────────────────────────────────────────────────
Commands: /lessons, /lesson, /quizzes
"""

import discord
from discord.ext import commands

from utils.api import api


class Lessons(commands.Cog):
    """Lesson and quiz browsing commands."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    def _token(self, user_id: int) -> str | None:
        return self.bot.token_store.get(user_id)

    # /lessons
    @discord.app_commands.command(
        name="lessons", description="List all lessons in a course."
    )
    @discord.app_commands.describe(course_id="The course ID (from /courses)")
    async def lessons(self, interaction: discord.Interaction, course_id: str) -> None:
        await interaction.response.defer()
        token = self._token(interaction.user.id)
        status, data = await api.list_lessons(course_id, token=token)

        if status != 200 or not isinstance(data, dict):
            detail = data.get("detail", "Failed to fetch lessons.") if isinstance(data, dict) else "Failed."
            await interaction.followup.send(f"❌ {detail}", ephemeral=True)
            return

        lessons_list = data.get("items") or data.get("lessons") or []
        total = data.get("total", len(lessons_list))

        if not lessons_list:
            await interaction.followup.send("📭 No lessons found for this course.")
            return

        embed = discord.Embed(
            title=f"📖 Lessons — Course `{course_id}`",
            description=f"{total} lesson(s) total",
            color=discord.Color.blurple(),
        )

        for i, lesson in enumerate(lessons_list, 1):
            free_badge = " 🆓" if lesson.get("is_free") else " 🔒"
            duration = f" · ⏱ {lesson.get('duration_minutes')} min" if lesson.get("duration_minutes") else ""
            embed.add_field(
                name=f"{i}. {lesson.get('title', 'Untitled')}{free_badge}",
                value=f"ID: `{lesson.get('id', '?')}`{duration}",
                inline=False,
            )

        embed.set_footer(text="Use /lesson <course_id> <lesson_id> for details · /quizzes <lesson_id> for quizzes")
        await interaction.followup.send(embed=embed)

    # /lesson
    @discord.app_commands.command(
        name="lesson", description="Get details about a specific lesson."
    )
    @discord.app_commands.describe(
        course_id="The course ID",
        lesson_id="The lesson ID (from /lessons)",
    )
    async def lesson(
        self, interaction: discord.Interaction, course_id: str, lesson_id: str
    ) -> None:
        await interaction.response.defer()
        token = self._token(interaction.user.id)
        status, data = await api.get_lesson(course_id, lesson_id, token=token)

        if status != 200 or not isinstance(data, dict):
            detail = data.get("detail", "Lesson not found.") if isinstance(data, dict) else "Not found."
            await interaction.followup.send(f"❌ {detail}", ephemeral=True)
            return

        embed = discord.Embed(
            title=data.get("title", "Untitled Lesson"),
            description=data.get("description") or "No description.",
            color=discord.Color.green() if data.get("is_free") else discord.Color.orange(),
        )
        embed.add_field(name="Lesson ID", value=f"`{data.get('id', '?')}`", inline=True)
        embed.add_field(name="Access", value="🆓 Free" if data.get("is_free") else "🔒 Enrolled only", inline=True)
        if data.get("duration_minutes"):
            embed.add_field(name="Duration", value=f"⏱ {data['duration_minutes']} min", inline=True)
        if data.get("order"):
            embed.add_field(name="Order", value=str(data["order"]), inline=True)
        if data.get("video_url"):
            embed.add_field(name="Video", value=f"[Watch]({data['video_url']})", inline=True)

        resources = data.get("resources") or []
        if resources:
            res_text = "\n".join(
                f"• [{r.get('title', 'Resource')}]({r.get('url', '#')})" for r in resources[:5]
            )
            embed.add_field(name=f"Resources ({len(resources)})", value=res_text, inline=False)

        embed.set_footer(text=f"Use /quizzes {lesson_id} to see quizzes")
        await interaction.followup.send(embed=embed)

    # /quizzes
    @discord.app_commands.command(
        name="quizzes", description="List all quizzes for a lesson."
    )
    @discord.app_commands.describe(lesson_id="The lesson ID (from /lessons)")
    async def quizzes(self, interaction: discord.Interaction, lesson_id: str) -> None:
        await interaction.response.defer()
        status, data = await api.list_quizzes(lesson_id)

        if status != 200 or not isinstance(data, dict):
            detail = data.get("detail", "Failed to fetch quizzes.") if isinstance(data, dict) else "Failed."
            await interaction.followup.send(f"❌ {detail}", ephemeral=True)
            return

        quiz_list = data.get("items") or data.get("quizzes") or []
        total = data.get("total", len(quiz_list))

        if not quiz_list:
            await interaction.followup.send("📭 No quizzes found for this lesson.")
            return

        embed = discord.Embed(
            title=f"🧠 Quizzes — Lesson `{lesson_id}`",
            description=f"{total} quiz(zes)",
            color=discord.Color.purple(),
        )

        for quiz in quiz_list:
            q_count = len(quiz.get("questions") or [])
            embed.add_field(
                name=quiz.get("title", "Untitled Quiz"),
                value=(
                    f"ID: `{quiz.get('id', '?')}`\n"
                    f"Questions: {q_count or '—'} · "
                    f"Pass score: {quiz.get('pass_score', '—')}%"
                ),
                inline=False,
            )

        await interaction.followup.send(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Lessons(bot))
