# Minchapak Supatan (Minmin) · Portfolio

First-year **Computer Engineering and Digital Technology (CEDT)** student at Chulalongkorn University, from Hang Dong, Chiang Mai. I like building tools I actually use, and testing them until I trust them.

📧 minchapak.s@gmail.com

## Projects

| Project | What it is | Tech | Status |
|---|---|---|---|
| [**Tuhuw Bot**](tuhuw-bot/) | A Discord bot for my deadlines: quick notes in English or Thai, a morning summary, and reminders 24h and 2h before each due time | Python, discord.py, SQLite, pytest, GitHub Actions | Working · 37 tests |
| [**Cafe Management**](cafe-management/) | My Grade 11 café program, re-tested as a QA exercise: 7 bugs found, fixed and covered by automated tests | C++17, CMake, GitHub Actions | Done · 38 checks |
| **Minmin's Space** | A personal study and planning web app; Tuhuw Bot is its first part | Flask, SQLite (planned) | In design |

### Tuhuw Bot

```
/add calc pset 4 fri 8am !high
→ "pset 4" · Calculus · due Fri 18 Dec, 08:00 · high priority
```

Discord is the only app I open on my phone, so that is where tasks go in and reminders come out. The parser handles the cases that make quick notes tricky: "pset 4" keeps its 4, "fri" said on a Friday, Thai words like `พรุ่งนี้` and `ด่วน`, and Buddhist-era years. [Read more →](tuhuw-bot/)

### Cafe Management: re-tested and rebuilt

I went back to my first real program and tried to break it. Searching "Min" returned Mint's booking, a quantity of −3 gave a negative total, and typing a letter crashed the menu. v2 fixes all 7 bugs, keeps the rules apart from the console so they can be tested, and still reads the files v1 wrote. [Bug table and write-up →](cafe-management/)

### Minmin's Space (in design)

One calm place that shows what to do today, finds class files in Google Drive before exams, and reminds me on Discord. I reviewed each draft against Nielsen's usability heuristics and fixed 6 problems before writing any code.

![Today page design of Minmin's Space](docs/minmins-space-today.png)

## Activities

- **Staff, Planning Team – Langear Camp (2026):** planned the camp end to end: action plan, time slots, room allocation for each team, and camp policies.
- **Staff, Q&A Team – OpenCom (2026):** answered visitors' questions about the program and the event.

## Skills

C++ · Python · SQLite · Git and GitHub · GitHub Actions (CI) · CMake · pytest · unit testing and edge-case analysis · usability heuristic review

Languages: Thai (native), English, Chinese (beginner)
