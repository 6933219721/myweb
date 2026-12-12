from datetime import date, datetime, timedelta

import pytest

from tuhuw.parser import BANGKOK, parse_task
from tuhuw.schedule import digest_should_run, digest_text, reminders_due, week_load, week_text
from tuhuw.store import Store

NOW = datetime(2026, 12, 12, 14, 0, tzinfo=BANGKOK)
MIN, FRIEND = 111, 222


@pytest.fixture
def store():
    s = Store()
    yield s
    s.close()


def add(store, text, user=MIN):
    return store.add(user, parse_task(text, NOW), NOW)


def test_add_and_list_in_due_order(store):
    add(store, "econ reading wed")
    add(store, "calc pset 3 tomorrow 8am !high")
    titles = [t.title for t in store.open_tasks(MIN)]
    assert titles == ["pset 3", "reading"]
    assert [t.title for t in store.open_tasks(MIN, subject="calculus")] == ["pset 3"]


def test_users_only_see_and_change_their_own_tasks(store):
    mine = add(store, "calc pset 3 tomorrow")
    assert store.open_tasks(FRIEND) == []
    assert store.set_done(FRIEND, mine.id) is None
    assert store.delete(FRIEND, mine.id) is False
    assert store.get(MIN, mine.id).done is False


def test_done_and_undo(store):
    t = add(store, "calc pset 3 tomorrow")
    assert store.set_done(MIN, t.id).done is True
    assert store.open_tasks(MIN) == []
    assert store.set_done(MIN, t.id, done=False).done is False
    assert len(store.open_tasks(MIN)) == 1


def test_titles_with_quotes_are_stored_safely(store):
    t = add(store, "read 'Robert'); DROP TABLE tasks;-- fri")
    assert store.get(MIN, t.id).title.startswith("read 'Robert')")
    assert len(store.open_tasks(MIN)) == 1


def test_reminders_24h_then_2h_once_each(store):
    t = add(store, "calc pset 3 tomorrow 12:00")  # due in 22 hours
    due = reminders_due(store.all_open(), NOW)
    assert [(x.id, kind) for x, kind in due] == [(t.id, "24h")]
    store.mark_reminded(t.id, "24h")
    assert reminders_due(store.all_open(), NOW) == []

    later = NOW + timedelta(hours=20, minutes=30)  # 1.5 hours before
    assert [kind for _, kind in reminders_due(store.all_open(), later)] == ["2h"]
    store.mark_reminded(t.id, "2h")
    assert reminders_due(store.all_open(), later) == []


def test_after_downtime_only_the_closest_reminder_is_sent(store):
    t = add(store, "calc pset 3 tomorrow 12:00")
    late = NOW + timedelta(hours=21)
    assert [(x.id, k) for x, k in reminders_due(store.all_open(), late)] == [(t.id, "2h")]
    store.mark_reminded(t.id, "2h")
    assert store.get(MIN, t.id).reminded_24h is True


def test_no_reminders_for_done_or_past_tasks(store):
    done = add(store, "a tomorrow 12:00")
    store.set_done(MIN, done.id)
    add(store, "b today 13:00")  # already past at 14:00 -> tomorrow 13:00? no: explicit "today"
    assert all(t.title != "a" for t, _ in reminders_due(store.all_open(), NOW))
    assert all(t.due > NOW for t, _ in reminders_due(store.all_open(), NOW))


def test_digest_runs_once_per_day_after_8am():
    morning = datetime(2026, 12, 13, 8, 0, tzinfo=BANGKOK)
    assert digest_should_run(morning, None)
    assert digest_should_run(morning, "2026-12-12")
    assert not digest_should_run(morning, "2026-12-13")
    assert not digest_should_run(morning - timedelta(minutes=1), "2026-12-12")


def test_digest_groups_overdue_today_and_soon(store):
    add(store, "econ quiz 10/12")
    add(store, "calc pset 3 today 20:00 !high")
    add(store, "cedt lab mon")
    add(store, "chinese mock test 20/12")
    text = digest_text(store.open_tasks(MIN), NOW)
    assert text.index("**Overdue**") < text.index("quiz") < text.index("**Today**")
    assert text.index("**Today**") < text.index("pset 3") < text.index("**Next 2 days**") < text.index("lab")
    assert "mock test" not in text  # more than 2 days away


def test_empty_digest_is_friendly():
    assert "Nothing due" in digest_text([], NOW)


def test_week_load_and_busy_day(store):
    for text in ["a mon", "b mon", "c mon", "d wed"]:
        add(store, text)
    load = dict(week_load(store.open_tasks(MIN), date(2026, 12, 12)))
    assert load[date(2026, 12, 14)] == 3
    assert load[date(2026, 12, 16)] == 1
    assert "busy day" in week_text(store.open_tasks(MIN), NOW)


def test_meta_round_trip(store):
    assert store.get_meta("last_digest") is None
    store.set_meta("last_digest", "2026-12-12")
    store.set_meta("last_digest", "2026-12-13")
    assert store.get_meta("last_digest") == "2026-12-13"
