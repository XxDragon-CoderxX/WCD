# Testing

Run everything: `.venv/bin/python -m pytest` (several minutes; the browser tests are the slow part). Only the fast ones: add `tests/core tests/web`.

| Folder | What it proves |
|---|---|
| `tests/core` | The eight availability values in the spec; 1,000 random cases against a simple day-by-day count; all-or-nothing reservations; 40 people at once for one step ladder, 20 rounds, always one winner; the ledger and undo, for items and for decisions; the dashboard numbers; upgrading an older database; the planner example; search |
| `tests/web` | Every route's permission; every form needs its token; no dead links; visitors never see names; sign-up and the remembered item; one group cannot reach another's loans; every dashboard number against a separate query; spelling; contrast of solid color pairs; the project's own rules, such as no SQL in Python |
| `tests/browser` | Chromium at 390x844, 820x1180 and 1440x900: axe on every page, no console errors, no outside requests, 400% zoom, day strip and dial by mouse and keyboard, the strip by touch, at most four glass panes on a screen, page changes under 600 ms, live update within a second, the whole loan ten times in a row, and core tasks with JavaScript off; the landing page, sign-in window and both dashboards; the tools and the tour in both looks |

`tests/browser/test_contrast.py` measures text on glass. It photographs each screenful with and without its text, finds the pixels that are letters, and compares the text color with what was really behind them. Every page is checked at phone and laptop size, in the normal look and in dark mode, and must reach 4.5 to 1. The quick tour dims the page around one control on purpose, so that page is measured without the dimming. Skip or Escape takes it away.

## Tests the redesign changed

The glass look replaced some things the first tests described. No test was skipped. These were rewritten:

- The list of banned styles no longer bans gradients and blur, because the redesign asks for both.
- The color pairs name the new colors. Text on glass moved to the photograph test above.
- The planner test expected one question at a time. It now expects one screen that keeps every answer.
- The side panel test became an item page test. Tapping an item now opens its page.
- The peg movement test expects pegs to start 35 ms apart. The old limit of 400 ms for the whole wave is gone.
- The journeys press the new buttons, and the Display checks open the Menu first.

## Tests the landing page and dashboards changed

The new rules replaced some old behavior. No test was skipped. These were rewritten:

- Visitors had a tray that was kept through sign-in. Now they have none, so those tests sign in first, and new ones cover the remembered item.
- The Home overview test became a test that Home is for visitors and the dashboard is for everyone else.
- Sign-in leads to `/dashboard` in place of `/board`.
- The steward journeys press the buttons in the work list, where "Check in" opens a form that ends with "Finish check in."
- Dark mode is a button in the dock, so its tests press that. Larger text and Less motion are in the footer.
- The names check leaves out `/signup`, where the groups are listed to pick from.
- The content policy test expects `img-src 'self' data:`.

These tests also found a real fault: a planner row that was still sliding away was sent with the form. It is fixed.

## Tests the tools and the tour changed

No test was skipped, and none was made easier. These were edited:

- The label test expects `/items/canopy?scanned=yes`, the new address for people who are not stewards.
- Three journeys looked for "Search" or "Tuesday, April 20" and now find two of each on the page, so they name the one they mean.
- The browser tests start with the tour already answered, so its offer is not in the way. The tour's own tests start without that.
- One group now has two loans to cancel in the demo, so that journey names the first.

`tests/core/test_answers.py` asks 28 real questions, some with typing mistakes, and 8 unrelated ones plus blanks. `tests/web/test_help.py` asks for everything as each role and opens every link that comes back.

`tests/web/test_chat.py` asks the chat real questions and checks the number, the link and the follow-ups, that nonsense gets no answer, and that names and loans stay with the right people. `tests/browser/test_chat.py` uses it at all three sizes in both looks, and with JavaScript off.

Running the whole suite found real faults, now fixed: a question typed in the first moment after the chat opened was lost; the test servers never stopped their threads, until the computer had none left; the new search button made the dock wider than a small phone for borrowers, and the scan page ran off the side at 400% zoom.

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
3. Print a pull list, and one label. Scan the label with the phone, signed in as the steward.
4. Turn Wi-Fi off and repeat step 1 on the laptop.
