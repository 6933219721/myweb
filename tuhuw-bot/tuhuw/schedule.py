"""What to send and when: reminders before a deadline, the morning digest, the week view."""

from __future__ import annotations

from collections import Counter
from datetime import date, datetime, time, timedelta

from .parser import BANGKOK, describe_due
from .store import Task

DIGEST_TIME = time(8, 0)
PRIORITY_MARK = {"high": "🔴", "medium": "🟡", "low": "⚪"}


def reminders_due(tasks: list[Task], now: datetime) -> list[tuple[Task, str]]:
    """Each open task gets at most one ping 24h before and one 2h before it is due.

    If the bot was offline and both windows have passed, only the 2h ping is sent.
    """
    out = []
    for t in tasks:
        if t.done or t.due <= now:
            continue
        left = t.due - now
        if left <= timedelta(hours=2) and not t.reminded_2h:
            out.append((t, "2h"))
        elif left <= timedelta(hours=24) and not t.reminded_24h and not t.reminded_2h:
            out.append((t, "24h"))
    return out


def reminder_text(task: Task, kind: str, now: datetime) -> str:
    lead = "⏰ Soon!" if kind == "2h" else "🐾 Tomorrow-ish:"
    return f"{lead} **{task.title}** ({task.subject}) · due {describe_due(task.due, now)}"


def digest_should_run(now: datetime, last_run: str | None) -> bool:
    """True once per day, at or after 08:00 Bangkok time."""
    local = now.astimezone(BANGKOK)
    return local.time() >= DIGEST_TIME and last_run != local.date().isoformat()


def line(task: Task, now: datetime) -> str:
    return f"`#{task.id}` {PRIORITY_MARK[task.priority]} **{task.title}** · {task.subject} · {describe_due(task.due, now)}"


def digest_text(tasks: list[Task], now: datetime) -> str:
    """The morning message. Overdue first, then today, then the next 2 days."""
    local = now.astimezone(BANGKOK)
    today = local.date()
    open_ = [t for t in tasks if not t.done]
    overdue = [t for t in open_ if t.due < local]
    due_today = [t for t in open_ if t.due >= local and t.due.date() == today]
    soon = [t for t in open_ if today < t.due.date() <= today + timedelta(days=2)]

    parts = ["อรุณสวัสดิ์เจ้า ☕"]
    if not (overdue or due_today or soon):
        parts.append("Nothing due in the next 3 days. Tuhuw says: enjoy your tea. 🐾")
        return "\n".join(parts)
    if overdue:
        parts.append("\n**Overdue**")
        parts += [line(t, local) for t in overdue]
    if due_today:
        parts.append("\n**Today**")
        parts += [line(t, local) for t in due_today]
    if soon:
        parts.append("\n**Next 2 days**")
        parts += [line(t, local) for t in soon]
    parts.append("\nTick one off with `/done <number>`.")
    return "\n".join(parts)


def week_load(tasks: list[Task], start: date) -> list[tuple[date, int]]:
    """Open tasks per day for 7 days from start."""
    counts = Counter(t.due.astimezone(BANGKOK).date() for t in tasks if not t.done)
    return [(start + timedelta(days=i), counts.get(start + timedelta(days=i), 0)) for i in range(7)]


def week_text(tasks: list[Task], now: datetime) -> str:
    local = now.astimezone(BANGKOK)
    rows = []
    for day, n in week_load(tasks, local.date()):
        bar = "🍵" * n if n else "·"
        warn = "  ← busy day" if n >= 3 else ""
        rows.append(f"`{day.strftime('%a %d')}` {bar}{warn}")
    return "**This week**\n" + "\n".join(rows)
