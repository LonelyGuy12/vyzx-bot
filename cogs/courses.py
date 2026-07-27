"""
cogs/courses.py
────────────────────────────────────────────────────────────────
Commands: /courses, /course, /categories, /tags
"""

import discord
from discord.ext import commands

from utils.api import api

LEVEL_CHOICES = [
    discord.app_commands.Choice(name="Beginner", value="beginner"),
    discord.app_commands.Choice(name="Intermediate", value="intermediate"),
    discord.app_commands.Choice(name="Advanced", value="advanced"),
]


def _star_rating(rating: float | None) -> str:
    if rating is None:
        return "No ratings"
    full = int(rating)
    return "⭐" * full + ("½" if rating - full >= 0.5 else "") + f" ({rating:.1f})"


class Courses(commands.Cog):
    """Course browsing commands."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    def _token(self, user_id: int) -> str | None:
        return self.bot.token_store.get(user_id)

    # /courses
    @discord.app_commands.command(name="courses", description="Browse VyzX Academy courses.")
    @discord.app_commands.describe(
        search="Search by keyword",
        level="Filter by difficulty level",
        free_only="Show only free courses",
        featured="Show only featured courses",
        page="Page number (default 1)",
    )
    @discord.app_commands.choices(level=LEVEL_CHOICES)
    async def courses(
        self,
        interaction: discord.Interaction,
        search: str | None = None,
        level: discord.app_commands.Choice[str] | None = None,
        free_only: bool = False,
        featured: bool = False,
        page: int = 1,
    ) -> None:
        await interaction.response.defer()
        limit = 8
        skip = (page - 1) * limit
        token = self._token(interaction.user.id)

        status, data = await api.list_courses(
            token=token,
            search=search,
            level=level.value if level else None,
            is_free=True if free_only else None,
            is_featured=True if featured else None,
            skip=skip,
            limit=limit,
        )

        if status != 200 or not isinstance(data, dict):
            await interaction.followup.send("❌ Failed to fetch courses.", ephemeral=True)
            return

        courses_list = data.get("items") or data.get("courses") or []
        total = data.get("total", len(courses_list))

        if not courses_list:
            await interaction.followup.send("📭 No courses found matching your filters.")
            return

        embed = discord.Embed(
            title="📚 VyzX Academy — Courses",
            description=f"Page **{page}** · {total} total course(s)",
            color=discord.Color.blurple(),
        )
        if search:
            embed.description += f' · Search: `{search}`'

        for course in courses_list:
            tags_str = ""
            if course.get("tags"):
                tags_str = " · " + " ".join(f"`{t.get('name', t)}`" for t in course["tags"][:3])
            free_badge = " 🆓" if course.get("is_free") else ""
            featured_badge = " ⭐" if course.get("is_featured") else ""
            level_badge = f" · {course.get('level', '').capitalize()}" if course.get("level") else ""
            embed.add_field(
                name=f"{course.get('title', 'Untitled')}{free_badge}{featured_badge}",
                value=(
                    f"{course.get('short_description') or course.get('description') or 'No description'}".strip()[:120]
                    + f"\n🆔 `{course.get('id', '?')}`{level_badge}{tags_str}"
                ),
                inline=False,
            )

        total_pages = max(1, (total + limit - 1) // limit)
        embed.set_footer(text=f"Page {page}/{total_pages} · Use /course <id> for details")
        await interaction.followup.send(embed=embed)

    # /course
    @discord.app_commands.command(name="course", description="Get detailed info about a course.")
    @discord.app_commands.describe(course_id="The course ID (from /courses)")
    async def course(self, interaction: discord.Interaction, course_id: str) -> None:
        await interaction.response.defer()
        token = self._token(interaction.user.id)
        status, data = await api.get_course(course_id, token=token)

        if status != 200 or not isinstance(data, dict):
            detail = data.get("detail", "Course not found.") if isinstance(data, dict) else "Not found."
            await interaction.followup.send(f"❌ {detail}", ephemeral=True)
            return

        embed = discord.Embed(
            title=data.get("title", "Untitled"),
            description=data.get("description") or data.get("short_description") or "No description.",
            color=discord.Color.brand_green() if data.get("is_free") else discord.Color.gold(),
        )
        embed.add_field(name="Level", value=data.get("level", "—").capitalize(), inline=True)
        embed.add_field(name="Price", value="Free 🆓" if data.get("is_free") else f"${data.get('price', '?')}", inline=True)
        embed.add_field(name="Status", value=data.get("status", "—").capitalize(), inline=True)
        embed.add_field(name="Rating", value=_star_rating(data.get("average_rating")), inline=True)
        embed.add_field(name="Enrolled", value=str(data.get("enrollment_count", "—")), inline=True)
        embed.add_field(name="Course ID", value=f"`{data.get('id', '?')}`", inline=True)

        if data.get("thumbnail_url"):
            embed.set_image(url=data["thumbnail_url"])
        if data.get("instructor"):
            instr = data["instructor"]
            name = instr.get("full_name") or instr.get("name") or "Unknown"
            embed.set_author(name=f"Instructor: {name}")

        if data.get("tags"):
            embed.add_field(
                name="Tags",
                value=" ".join(f"`{t.get('name', t)}`" for t in data["tags"]),
                inline=False,
            )

        embed.set_footer(text="Use /lessons <course_id> to see the curriculum")
        await interaction.followup.send(embed=embed)

    # /categories
    @discord.app_commands.command(name="categories", description="List all course categories.")
    async def categories(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer()
        status, data = await api.list_categories()

        if status != 200:
            await interaction.followup.send("❌ Failed to fetch categories.", ephemeral=True)
            return

        items = data.get("items") or data.get("categories") or (data if isinstance(data, list) else [])
        if not items:
            await interaction.followup.send("📭 No categories found.")
            return

        embed = discord.Embed(title="🗂️ Course Categories", color=discord.Color.blurple())
        for cat in items:
            embed.add_field(
                name=cat.get("name", "Unknown"),
                value=f"ID: `{cat.get('id', '?')}` · {cat.get('description') or '—'}",
                inline=False,
            )
        await interaction.followup.send(embed=embed)

    # /tags
    @discord.app_commands.command(name="tags", description="List all available tags.")
    async def tags(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer()
        status, data = await api.list_tags()

        if status != 200:
            await interaction.followup.send("❌ Failed to fetch tags.", ephemeral=True)
            return

        items = data.get("items") or data.get("tags") or (data if isinstance(data, list) else [])
        if not items:
            await interaction.followup.send("📭 No tags found.")
            return

        embed = discord.Embed(title="🏷️ Available Tags", color=discord.Color.blurple())
        tag_names = [f"`{t.get('name', '?')}`" for t in items]
        embed.description = " · ".join(tag_names)
        await interaction.followup.send(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Courses(bot))
