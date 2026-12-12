"""Turn a quick note like "calc pset 4 fri 8am !high" into a task.

Pure functions only: no Discord, no database. That keeps every rule easy to test.
English and a few Thai words both work, because that is how Minmin types.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

BANGKOK = ZoneInfo("Asia/Bangkok")
DEFAULT_TIME = time(23, 59)

# shorthand -> subject name shown in lists
SUBJECTS = {
    "calc": "Calculus", "calculus": "Calculus", "แคล": "Calculus",
    "econ": "Economics", "eco": "Economics", "economics": "Economics", "เศรษฐ": "Economics",
    "cedt": "Computer Engineering", "comeng": "Computer Engineering", "cpe": "Computer Engineering",
    "prog": "Computer Engineering", "dsa": "Computer Engineering",
    "chinese": "Chinese", "จีน": "Chinese", "hsk": "Chinese",
    "law": "Law", "กฎหมาย": "Law",
    "work": "Outside Work", "shift": "Outside Work",
    "family": "Family", "บ้าน": "Family",
    "friend": "Social", "friends": "Social",
    "bake": "Kitchen", "cook": "Kitchen",
}

PRIORITIES = {
    "!high": "high", "!h": "high", "!!": "high", "!urgent": "high", "ด่วน": "high",
    "!medium": "medium", "!med": "medium", "!m": "medium",
    "!low": "low", "!l": "low",
}

WEEKDAYS = {
    "mon": 0, "monday": 0, "จันทร์": 0, "จ.": 0,
    "tue": 1, "tues": 1, "tuesday": 1, "อังคาร": 1, "อ.": 1,
    "wed": 2, "wednesday": 2, "พุธ": 2, "พ.": 2,
    "thu": 3, "thur": 3, "thurs": 3, "thursday": 3, "พฤหัส": 3, "พฤหัสบดี": 3, "พฤ.": 3,
    "fri": 4, "friday": 4, "ศุกร์": 4, "ศ.": 4,
    "sat": 5, "saturday": 5, "เสาร์": 5, "ส.": 5,
    "sun": 6, "sunday": 6, "อาทิตย์": 6, "อา.": 6,
}

MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "sept": 9, "oct": 10, "nov": 11, "dec": 12,
}

RELATIVE_DAYS = {
    "today": 0, "วันนี้": 0, "tonight": 0, "คืนนี้": 0,
    "tomorrow": 1, "tmr": 1, "tmrw": 1, "พรุ่งนี้": 1,
}

_TIME_RE = re.compile(r"^(\d{1,2})(?:[:.](\d{2}))?(am|pm|น\.?)?$")
_SLASH_DATE_RE = re.compile(r"^(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?$")


class ParseError(ValueError):
    """The note could not become a task. The message is shown to the user as is."""


@dataclass(frozen=True)
class ParsedTask:
    title: str
    subject: str
    due: datetime  # timezone-aware, Asia/Bangkok
    priority: str  # "high" | "medium" | "low"


def _parse_time(token: str, next_token: str | None) -> tuple[time, int] | None:
    """Return (time, tokens used) for '8am', '8 am', '20:00', '8.30pm', '17น.'; None if not a time."""
    t = token.lower()
    suffix_used = 0
    if next_token and next_token.lower() in ("am", "pm") and re.fullmatch(r"\d{1,2}(?:[:.]\d{2})?", t):
        t += next_token.lower()
        suffix_used = 1
    m = _TIME_RE.match(t)
    if not m:
        return None
    hour, minute, suffix = int(m.group(1)), int(m.group(2) or 0), m.group(3)
    # a bare number like "4" is part of the title ("pset 4"), not a time
    if suffix is None and m.group(2) is None:
        return None
    if suffix in ("am", "pm"):
        if not 1 <= hour <= 12:
            return None
        hour = hour % 12 + (12 if suffix == "pm" else 0)
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        return None
    return time(hour, minute), 1 + suffix_used


def _next_weekday(today: date, weekday: int, at: time | None, now: datetime) -> date:
    days_ahead = (weekday - today.weekday()) % 7
    if days_ahead == 0:
        # "fri" said on a Friday means today only if that time has not passed yet
        moment = datetime.combine(today, at or DEFAULT_TIME, BANGKOK)
        if moment <= now:
            days_ahead = 7
    return today + timedelta(days=days_ahead)


def _future_date(day: int, month: int, year: int | None, today: date) -> date:
    try:
        if year is not None:
            return date(year, month, day)
        candidate = date(today.year, month, day)
        # a date a few weeks back is a late task (overdue); further back means next year
        if candidate >= today - timedelta(days=30):
            return candidate
        return date(today.year + 1, month, day)
    except ValueError as exc:
        raise ParseError(f"{day}/{month} is not a real date.") from exc


def parse_task(text: str, now: datetime | None = None) -> ParsedTask:
    """Parse a note into a task. Raises ParseError with a friendly message on bad input."""
    now = (now or datetime.now(BANGKOK)).astimezone(BANGKOK)
    today = now.date()
    tokens = text.split()
    if not tokens:
        raise ParseError("Tell me what to add, e.g. `calc pset 4 fri 8am !high`.")

    subject = None
    priority = "medium"
    at: time | None = None
    day: date | None = None
    weekday: int | None = None
    is_tonight = False
    title_words: list[str] = []

    i = 0
    while i < len(tokens):
        raw = tokens[i]
        low = raw.lower()
        nxt = tokens[i + 1] if i + 1 < len(tokens) else None

        if low in PRIORITIES:
            priority = PRIORITIES[low]
        elif subject is None and low in SUBJECTS:
            subject = SUBJECTS[low]
        elif day is None and weekday is None and low in RELATIVE_DAYS:
            day = today + timedelta(days=RELATIVE_DAYS[low])
            is_tonight = low in ("tonight", "คืนนี้")
        elif day is None and weekday is None and low in WEEKDAYS:
            weekday = WEEKDAYS[low]
        elif day is None and (m := _SLASH_DATE_RE.match(low)):
            year = int(m.group(3)) if m.group(3) else None
            if year is not None and year < 100:
                year += 2000
            if year is not None and year > 2400:  # Buddhist year, e.g. 2569
                year -= 543
            day = _future_date(int(m.group(1)), int(m.group(2)), year, today)
        elif day is None and low.isdigit() and nxt and nxt.lower()[:4].rstrip(".") in MONTHS:
            day = _future_date(int(low), MONTHS[nxt.lower()[:4].rstrip(".")], None, today)
            i += 1
        elif day is None and low[:4].rstrip(".") in MONTHS and nxt and nxt.isdigit() and len(low) <= 5:
            day = _future_date(int(nxt), MONTHS[low[:4].rstrip(".")], None, today)
            i += 1
        elif at is None and (parsed := _parse_time(raw, nxt)):
            at, used = parsed
            i += used - 1
        else:
            title_words.append(raw)
        i += 1

    if weekday is not None:
        day = _next_weekday(today, weekday, at, now)
    if day is None:
        if at is not None:
            day = today if datetime.combine(today, at, BANGKOK) > now else today + timedelta(days=1)
        else:
            raise ParseError("When is it due? Add a day like `fri`, `tomorrow` or `18/12`.")
    if at is None:
        at = time(20, 0) if is_tonight else DEFAULT_TIME

    title = " ".join(title_words).strip(" -,")
    if not title:
        raise ParseError("What is the task? I only found a date.")
    if len(title) > 120:
        raise ParseError("That title is long. Keep it under 120 characters.")

    return ParsedTask(title=title, subject=subject or "General",
                      due=datetime.combine(day, at, BANGKOK), priority=priority)


def describe_due(due: datetime, now: datetime | None = None) -> str:
    """'Fri 18 Dec, 08:00 · in 6 days' / 'today 20:00' / 'overdue by 2 days'."""
    now = (now or datetime.now(BANGKOK)).astimezone(BANGKOK)
    due = due.astimezone(BANGKOK)
    days = (due.date() - now.date()).days
    clock = due.strftime("%H:%M")
    if due < now:
        late = now - due
        if late < timedelta(hours=1):
            return f"overdue · {clock}"
        if late < timedelta(days=1):
            return f"overdue by {late.seconds // 3600}h · {clock}"
        return f"overdue by {late.days} day{'s' if late.days != 1 else ''}"
    if days == 0:
        return f"today {clock}"
    if days == 1:
        return f"tomorrow {clock}"
    return f"{due.strftime('%a')} {due.day} {due.strftime('%b')}, {clock} · in {days} days"
