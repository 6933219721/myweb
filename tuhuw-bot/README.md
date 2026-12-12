# Tuhuw Bot 🐾

![tests](https://github.com/6933219721/myweb/actions/workflows/tuhuw-bot-tests.yml/badge.svg?branch=tuhuw-bot)

A Discord bot that keeps track of my deadlines. I only use Discord on my phone, so this is where tasks go in and reminders come out. It's the first working part of **Minmin's Space**, my personal study website.

It's named after Tuhuw, my cat. 🤍

> **How it was made:** I'm building this with an AI coding assistant (Claude) while I learn Python. I decided what it should do and how it should feel to use; most of the code and tests were written with the assistant, and I'm working through them to understand every part.

> **สรุปภาษาไทย:** บอท Discord ส่วนตัวสำหรับจดงานและเตือน deadline พิมพ์สั้นๆ แบบที่พิมพ์จริง เช่น `/add calc pset 4 fri 8am !high` หรือ `/add จีน ท่องศัพท์ พรุ่งนี้ 17น. ด่วน` บอทแยกวิชา วันส่ง เวลา และความด่วนให้เอง ส่งสรุปตอน 8 โมงเช้า และเตือนก่อนส่ง 24 ชั่วโมงกับ 2 ชั่วโมง

## Why

My deadlines were spread across class chats and my head. Opening a to-do app with a form for every task took too long, so I didn't. I wanted to add a task in the same few seconds it takes to send a message.

## What it does

| Command | What happens |
|---|---|
| `/add calc pset 4 fri 8am !high` | Adds "pset 4" for **Calculus**, due **Friday 08:00**, **high** priority. An Undo button appears under it |
| `/list` or `/list Calculus` | Open tasks, soonest first, each with its number |
| `/done 12` · `/undo 12` | Tick a task off, or bring it back |
| `/delete 12` | Remove a task for good |
| `/week` | How many tasks fall on each of the next 7 days, with busy days marked |
| `/today` | The morning summary, on demand |

**Automatic messages (by DM):**

- **08:00 every day:** overdue tasks, today's tasks and the next 2 days
- **24 hours and 2 hours before** each deadline: one reminder each, never repeated

**Only I can use it.** Anyone else who tries a command gets a polite "this is Minmin's personal bot".

## How `/add` reads a note

The parser picks out what it recognises and keeps the rest as the title.

| Part | Examples it understands |
|---|---|
| Subject | `calc`, `econ`, `cedt`, `dsa`, `chinese`, `law`, Thai `จีน`, `แคล`, `กฎหมาย` |
| Day | `today`, `tomorrow`, `tmr`, `fri`, `friday`, `18/12`, `18/12/2569`, `18 dec`, `dec 18`, Thai `พรุ่งนี้`, `ศุกร์` |
| Time | `8am`, `8 am`, `8:30pm`, `20:00`, `20.30`, Thai `17น.` |
| Priority | `!high`, `!h`, `!!`, `!low`, Thai `ด่วน` |

Edge cases it handles on purpose:

- **"pset 4" keeps the 4.** A bare number is part of the title, not a time.
- **"fri" on a Friday** means today if that time hasn't passed yet, otherwise next Friday.
- **A date a few days ago** is an overdue task; a date months ago means next year.
- **Buddhist years** like 2569 are converted to 2026.
- **No day given** gives a friendly question instead of a guess: "When is it due? Add a day like `fri`, `tomorrow` or `18/12`."

## How it's built

```
tuhuw-bot/
├── tuhuw/parser.py     note → task (pure functions, no Discord)
├── tuhuw/store.py      SQLite: one tasks table, every query scoped to the owner
├── tuhuw/schedule.py   which reminders are due, the morning digest, the week view
├── tuhuw/bot.py        Discord slash commands and the once-a-minute loop
└── tests/              37 tests for parser, storage and scheduling
```

Like my [Cafe project](../cafe-management/) taught me, the rules sit apart from the input and output: every rule in the table above is tested without connecting to Discord. Time is passed in as a value, so tests can say "it is Saturday 14:00" and check what "fri" means.

Some decisions:

- **Reminders survive restarts.** Each task remembers which reminders it has had, so a restart never repeats one. If the bot was offline through both windows, only the 2-hour reminder is sent.
- **Safe storage.** All SQL uses parameters; a title like `'); DROP TABLE tasks;--` is stored as plain text (there's a test for it).
- **The token never touches the code.** It is read from an environment variable and `.env` is git-ignored.

## Run it yourself

Needs Python 3.11+.

1. **Create the bot.** Go to the [Discord Developer Portal](https://discord.com/developers/applications) → New Application → **Bot** → Reset Token, and copy the token. Keep it secret.
2. **Invite it.** In OAuth2 → URL Generator, tick `bot` and `applications.commands`, then open the URL and add the bot to your own server.
3. **Find your IDs.** In Discord, turn on Settings → Advanced → Developer Mode. Right-click your name → Copy User ID (`OWNER_ID`), and right-click your server → Copy Server ID (`GUILD_ID`).
4. **Install and run:**

   ```bash
   cd tuhuw-bot
   python -m venv .venv
   .venv\Scripts\activate          # Windows   (macOS/Linux: source .venv/bin/activate)
   pip install -r requirements-dev.txt
   pytest                           # 37 passed

   # Windows PowerShell
   $env:DISCORD_TOKEN="..."; $env:OWNER_ID="..."; $env:GUILD_ID="..."
   python -m tuhuw.bot
   ```

5. Type `/add` in your server. For DMs to work, keep "Allow direct messages from server members" on for that server.

The bot runs while that terminal is open. Running it all the time on a small always-on machine or a hosting service is the next step.

## Next

- Link tasks to class files in Google Drive
- A web page (Minmin's Space) that reads the same database
- `/move 12 tue` to push a task to another day
