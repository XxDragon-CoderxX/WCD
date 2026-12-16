# Testing

Run everything: `.venv/bin/python -m pytest` (about a minute and a half). Only the fast ones: add `tests/core tests/web`.

| Folder | What it proves |
|---|---|
| `tests/core` | The eight availability values in the spec; 1,000 random cases against a simple day-by-day count; all-or-nothing reservations; 40 people at once for one step ladder, 20 rounds, always one winner; the ledger and undo; the planner example; search |
| `tests/web` | Every route's permission; every form needs its token; no dead links; visitors never see names; spelling; contrast of every color pair; the project's own rules, such as no SQL in Python |
| `tests/browser` | Chromium at 390x844, 820x1180 and 1440x900: axe on every page, no console errors, no outside requests, 400% zoom, ruler by mouse, touch and keyboard, live update within a second, the whole loan ten times in a row, and core tasks with JavaScript off |

How the internet is kept out: the browser tests block and report any request to another address.

How dates are controlled: tests set today to Thursday, April 15, 2027, through `core/clock.py`.

## What is not covered

- Firefox and Safari. The suite uses Chromium only. Open the site in Safari by hand before presenting.
- Real phones. Sizes and touch are imitated.
- People who use a screen reader. Automatic checks find only some problems.
- A 404 page always writes one "404" line in the browser console. The browser does this itself.

## Try it by hand before presenting

1. Run with `--demo --reset`. Move the ruler with a finger on the real phone.
2. Sign in as the steward on the phone, check in the megaphone, and watch the laptop.
3. Print a pull list.
4. Turn Wi-Fi off and repeat step 1 on the laptop.
