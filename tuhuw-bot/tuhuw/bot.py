"""Discord side of Tuhuw Bot. All rules live in parser.py, store.py and schedule.py.

Run:  python -m tuhuw.bot   (needs DISCORD_TOKEN and OWNER_ID, see README)
"""

from __future__ import annotations

import logging
import os
from datetime import datetime

import discord
from discord import app_commands
from discord.ext import tasks

from .parser import BANGKOK, ParseError, describe_due, parse_task
from .schedule import (PRIORITY_MARK, digest_should_run, digest_text, line, reminder_text,
                       reminders_due, week_text)
from .store import Store

log = logging.getLogger("tuhuw")

TUHUW_COLOR = discord.Color.from_rgb(201, 168, 106)


def now() -> datetime:
    return datetime.now(BANGKOK)


class UndoAdd(discord.ui.View):
    """A short-lived Undo button under each "Added" message."""

    def __init__(self, store: Store, owner_id: int, task_id: int):
        super().__init__(timeout=600)
        self.store, self.owner_id, self.task_id = store, owner_id, task_id

    @discord.ui.button(label="Undo", style=discord.ButtonStyle.secondary)
    async def undo(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message("Only Minmin can do that.", ephemeral=True)
            return
        self.store.delete(self.owner_id, self.task_id)
        button.disabled = True
        await interaction.response.edit_message(content="Removed. 🐾", embed=None, view=self)


class TuhuwBot(discord.Client):
    def __init__(self, store: Store, owner_id: int, guild_id: int | None):
        super().__init__(intents=discord.Intents.default())
        self.store, self.owner_id, self.guild_id = store, owner_id, guild_id
        self.tree = app_commands.CommandTree(self)
        self.tree.interaction_check = self._only_owner
        register_commands(self)

    async def _only_owner(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id == self.owner_id:
            return True
        await interaction.response.send_message("This is Minmin's personal bot. 🐾", ephemeral=True)
        return False

    async def setup_hook(self) -> None:
        if self.guild_id:  # commands show up instantly in one server
            guild = discord.Object(id=self.guild_id)
            self.tree.copy_global_to(guild=guild)
            await self.tree.sync(guild=guild)
        else:  # global commands can take up to an hour to appear
            await self.tree.sync()
        self.heartbeat.start()

    async def dm_owner(self, text: str) -> None:
        user = self.get_user(self.owner_id) or await self.fetch_user(self.owner_id)
        await user.send(text)

    @tasks.loop(minutes=1)
    async def heartbeat(self) -> None:
        current = now()
        for task, kind in reminders_due(self.store.all_open(), current):
            try:
                await self.dm_owner(reminder_text(task, kind, current))
                self.store.mark_reminded(task.id, kind)
            except discord.HTTPException:
                log.exception("Could not send reminder for task %s; will retry next minute", task.id)
        if digest_should_run(current, self.store.get_meta("last_digest")):
            try:
                await self.dm_owner(digest_text(self.store.open_tasks(self.owner_id), current))
                self.store.set_meta("last_digest", current.date().isoformat())
            except discord.HTTPException:
                log.exception("Could not send the morning digest; will retry next minute")

    @heartbeat.before_loop
    async def _wait_until_ready(self) -> None:
        await self.wait_until_ready()


def register_commands(bot: TuhuwBot) -> None:
    tree, store, owner = bot.tree, bot.store, bot.owner_id

    @tree.command(description="Add a task, e.g. calc pset 4 fri 8am !high")
    @app_commands.describe(note="What, when, and optionally a subject and !high / !low")
    async def add(interaction: discord.Interaction, note: str):
        try:
            parsed = parse_task(note, now())
        except ParseError as err:
            await interaction.response.send_message(f"Hmm. {err}", ephemeral=True)
            return
        task = store.add(owner, parsed, now())
        embed = discord.Embed(title=f"{PRIORITY_MARK[task.priority]} {task.title}", color=TUHUW_COLOR)
        embed.add_field(name="Subject", value=task.subject)
        embed.add_field(name="Due", value=describe_due(task.due, now()))
        embed.set_footer(text=f"#{task.id} · Tuhuw will remind you 24h and 2h before")
        await interaction.response.send_message("Added!", embed=embed, view=UndoAdd(store, owner, task.id))

    @tree.command(name="list", description="Open tasks, soonest first")
    @app_commands.describe(subject="Only this subject, e.g. Calculus")
    async def list_(interaction: discord.Interaction, subject: str | None = None):
        open_ = store.open_tasks(owner, subject)
        if not open_:
            await interaction.response.send_message("No open tasks. Time for tea. 🍵")
            return
        shown = [line(t, now()) for t in open_[:20]]
        more = f"\n…and {len(open_) - 20} more" if len(open_) > 20 else ""
        await interaction.response.send_message("\n".join(shown) + more)

    @tree.command(description="Tick a task off")
    @app_commands.describe(number="The task number shown as #12")
    async def done(interaction: discord.Interaction, number: int):
        task = store.set_done(owner, number, True, now())
        if task is None:
            await interaction.response.send_message(f"I can't find task #{number}.", ephemeral=True)
            return
        await interaction.response.send_message(f"Done: **{task.title}**. Tuhuw is happy! 🐾  (`/undo {number}` to undo)")

    @tree.command(description="Bring a ticked task back")
    async def undo(interaction: discord.Interaction, number: int):
        task = store.set_done(owner, number, False, now())
        msg = f"Back on the list: **{task.title}**" if task else f"I can't find task #{number}."
        await interaction.response.send_message(msg, ephemeral=task is None)

    @tree.command(description="Delete a task for good")
    async def delete(interaction: discord.Interaction, number: int):
        task = store.get(owner, number)
        if task is None:
            await interaction.response.send_message(f"I can't find task #{number}.", ephemeral=True)
            return
        store.delete(owner, number)
        await interaction.response.send_message(f"Deleted #{number}: {task.title}")

    @tree.command(description="How heavy is this week?")
    async def week(interaction: discord.Interaction):
        await interaction.response.send_message(week_text(store.open_tasks(owner), now()))

    @tree.command(description="Show the morning summary now")
    async def today(interaction: discord.Interaction):
        await interaction.response.send_message(digest_text(store.open_tasks(owner), now()))


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    token = os.environ.get("DISCORD_TOKEN")
    owner = os.environ.get("OWNER_ID")
    if not token or not owner or not owner.isdigit():
        raise SystemExit("Set DISCORD_TOKEN and OWNER_ID first (see README).")
    guild = os.environ.get("GUILD_ID")
    store = Store(os.environ.get("TUHUW_DB", "tuhuw.db"))
    TuhuwBot(store, int(owner), int(guild) if guild and guild.isdigit() else None).run(token, log_handler=None)


if __name__ == "__main__":
    main()
