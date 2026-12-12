from datetime import datetime

import pytest

from tuhuw.parser import BANGKOK, ParseError, describe_due, parse_task

# Saturday 12 Dec 2026, 14:00 in Bangkok
NOW = datetime(2026, 12, 12, 14, 0, tzinfo=BANGKOK)


def at(y, mo, d, h=23, mi=59):
    return datetime(y, mo, d, h, mi, tzinfo=BANGKOK)


def test_the_example_from_the_design():
    t = parse_task("calc pset 4 fri 8am !high", NOW)
    assert t.title == "pset 4"  # "4" is part of the title, not a time
    assert t.subject == "Calculus"
    assert t.due == at(2026, 12, 18, 8, 0)
    assert t.priority == "high"


@pytest.mark.parametrize("text, due", [
    ("read ch4 tomorrow", at(2026, 12, 13)),
    ("read ch4 tmr 9:30", at(2026, 12, 13, 9, 30)),
    ("read ch4 18/12", at(2026, 12, 18)),
    ("read ch4 18/12/2026 17:00", at(2026, 12, 18, 17, 0)),
    ("read ch4 18/12/2569", at(2026, 12, 18)),          # Buddhist year
    ("read ch4 18 dec", at(2026, 12, 18)),
    ("read ch4 dec 18 8pm", at(2026, 12, 18, 20, 0)),
    ("read ch4 5/1", at(2027, 1, 5)),                   # long past this year -> next year
    ("read ch4 10/12", at(2026, 12, 10)),               # two days ago -> overdue, not next year
    ("read ch4 mon 8 am", at(2026, 12, 14, 8, 0)),
    ("read ch4 tonight", at(2026, 12, 12, 20, 0)),
    ("read ch4 20.30", at(2026, 12, 12, 20, 30)),       # only a time, still later today
    ("read ch4 9:00", at(2026, 12, 13, 9, 0)),          # only a time, already passed -> tomorrow
])
def test_dates_and_times(text, due):
    assert parse_task(text, NOW).due == due


def test_weekday_today_means_next_week_once_the_time_passed():
    # it is Saturday 14:00
    assert parse_task("bake cookies sat 18:00", NOW).due == at(2026, 12, 12, 18, 0)
    assert parse_task("bake cookies sat 10:00", NOW).due == at(2026, 12, 19, 10, 0)


def test_thai_words():
    t = parse_task("จีน ท่องศัพท์ พรุ่งนี้ 17น. ด่วน", NOW)
    assert t.subject == "Chinese"
    assert t.title == "ท่องศัพท์"
    assert t.due == at(2026, 12, 13, 17, 0)
    assert t.priority == "high"
    assert parse_task("ส่งรายงาน ศุกร์", NOW).due == at(2026, 12, 18)


def test_subject_is_optional_and_only_the_first_match_counts():
    assert parse_task("buy matcha sat 18:00", NOW).subject == "General"
    t = parse_task("econ calc comparison fri", NOW)
    assert t.subject == "Economics"
    assert t.title == "calc comparison"


def test_priority_defaults_to_medium():
    assert parse_task("x fri", NOW).priority == "medium"
    assert parse_task("x fri !l", NOW).priority == "low"


@pytest.mark.parametrize("text, words", [
    ("", "what to add"),
    ("calc pset", "When is it due"),
    ("fri 8am", "What is the task"),
    ("x 31/2", "not a real date"),
    ("x fri " + "a" * 130, "under 120"),
])
def test_friendly_errors(text, words):
    with pytest.raises(ParseError, match=words):
        parse_task(text, NOW)


def test_invalid_times_stay_in_the_title():
    t = parse_task("room 25:00 fri", NOW)
    assert t.title == "room 25:00"
    assert t.due == at(2026, 12, 18)


def test_describe_due():
    assert describe_due(at(2026, 12, 12, 20, 0), NOW) == "today 20:00"
    assert describe_due(at(2026, 12, 13, 8, 0), NOW) == "tomorrow 08:00"
    assert describe_due(at(2026, 12, 18, 8, 0), NOW) == "Fri 18 Dec, 08:00 · in 6 days"
    assert describe_due(at(2026, 12, 12, 11, 0), NOW) == "overdue by 3h · 11:00"
    assert describe_due(at(2026, 12, 10, 8, 0), NOW) == "overdue by 2 days"
