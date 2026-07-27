"""
cogs/reviews.py
────────────────────────────────────────────────────────────────
Commands: /reviews, /review-add
"""

import discord
from discord.ext import commands

from utils.api import api


def _stars(rating: int) -> str:
    return "⭐" * rating + "☆" * (5 - rating)


class ReviewModal(discord.ui.Modal):
    def __init__(self, course_id: str) -> None:
        super().__init__(title="✍️ Write a Review")
        self.course_id = course_id

    rating_input = discord.ui.TextInput(
        label="Rating (1–5)",
        placeholder="5",
        min_length=1,
        max_length=1,
        style=discord.TextStyle.short,
    )
    comment_input = discord.ui.TextInput(
        label="Comment",
        placeholder="Share your experience...",
        style=discord.TextStyle.paragraph,
        min_length=10,
        max_length=500,
    )

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)

        try:
            rating = int(self.rating_input.value)
            if not 1 <= rating <= 5:
                raise ValueError
        except ValueError:
            await interaction.followup.send("❌ Rating must be a number between 1 and 5.", ephemeral=True)
            return

        token = interaction.client.token_store.get(interaction.user.id)
        if not token:
            await interaction.followup.send("🔒 Please `/login` first.", ephemeral=True)
            return

        status, data = await api.create_review(
            self.course_id, rating, str(self.comment_input.value), token
        )

        if status in (200, 201):
            await interaction.followup.send(
                f"✅ Review submitted! {_stars(rating)}\n> {self.comment_input.value}",
                ephemeral=True,
            )
        else:
            detail = data.get("detail", "Failed to submit review.") if isinstance(data, dict) else str(data)
            await interaction.followup.send(f"❌ {detail}", ephemeral=True)


class Reviews(commands.Cog):
    """Course review commands."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    # /reviews
    @discord.app_commands.command(
        name="reviews", description="View reviews for a course."
    )
    @discord.app_commands.describe(
        course_id="The course ID (from /courses)",
        page="Page number (default 1)",
    )
    async def reviews(
        self,
        interaction: discord.Interaction,
        course_id: str,
        page: int = 1,
    ) -> None:
        await interaction.response.defer()
        limit = 6
        skip = (page - 1) * limit
        status, data = await api.list_reviews(course_id, skip=skip, limit=limit)

        if status != 200 or not isinstance(data, dict):
            await interaction.followup.send("❌ Failed to fetch reviews.", ephemeral=True)
            return

        review_list = data.get("items") or data.get("reviews") or []
        total = data.get("total", len(review_list))

        if not review_list:
            await interaction.followup.send(
                f"📭 No reviews yet for course `{course_id}`. Be the first — use `/review-add {course_id}`!"
            )
            return

        avg = data.get("average_rating")
        avg_str = f" · Avg: {avg:.1f} ⭐" if avg else ""
        embed = discord.Embed(
            title=f"💬 Reviews — Course `{course_id}`",
            description=f"Page **{page}** · {total} review(s){avg_str}",
            color=discord.Color.gold(),
        )

        for rev in review_list:
            reviewer = rev.get("user") or {}
            name = reviewer.get("full_name") or reviewer.get("name") or "Anonymous"
            rating = rev.get("rating", 0)
            embed.add_field(
                name=f"{_stars(rating)} — {name}",
                value=rev.get("comment") or "No comment.",
                inline=False,
            )

        total_pages = max(1, (total + limit - 1) // limit)
        embed.set_footer(text=f"Page {page}/{total_pages} · Use /review-add <course_id> to add yours")
        await interaction.followup.send(embed=embed)

    # /review-add
    @discord.app_commands.command(
        name="review-add", description="Write a review for a course."
    )
    @discord.app_commands.describe(course_id="The course ID to review")
    async def review_add(self, interaction: discord.Interaction, course_id: str) -> None:
        if not self.bot.token_store.get(interaction.user.id):
            await interaction.response.send_message("🔒 Please `/login` first.", ephemeral=True)
            return
        modal = ReviewModal(course_id=course_id)
        await interaction.response.send_modal(modal)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Reviews(bot))
