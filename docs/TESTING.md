# Testing

Run everything: `.venv/bin/python -m pytest` (several minutes; the browser tests are the slow part). Only the fast ones: add `tests/core tests/web`.

| Folder | What it proves |
|---|---|
| `tests/core` | The eight availability values in the spec; 1,000 random cases against a simple day-by-day count; all-or-nothing reservations; 40 people at once for one step ladder, 20 rounds, always one winner; the ledger and undo; the planner example; search |
| `tests/web` | Every route's permission; every form needs its token; no dead links; visitors never see names; spelling; contrast of solid color pairs; the project's own rules, such as no SQL in Python |
| `tests/browser` | Chromium at 390x844, 820x1180 and 1440x900: axe on every page, no console errors, no outside requests, 400% zoom, day strip and dial by mouse and keyboard, the strip by touch, at most four glass panes on a screen, page changes under 600 ms, live update within a second, the whole loan ten times in a row, and core tasks with JavaScript off |

`tests/browser/test_contrast.py` measures text on glass. It photographs each screenful with and without its text, finds the pixels that are letters, and compares the text color with what was really behind them. Every page is checked at phone and laptop size, in the normal look and in dark mode, and must reach 4.5 to 1.

## Tests the redesign changed

The glass look replaced some things the first tests described. No test was skipped. These were rewritten:

- The list of banned styles no longer bans gradients and blur, because the redesign asks for both.
- The color pairs name the new colors. Text on glass moved to the photograph test above.
- The planner test expected one question at a time. It now expects one screen that keeps every answer.
- The side panel test became an item page test. Tapping an item now opens its page.
- The peg movement test expects pegs to start 35 ms apart. The old limit of 400 ms for the whole wave is gone.
- The journeys press the new buttons, and the Display checks open the Menu first.

How the internet is kept out: the browser tests block and report any request to another address.

How dates are controlled: tests set today to Thursday, April 15, 2027, through `core/clock.py`.

## What is not covered

- Firefox and Safari. The suite uses Chromium only. Open the site in Safari by hand before presenting.
- Real phones. Sizes and touch are imitated.
- People who use a screen reader. Automatic checks find only some problems.
- A 404 page always writes one "404" line in the browser console. The browser does this itself.

## Try it by hand before presenting

1. Run with `--demo --reset`. Tap days and turn the planner dial with a finger on the real phone.
2. Sign in as the steward on the phone, check in the megaphone, and watch the laptop.
3. Print a pull list.
4. Turn Wi-Fi off and repeat step 1 on the laptop.
