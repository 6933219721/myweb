# Cafe Management Program (C++)

![tests](https://github.com/6933219721/myweb/actions/workflows/cafe-tests.yml/badge.svg?branch=cafe-v2)

A console program for a small café: take table bookings, look them up, show the menu, and take orders with a loyalty discount.

I wrote **v1** myself in high school (Grade 11). After a term of Computer Programming and Data Structures at CEDT, Chulalongkorn, I came back to it as a tester: I tried unusual input to find what breaks. I built **v2** together with an AI coding assistant (Claude), which wrote most of the fixes and tests while I learned from them.

> **สรุปภาษาไทย:** โปรแกรมจัดการคาเฟ่ที่เขียนตอน ม.5 (v1) กลับมาทดสอบใหม่ เจอบั๊ก 7 จุด แก้ทั้งหมดใน v2 และเขียน unit test ยืนยันทุกจุด รันอัตโนมัติด้วย GitHub Actions บน Windows, macOS และ Linux

## What it does

| Feature | v1 | v2 |
|---|---|---|
| Make a booking (name, party size, time) | ✓ | ✓ with input checks |
| Check a booking by name | ✓ | ✓ exact match, shows every booking for that name |
| View menu by category | ✓ | ✓ aligned prices |
| Order drinks and bakery | ✓ | ✓ names with spaces, re-ask on mistakes |
| Loyalty points (20% off at 20 points) | resets every run | saved per customer in `points.txt` |
| Use more than one feature per run | ✗ | ✓ returns to the main menu |

## Bugs I found in v1

Each bug was reproduced by running the v1 program with the input shown, then covered by a test in [`v2/tests/test_cafe.cpp`](v2/tests/test_cafe.cpp).

| # | What happened | Input that shows it | Cause | Fix in v2 |
|---|---|---|---|---|
| 1 | Searching for **"Min"** returned **Mint's** booking | Check booking → `Min` | Compared only the first letters of each line (prefix match) | Bookings are parsed into fields; the name must match exactly (ignoring case and spaces) |
| 2 | **"Mango Smoothie"** could not be ordered; names with spaces broke bookings | Order → `Mango Smoothie` | `cin >> item` stops reading at the first space | Read whole lines with `getline`; match menu names ignoring case and spaces |
| 3 | A negative quantity gave a **negative total** (−255 Baht) | Order Latte, quantity `-3` | No range check on numbers | Party size 1–20, quantity 1–50; the program asks again |
| 4 | A price like 85.50 would become **8,548** | Any decimal price in `menu.txt` | The digit loop treated `.` as a digit (`'.' - '0'`) | Parse prices with `std::stod`, check the whole field was a number |
| 5 | Loyalty points **reset to 0** every time | Order 20 items over two visits | Points were a global variable, and the program exited after one action | Points saved per customer in `points.txt`; main menu loops |
| 6 | The header line was **written again for every booking** | Make two bookings, open `booking.txt` | Header written inside `booking()` on every append | Header only when the file is new; v2 still reads files v1 wrote |
| 7 | Typing letters where a number was expected **broke the program** | Main menu → `abc` | `cin >> int` fails and leaves the stream in an error state | Read text, convert with a checked `parseInt`, re-ask on bad input |

I also fixed a menu typo (`Flatwhile` → `Flat White`) in the v2 data file.

## How v2 is organised

```
cafe-management/
├── v1/                     original high-school version, unchanged
└── v2/
    ├── src/cafe.hpp/.cpp   all rules: parsing, validation, search, prices (no console I/O)
    ├── src/main.cpp        the console menu only
    ├── tests/test_cafe.cpp 9 test groups, 38 checks, one group per bug
    └── data/               menu.txt and a sample booking.txt
```

Keeping the rules apart from `cin`/`cout` is what made the bugs testable: a test can feed a menu or a booking file in as a string and check the result, without typing anything.

## Build and run

Needs a C++17 compiler and CMake 3.16+.

```bash
cd cafe-management/v2
cmake -S . -B build
cmake --build build
ctest --test-dir build --output-on-failure     # run the tests

cd data && ../build/cafe_app                   # run the program (reads menu.txt here)
```

On Windows with Visual Studio the program is at `build\Debug\cafe_app.exe`.

## Test results

```
PASS  BUG 1  search matches the exact name only
PASS  BUG 2  names with spaces
PASS  BUG 3  people and quantity must be positive
PASS  BUG 4  decimal prices
PASS  BUG 5  points count across orders
PASS  BUG 6  header written once, old files still read
PASS  BUG 7  text where a number is expected
PASS  time formats
PASS  menu parsing

38/38 checks passed
```

To check that the tests really catch the bugs, I put bug 1 back (prefix matching) and the suite failed on exactly that check.

## What I learned

- **Test the edges, not just the happy path.** Every bug above came from input I never tried in high school: a shorter name, a space, a negative number, a letter.
- **Separate logic from input/output.** v1 mixed reading, deciding and printing in one function, so the only way to test it was by hand.
- **Keep old data working.** v2 still reads the `booking.txt` that v1 wrote, so an upgrade does not lose anyone's booking.

## Next ideas

- Cancel or edit a booking
- Stop double-booking the same time slot
- Daily sales summary from saved orders
