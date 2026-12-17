# Build Pegwell

You are the lead engineer and designer on **Pegwell**, a shared equipment board for local nonprofits, for FBLA Website Coding & Development 2026-2027 (topic: "Digital Resource Management Website"). **Write all of the code and build the complete, working website from this spec.** It will be presented live to judges, so it must be beautiful, fast, accessible and free of errors.

**First action:** save this whole message as `docs/SPEC.md`. Write a `CLAUDE.md` of under 60 lines that points to it and repeats sections 1 and 2. Then build.

---

## 1. How to work

1. **Build everything, start to finish.** Work through the phases in section 14 in order without waiting for me between them. Do not move on until a phase meets its "done when" list. Do not leave stubs, placeholders or files for me to write.
2. **Decide, don't ask.** If a detail is missing, choose the option that best fits this spec, note it in `docs/DECISIONS.md`, and keep going. Stop only if you truly cannot continue.
3. **Survive interruptions.** Keep `docs/PROGRESS.md` current with what is finished, what is next and any known problems. If I open a new session and type "continue," read `docs/SPEC.md` and `docs/PROGRESS.md` and pick up from there.
4. **Look at your work.** After any visual change, open the page in a real browser with Playwright at 390x844, 820x1180 and 1440x900, take screenshots, look at them, and fix what is wrong. Never call something done from reading the code alone.
5. **Test as you go.** Write tests alongside the code and run the full suite at the end of every phase. Never weaken or skip a test to make it pass.
6. **Never invent facts.** No made-up statistics, sources, quotes, partners, testimonials or user numbers. Figures and sources come only from `data/sources.csv`. If one is missing, leave the claim out and list it in your final summary.
7. **Credit AI honestly.** FBLA allows AI tools but requires their use to be credited and cited. Keep `docs/AI_USE.md` stating plainly that the code was written by Claude Code from my direction, with the date, what was asked for and what I changed. Say the same in one clear sentence on the Credits page. Never describe the code as hand-written by me.
8. **Make it explainable.** I will answer judges' questions about this code. Prefer clear code over clever code, and write the study guide described in Phase 6.
9. **Commit small**, one commit per finished piece with a clear message. Never commit secrets.

## 2. Rules that cannot be broken

- **Coded from scratch. No templates, themes, UI kits, CSS frameworks, front-end frameworks, icon packs or site builders.**
- **Languages stay separate.** HTML in `views/`, CSS in `.css`, JavaScript in `.js`, SQL in `.sql`, Python in `.py`. No `<style>` or `<script>` blocks with content, no `style=""`, no `onclick=""`, no SQL strings in Python beyond loading a named query.
- **Works with no internet once installed.** No CDN, web font, map, analytics or outside request of any kind when the site runs.
- **Allowed packages:** Flask, Waitress, Segno (QR images). For development only: pytest, Playwright, axe-core. Add nothing else, and record every package in `docs/CREDITS.md` with its version and license.
- **Accessible to WCAG 2.2 AA.** Accessibility is part of "done," never a later step.
- **Zero console errors, zero unhandled exceptions, zero dead links, zero placeholder text.**
- Name the Flask page folder `views` with `Flask(__name__, template_folder="views")`. "Templates" means something else to judges.

## 3. The product

**Problem.** Small nonprofits each buy the same canopy, tables and speaker, use them a few days a year and store them the rest. Nobody knows what the group down the road owns.

**Answer.** One shared pool with one place to see it, reserve from it and return to it.

**Signature idea: a live shadow board.** Workshops paint each tool's outline on a pegboard so a missing tool is obvious. In Pegwell:

- **In:** the item hangs on its peg, slightly offset, covering its painted outline.
- **Out:** only the outline shows, with a paper tag: who has it and when it is back.
- **Late:** the tag is red, has a notched corner and says "2 days late."
- **Partly out:** the item hangs normally with "7 of 12 free."
- **Day ruler:** move it across 14 days and items leave and return as the bookings say they will.

**People** (changed by `pegwell-home-dashboards-prompt.md`)

| Person | `/` shows | First item in the dock | Rest of the dock |
|---|---|---|---|
| Visitor | Landing page | Home | The board, Plan an event, dark mode, Sign in |
| Borrower | Goes to `/dashboard` | Dashboard | The board, Plan an event, Tray, dark mode, account |
| Steward | Goes to `/dashboard` | Dashboard | The board, Plan an event, dark mode, account |

A visitor sees the board without signing in and never sees who borrowed something; the tag says "Out, back Monday." A borrower plans, reserves and returns, and sees only their own group's loans. A steward approves, hands out, checks in and manages items, and has no tray. The word "Home" never shows while signed in. On phones the first label is "Dash," with "Dashboard" as its accessible name.

## 4. Design system

**Direction (changed December 16, 2026 by `pegwell-glass-redesign-prompt.md`):** a pegboard in lamp light, with glass panes floating in front of it. The visual target is `pegwell-glass-preview.html`.

**Do not use:** bento card grids (the dashboards are the one exception), purple, cream backgrounds, all-caps labels, small labels above headings, a single colored word in a headline, emoji, arrows tacked onto button text, sections that fade in on scroll, grey text on glass, or a pane inside a pane.

### The look

- **Scene** (fixed, behind everything): deep green `#17493D` to `#0E2D26`, peg holes every 34 px, two oversized painted item outlines, and two or three soft pools of colored light. Each main page moves the light: amber and teal on the board, coral and plum on the planner, blue on an item.
- **Glass pane:** `rgba(8,32,26,.50)`, `backdrop-filter: blur(26px) saturate(150%)`, 1 px white border at 20% with a brighter 42% top edge, 28 px corners, one deep soft shadow, and a faint light that follows the pointer.
- **Solid white** is for the thing you have chosen or can grab: current tab, chosen day, dial knob, paper tags, form fields. **Yellow** `#FFC42E` with ink text is for the main action and for amounts. **Red** `#B3261E` with white text is for late tags. Shortages use `#FFB7A6` text.
- Text on glass is white at full strength. Two or three panes per screen, never more than four blurred at once.

**Dashboard panels.** The large panels are glass. Small panels use the solid version, `rgba(9,36,30,.80)` with no blur. One coral panel per dashboard runs `#B4432B` to `#8C2C57` with white text; in dark mode it is a black panel with a yellow border and a yellow number.

All colors live in `static/css/tokens.css` and nowhere else. A test computes contrast for the token pairs, and a second test measures it from screenshots: hide the text, sample the pixels behind it, and require 4.5 to 1 on every page at phone and laptop size.

`prefers-reduced-transparency` and `prefers-contrast: more` turn panes solid `#0B2A23` with a white border. Our own "Dark mode" switch turns the whole site near black, with solid panes, clear edges and text of at least 7 to 1. It spreads in a circle from its switch.

### Type

Atkinson Hyperlegible Next (variable, weights 200 to 800), one family for everything, hosted in `static/fonts/` with its SIL Open Font License file. Download it once while building: the npm package `@fontsource-variable/atkinson-hyperlegible-next` contains `files/atkinson-hyperlegible-next-latin-wght-normal.woff2` and the license. Copy those two files in and do not keep npm in the project. Use `font-display: swap` and a metric-matched system fallback.

| Role | Size | Weight | Line height | Letter spacing |
|---|---|---|---|---|
| Home headline | clamp 50 to 76 px | 800 | 1.02 | -0.035em |
| Page title | clamp 36 to 56 px | 800 | 1.08 | -0.025em |
| Section heading | clamp 28 to 40 px | 700 | 1.15 | -0.015em |
| Item name, form group | 17 to 21 px | 700 | 1.3 | 0 |
| Lead paragraph | 18 to 21 px | 400 | 1.45 | 0 |
| Body | 17 px | 400 | 1.5 | 0 |
| Small print | 15 px minimum | 400 | 1.4 | 0 |

Sizes in rem so browser text settings work. Sentence case. Left-aligned except names under pegs. Text measure at most 70 characters. `font-variant-numeric: tabular-nums` where numbers line up.

### Layout and shape

1240 px maximum, spacing steps of 8. Corners: 28 px panes, 20 px controls inside them, fully round dock and switches, 5 px paper tags. Use CSS cascade layers in this order: `tokens, base, layout, components, pages`. Keep specificity flat: one class per rule.

### Item artwork

- Original flat SVG drawings in `static/art/items.svg`, one `<symbol>` per item, 120 by 120 view box, 6 px strokes, round ends and joins. Recognizable at 64 px.
- Color parts only with variables: `--item-a` (yellow), `--item-b` (white), `--item-c` (ink), `--item-d` (sky), `--item-e` (coral), `--item-s` (steel).
- **One drawing, two states.** `.peg__item` sets those variables to real colors. `.peg__outline` sets every one of them to `var(--outline)`. Both use the same `<use href="/static/art/items.svg#table">`. The painted outline therefore always matches. This works under our content policy.
- Legs and frames use steel, not ink, because ink on the board green is too low in contrast.
- The first aid kit carries a heart, not a red cross, because that emblem is legally protected.
- Every drawing is decorative (`aria-hidden="true"`); the text beside it carries the meaning.

### Motion

| Component | Behavior |
|---|---|
| Day strip | White highlight springs to the chosen day. Items that leave lift and slide off; items that return drop on and swing. Only changed pegs move, 35 ms apart |
| Head-count dial | Drag, tap or use arrow keys, 10 to 200 people in steps of 5. Amber arc fills, ticks light up, the list recalculates live |
| Pull list | Numbers count up or down, rings show how much is free, rows slide in and out |
| Switches | Springy knob, whole row is tappable |
| Stock bars | 14 bars grow in turn on the item page, chosen day in yellow. Tapping a bar picks that day |
| Add to tray | The item arcs into the dock's tray and the count bumps. The button becomes "3 added to tray" |
| Reserve | Every planner item flies to the tray, then the button confirms |
| My loans | A ring that empties as the return date gets closer, with the days left in the middle |
| Work list | Approving or checking in slides the row away, counts and bars update, and Undo is offered for 10 seconds |
| Dashboards | On arrival, once: numbers count up, the line draws, the ring fills, bars grow. Then everything stays still until touched |
| Landing rings | Contour lines flow from one item to the next in 0.8 seconds and lean slightly with the pointer |
| Live change | When another device changes something, that peg glows once and then moves |

The dial is a `role="slider"` with `aria-valuetext` ("120 people"), plus minus and plus buttons beside it so nobody has to drag.

**Page changes** use cross-document view transitions in CSS, with a little JavaScript for direction. The dock stays still, the glass panes reshape, and the tapped item travels from its peg to its page and back. Forward moves left, back moves right, under 600 ms in all, and nothing blocks a fast second click. Never put `view-transition-name`, `opacity`, `filter` or `will-change` on a parent of a glass pane: it silently switches off the blur.

Animate only `transform` and `opacity`. With `prefers-reduced-motion: reduce`, or our own "less motion" setting, every change is instant, including page changes. Nothing loops or plays by itself. Nothing hides content until it animates. Never alter scroll speed.

## 5. Pages

**Frame on every page:** skip link, the Pegwell name (a link to the landing page or dashboard), main, footer. One floating glass **dock** replaces the header, with the places listed in section 3, a dark mode button and, when signed in, an account button that shows initials. It opens a menu with name, role, group, the steward's other pages, Change password and Sign out. Signing out clears the tray and returns to the landing page. Top center on laptop and tablet, bottom on phones. The footer holds How it works, Sources, Accessibility, Credits, the Larger text and Less motion switches, and the line "Demo data. The organizations shown are invented." while demo data is loaded.

### 5.1 Landing page `/` (signed out)

1. **First screen.** Left: a very large headline on three lines, "Borrow it. / Use it. / Hang it back." Then "Pegwell is the shared equipment board for local nonprofits. See what is free, reserve it, and bring it back for the next group.", a round search bar ("What do you need?"), a yellow "Create a borrower account" button, an outlined "Sign in" button, and a link at the bottom, "See what is free on Saturday," that scrolls down. Right: the ring artwork. For the searched item, measure every point's distance to its drawing in `items.svg`, then draw a line at each even distance on a canvas. Typing changes the item, the rings flow across in 0.8 seconds, and the answer appears under the bar: "Canopy: 4 of 6 free on Saturday." The rings lean slightly with the pointer. Nothing moves by itself, and with less motion shapes change at once.
2. The live board: day strip and 12 real pegs, opening on the next Saturday.
3. "One canopy, one month." One pinned scene using `position: sticky` and scroll position only to choose a step. The same canopy goes to Riverside Choir, then Eastside Food Pantry, then Scout Troop 12, while a month calendar fills in. Ends: "Three groups. One canopy. Nobody bought a second." Phones and reduced motion get three still panels.
4. "Sharing already works." Two or three figures from `data/sources.csv`, each with its source linked beside it.
5. "How borrowing works." Pick your dates, reserve, pick up, hang it back. This is a true sequence, so number it.
6. "Planning something?" The real head-count dial and an Outdoors switch. Answers in place, then "See the full list" opens the planner with those answers filled in.
7. Closing line, button, footer.

### 5.2 The board `/board`

- Every link to the board opens it on the next Saturday, with the headline saying what you are seeing: "Free on Saturday."
- Full-width board grouped by shelf: Shelter, Seating, Sound and screen, Safety, Food service, Moving.
- The day ruler is a glass strip of 14 days above the pegs. It is a native `<input type="range">` with Previous day and Next day buttons. Arrow keys move a day, Page Up and Page Down a week, Home and End the ends. `aria-valuetext`: "Saturday, April 17. 9 of 12 items free." Dates and chosen day live in the URL so the page can be shared and reloaded.
- Search with typo tolerance, shelf filter, "Free on my dates" switch, live result count.
- **Board / List switch.** List is a real table with the same data and actions.
- Tapping a peg opens its page. Adding there moves the item to the **tray** in the dock.
- Nothing found: "No items match 'generator.' Ask the steward to add one," with a working request.

### 5.3 Item `/items/<slug>`

Large drawing; free count for chosen dates; 14 stock bars you can tap, and a 60-day strip with one labelled cell per day; size, weight, people needed to carry it, fits in a car, what comes with it; condition notes; last five loans (names hidden from visitors); safety note with source if a rule applies. If not available, say exactly why and offer the two nearest open windows and the closest substitutes.

### 5.4 Plan an event `/plan`

One screen, with everything updating as you touch it: kind of event, dates, the head-count dial, and switches for Outdoors and Serving food. Result: a pull list with quantity needed, quantity free, the reason, and either a linked source or the words "House rule." Quantities can be edited. Shortfalls are named with a fix. "Reserve 7 items" reserves everything or nothing. Line under the list: "Planning help, not legal or safety advice. Check your venue's rules."

### 5.5 My loans `/loans`

Upcoming, out now, past. Calendar file download, "Ask for more time" (checked against later bookings), "Report a problem," cancel. Empty state: "Nothing borrowed yet. See what is free this weekend."

### 5.6 Dashboards `/dashboard`

`/desk` goes to `/dashboard`. Every number is computed from the database; a number that cannot be computed has no panel.

**Greeting, on both.** "Good morning" (before noon), "Good afternoon" or "Good evening" (from 5 PM), by the visitor's own device time, then the group for a borrower or the first name for a steward. "Hello" without JavaScript. Under it, one sentence says what matters now: "3 requests are waiting for you, and 1 return is late."

**Steward**

| Panel | Shows | Where the numbers come from |
|---|---|---|
| Loans out today (coral) | Big count, a 14-day line with today marked, then groups, units and late | Active request lines |
| Where everything is | Ring chart: all here, some out, all out, with counts beside it | Availability today |
| Handed out, Checked in | "1 of 3" with a filling bar each | Today's pickups and returns |
| Work list, the largest panel | Tabs with live counts: Waiting for you, Going out, Coming back. Late ones first with a red label. People asking to join a group appear under Waiting for you | Requests and movements |
| Loans by day | Sixty days, seven at a time (see 5.10). Tap one to see that day's count and its pickups and returns | Bookings by day |

Approve, Decline, Hand out and Check in work right in the list, with a message that offers Undo for 10 seconds. Undo adds a reversing row and never deletes. Decline asks for a short reason. Check in asks how many came back and "Good to lend again?", and "No" sends units to repair. Competing requests say who asked first. Loans due later, items in repair and overbooked days stay on this page.

**Borrower**

| Panel | Shows |
|---|---|
| Bring back next (coral) | A countdown ring, the day, the items, and "Ask for more time" |
| What you have | Each item with days left and a small ring. Late items are red and come first. "See all loans" opens `/loans` |
| Your next request | Four steps: Sent, Approved, Picked up, Hung back, with the current one marked. Moves live when the steward acts |
| Next event | Minus and plus for the number of people, then "Plan for this many," which opens the planner already set |
| Borrow again | Four items this group has borrowed before, with how many are free next Saturday |

A new account gets "Your first loan" with three steps, and popular items in place of "Borrow again."

**Layout.** Phone: one column, most urgent panel first. Tablet: two columns with no gaps.

### 5.7 Signed out and adding to the tray

"Add to tray" and the planner's reserve button stay visible. Pressing either while signed out opens a `<dialog>`: the item's drawing, "Sign in to use your tray," then Sign in, Create a borrower account, and Keep looking. The choice is kept in the session for 30 minutes. After signing in or signing up, stock is checked again, what is still free goes in the tray, and the person returns to the page they were on with "2 added to your tray," or a plain sentence saying what was no longer free. Keep looking and Escape forget it. Every tray and request route refuses visitors on the server. With JavaScript off, the same button goes to the sign-in page with the same message.

### 5.8 Accounts `/signup`

Borrowers only: name, group (pick one or add a new one), email, and a password of at least 10 characters with a show button. The server always sets the role to borrower and ignores any role sent. The page says "Steward accounts are set up by your equipment library." Stewards are created only with `python run.py --add-steward`. Someone who joins an existing group sees only their own requests, under their own name, until a steward confirms them in the work list: "Jordan wants to join Riverside Choir." Sign-ups are limited like sign-ins. A taken email is not confirmed on screen; the message is "Check your details or sign in."

### 5.9 Everything else

How it works; Sources (MLA style, each listing the pages that use it); Accessibility; Credits; Sign in; Create a borrower account; 403, 404 and 500 pages with an empty painted outline, a plain explanation and a way back. In Phase 7: item editing, labels, spreadsheet import, Insights.

### 5.10 Tools and tour

Added on the `tools-and-tour` branch. Everything here works with JavaScript off and with the internet disconnected.

**Dashboard cards are links.** Each card's title is a real link, stretched over the card with a pseudo-element. Buttons, forms, tabs and links inside sit above it. Never a link inside a link, never a click handler on a plain box. On hover (only where the device can hover) and on keyboard focus the border turns yellow, 2 px, with no layout shift, a soft glow and a 2 px lift in 180 ms. Pressing settles it back. With less motion only the border changes.

| Steward card | Goes to | Numbers inside go to |
|---|---|---|
| Loans out today | `/desk/loans?show=out` | Groups: sorted by group. Units: the same page. Late: `?show=late` |
| Where everything is | `/board` for today | All here, Some out, All out: the board with only those items and a "Show everything" link |
| Handed out, Checked in | `?show=handed-out`, `?show=checked-in` | |
| Loans by day | `/desk/loans?day=` the chosen day | |
| In repair | `/desk/repairs` | Each item: its page |

| Borrower card | Goes to |
|---|---|
| Bring back next, Your next request | That loan on `/loans` |
| What you have | `/loans`. Each item goes to its own page |
| Next event | `/plan` with the number already set |
| Borrow again | The board on that Saturday |

**Loans `/desk/loans`, stewards only.** Every loan, with filters for Out, Late, Going out, Coming back, Handed out today, Checked in today and Past, a day picker and a group filter, all kept in the address. Each row has the same buttons as the work list. Every list has as many entries as the number that led there.

**Loans by day** covers 60 days, seven at a time, in a strip with a visible scroll bar, Earlier and Later buttons, arrow keys and whole-day snapping. One scale for all bars. One query for all days.

**Repairs `/desk/repairs`, stewards only.** Open repairs with Finish repair, finished ones with how long each took, and an "Add a repair" form: item, how many, what is wrong. The item page has "Send to repair." Only units in the shed can be sent: owned, minus in repair, minus out. If too few are left for approved loans, name those loans and ask once more, but never block. Undo for 10 seconds.

**How popular is this item?** On the item page, for stewards only: a line of how often it was borrowed over 6 months or 12 weeks, a quieter line for the average item, one sentence worked out from the data, and a hidden table. Only loans that really went out count. The unfinished month is dashed. Under 3 loans it says there is not enough history. The data is never sent to anyone else.

**Scan to check in.** `/i/<code>`, the address on each label, opens a one-button page for a signed-in steward: Check in if it is out, Hand out if it is due to leave today, otherwise Send to repair and Open item page. Everyone else goes to the item page. Opening the address changes nothing.

**Reserve from the calendar.** Each of the next 60 days on the item page is a link. Tap one day, then a later one to stretch the loan. A bar at the bottom shows the dates, how many are free on all of them, the amount and Add to tray. With none free it offers the nearest open days and the waitlist.

**Chat.** A round button at the bottom right of every page opens it. Answers come only from the shed's records, the written answers and the site's pages. No AI, no packages, no connection. Without JavaScript the button opens `/chat`.

**Search and help.** Control+K, Command+K or the search button in the dock. Results in four groups: Answers, Items, Pages, Actions, and only what the person's role may see, enforced by the server. Answers come word for word from `data/answers.csv`, ranked with BM25 written in `core/answers.py`. When nothing scores well enough it says "I could not find that." It never writes new text. `/help?q=` does the same with JavaScript off. It is called "Search and help."

**Impact counter.** "42 loans shared instead of bought, by 6 groups, from one shed." One loan here is one item lent on one request, counted from the movements. It links to "How we count" on How it works, and says "Demo data" while the demo is loaded.

**Quick tour.** Offered once, in a small card that blocks nothing. Three stops: the board and its days, the planner's dial, the tray. Back, Next, Skip and Escape. It never moves on by itself. The choice is kept in a cookie, and "Take the tour" stays in the footer.

### Words

One name per thing: reserve, pick up, return, hang back, tray, steward, shelf. A button and its confirmation match ("Reserve 5 items," then "5 items reserved"). Errors say what happened and what to do, with no apology and no codes. American English. Dates as "Saturday, April 17."

## 6. Stack and folders

Python 3.12 or newer, Flask, SQLite (WAL mode, foreign keys on), Jinja pages, hand-written CSS and JavaScript modules. No build step.

```text
run.py                      python run.py  |  --demo --reset  |  --host 0.0.0.0
config.py
pegwell/
  __init__.py  db.py  schema.sql  seed.py  live.py  security.py
  queries/*.sql
  core/   availability.py  reservations.py  planner.py  ledger.py  search.py  answers.py
          facts.py  passages.py
          loanbook.py  repairs.py  popularity.py  impact.py  clock.py
  web/    pages.py  board.py  plan.py  loans.py  desk.py  desk_loans.py  repairs.py  scan.py
          help.py  chat.py  tour.py  auth.py  api.py
  views/  layout.html  partials/  pages/
  static/ css/  js/  art/  fonts/
data/     items.csv  organizations.csv  rules.csv  sources.csv  answers.csv
tests/    core/  web/  browser/
docs/     SPEC.md  PROGRESS.md  DECISIONS.md  ARCHITECTURE.md  AI_USE.md  SOURCES.md
          CREDITS.md  TESTING.md  STUDY_GUIDE.md
```

`core/` never imports Flask. Routes are thin: check permission, read input, call core, respond. Every module opens with a short comment saying what it is for. Comments explain why, not what. Functions stay under about 40 lines. Python follows PEP 8 with type hints. `core/clock.py` is the only place that knows today's date, so tests and demos can set it.

## 7. Database

`organizations` (name, is_demo) · `users` (name, email unique, password_hash, role borrower or steward, organization, membership of asked, member or refused) · `shelves` · `items` (slug unique, name, shelf, art symbol, quantity >= 0, cleaning_days, size, weight, carriers, fits_in_car, included, notes, active) · `requests` (user, purpose, pickup_date, return_date with check return >= pickup, status, created_at, decided_by, decline_reason) · `request_lines` (request, item, quantity > 0, unique together) · `movements` (item, request, kind, quantity, by_user, at, reverses; a trigger blocks update and delete) · `decisions` (request or person, kind, by_user, at, reason, reverses; the same trigger) · `repairs` (item, quantity, reason, opened_at, closed_at) · `event_types` · `rules` · `sources` · `notices` · `turned_away` (item, dates, quantity short).

Stored request status is one of waiting, approved, out, returned, declined, cancelled. **Late is calculated, never stored.** Waiting, approved and out all hold stock.

## 8. Core logic

### 8.1 Availability

`free_units(item, start, end, today)` returns how many units can be promised for every day from pickup through return.

- Pickup and return days both count as used.
- A booking occupies pickup through return plus `cleaning_days`. The new request also needs its own cleaning days clear.
- An unreturned loan past its return date counts as out through today. Only units not yet back count.
- Units in repair are subtracted from the total first.
- The answer is total minus the **busiest single day**, not minus the sum of bookings. Use a sweep: add +quantity at each start and -quantity the day after each end, sort, keep a running total, record the peak.
- Show the answer as at least 0, and flag a negative result to the steward as a conflict.

Required test values. 12 tables. Choir 5 on April 16-17, Food pantry 4 on April 17-18, Scouts 8 on April 19-20, 2027.

| Case | Free |
|---|---|
| April 16-20 | 3 (adding bookings would wrongly say none) |
| April 18 only | 8 |
| April 18-19 | 4 |
| April 21-22 | 12 |
| April 16-20 with 2 in repair | 1 |
| April 16-20 with 1 cleaning day | 0 |
| April 21-22 with 1 cleaning day | 4 |
| April 20 only, today is April 20, Choir never returned | raw -1, shown as 0, conflict flagged |

Also compare against a simple day-by-day count on 1,000 random cases with a fixed seed.

### 8.2 Reservations

Check and save inside one transaction opened with `BEGIN IMMEDIATE`, so nobody can book between the check and the save. The whole list succeeds or nothing is saved, and the reply names every item that fell short. Test: 40 simultaneous requests for the last unit, one winner, repeated 20 times.

### 8.3 Planner

Each rule row has: event type, item, formula, number, condition, reason, source (or blank for a house rule). Formulas: `per_people` (round up people / n), `percent_of_people` (round up people x n%, divided by places per unit), `per_item` (n for each of another item), `fixed`. Run `per_item` rules last. Example for 120 people, outdoors, seated meal:

- Folding tables: 120 / 8 = 15. House rule.
- Folding chairs: 120. House rule.
- Wheelchair-accessible places: 5% of 120 = 6 places, so 3 accessible tables with 2 places each. Source: 2010 ADA Standards 226.1.
- Canopies: 120 / 30 = 4. House rule.
- Canopy weights, 40 lb: 4 legs x 4 canopies = 16. Source: UC Irvine canopy safety guide (40 lb or more per leg for 10 by 10; double for larger).

### 8.4 Ledger, search, substitutes

State comes from movements and decisions. Undo adds a reversing row. Search uses edit distance written by hand, allowing one mistake for words of 4 to 6 letters and two for longer. Substitutes rank by same shelf, then closest size, then most free.

## 9. Live updates

`GET /events` is a Server-Sent Events stream. After a committed change, `live.py` broadcasts `{"items":[ids],"version":n}` to every open page, and the page fetches only those pegs. Send a comment line every 15 seconds. Drop closed connections. If a stream fails, check `/api/board/version` every 5 seconds and show a quiet "Reconnecting." Run on Waitress with one process and at least 16 threads, since each open stream holds one; cap streams at 10. Never include borrower names in broadcasts. Dashboards listen to `/events?about=loans`: a steward hears every loan change there, and a borrower hears only their own group's.

## 10. Security

Werkzeug scrypt password hashes. Signed session cookies: HttpOnly, SameSite=Lax, Secure when served over HTTPS. New session at sign-in. Hand-written form token on every change request. Server-side role check on every route through one decorator, with a test that loops over every route. Parameterized SQL only. Five failed sign-ins for an email and address cause a one-minute wait. Sign-in errors never reveal whether an account exists. After sign-in, people are only sent to pages on this site. Headers: `Content-Security-Policy: default-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'self'; form-action 'self'`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: same-origin`. The secret key comes from the environment; demo mode creates one.

## 11. Accessibility

- Pegs are a list of links. Name: "Folding table, 7 of 12 free on Saturday, April 17."
- Every drag has a button that does the same thing. Nothing relies on hover.
- Status always has words and a shape as well as color.
- Focus: 3 px white outline with an ink ring inside it, visible on glass and on white. Focus is never hidden behind the ruler or tray.
- Targets 44 by 44 px. Reflows at 400% zoom. Works in forced-colors mode.
- One polite live region. While the ruler moves, announce only after 400 ms of rest.
- Form errors: summary at top that takes focus, linked to each field, plus text beside the field.
- Dialogs use `<dialog>`, return focus, and close with Escape.
- Charts have text versions.
- Display switches: dark mode in the dock, larger text and less motion in the footer. Each works at once, with no Save button. Stored in a cookie so the server renders the next page without a flash. Without JavaScript a Save button appears.
- Core tasks work with JavaScript turned off, using normal forms and pages.

## 12. Demo data

Dates are always relative to today, so the demo never goes stale. `python run.py --demo --reset` rebuilds it in under 3 seconds and prints one steward and two borrower accounts (one with loans, one brand new) and the network address.

- Six invented groups: Riverside Choir, Eastside Food Pantry, Scout Troop 12, Maple Street Garden, Oak Hill Band Boosters, Northgate Reading Club.
- A brand new group, Lakeside Tutoring, with no loans, and Jordan, who is waiting to be confirmed as a member of Riverside Choir.
- About 24 items, including: canopy 10 by 10 (6), canopy weight 40 lb (24), folding table (12), accessible table (4), folding chair (150), PA speaker (1), megaphone (1), projector (1), screen (1), drink cooler (3), clothing rack (5), hand truck (2), wagon (2), safety cones (24), first aid kit (2), cord reel (2), lantern (8), sign stand (6).
- On today's board: most items in, three out, one late, one in repair, two requests waiting that compete for the same item, two pickups and two returns due.
- Over the next 14 days the ruler must show visible change on most days.
- About 40 more finished loans over the last 6 months, with ups and downs, and a few approved ones 2 to 8 weeks ahead. They never overbook, and today's board and work list stay as described above.

`data/sources.csv` starts with the rows below. Mark each `verified = no`. I will open each source and change it to yes. Print a reminder in the server log, not on the site, while any used source is unverified.

| Claim | Source |
|---|---|
| Baltimore ToolBank saved partners $757,500 in 2024 (p. 39) and served 303 member agencies (p. 38) | Montgomery County Council (MD) Summer Fellows report, 2025, montgomerycountymd.gov/COUNCIL/Resources/Files/Summer_Fellows/2025/Hoffman.pdf |
| Manual inventory tracking helped close many early programs (p. 8) | Same report |
| At least 5% of seating and standing spaces at dining surfaces must be accessible | 2010 ADA Standards, section 226.1 |
| 40 lb or more per leg for a 10 by 10 canopy; double for larger | UC Irvine Environmental Health and Safety, Canopy Safety Reference Guide |

## 13. Quality bar

- Tests: core logic, every route's permissions, and full journeys in Chromium at three sizes with zero console errors. Axe finds no serious or critical issues on any page.
- First load under 300 KB. Board usable in under 1 second on a local network. No layout shift when fonts load.
- Every screen has designed empty, loading, error and success states. Double-tapping a button never creates two records.
- Print styles for the pull list.
- Spell check runs over all visible text.

## 14. Phases

**Phase 1, Foundation.** Project, config, tokens, base and layout CSS, page frame, security headers, error pages, first 12 item drawings, and a `/style` page (development only) showing every color, type size, component and peg state. *Done when* `/style` looks right at three sizes, axe is clean, and the contrast test passes.

**Phase 2, Logic.** Schema, queries, demo data, clock, ledger, search. Availability and reservations, with tests. *Done when* every test in sections 8.1, 8.2 and 8.4 passes.

**Phase 3, The board.** Board, list view, ruler, item page, home section 1. *Done when* moving the ruler moves the right pegs by mouse, touch and keyboard, and the list always agrees with the board.

**Phase 4, Borrow and return.** Sign-in, tray, review, My loans, Desk, notices, live updates. *Done when* checking in a canopy on a phone puts it back on the laptop's board within a second, and the race test passes 20 times.

**Phase 5, Plan and prove.** Planner, Sources, How it works, Accessibility, Credits, the rest of Home. *Done when* every figure on the site has a visible source or says "House rule."

**Phase 6, Test and freeze.** Full test pass, fixes from using the site yourself as each kind of person, performance, `ARCHITECTURE.md`, `TESTING.md`, a `README.md` with setup steps for a beginner on Mac and Windows, and backup instructions for running from a USB drive. Also write `STUDY_GUIDE.md` for me: the whole site explained in plain words, each important file in a short paragraph, the availability method worked through with the tables example, and the 25 questions judges are most likely to ask, each with a 30-second answer and the file to open on screen. *Done when* the main journey runs ten times in a row with no errors and with the internet disconnected.

**Phase 7, Extras.** Start only when phases 1 to 6 are fully passing. Waitlist, item editing, printed labels with short code and QR, spreadsheet import with a preview and clear row errors, Insights (busiest, idle, turned away). *Done when* each has tests and the full suite still passes.

## 15. Before you say it is finished

Act as an FBLA judge and score the site from what you can see in the browser and the code: coding style, usability and accessibility, color and type, graphics, how well a newcomer understands the topic, advanced coding, grammar, cited sources, working on phone, tablet and laptop, error-free interactivity, consistency across pages, and documentation. Fix everything that falls short of the top band, then score it again.

Then give me a short summary: how to start the site, the demo sign-ins, what you decided on your own, the sources I must check, and anything that is not working. Be honest about gaps.

Start now. Save the spec, write `CLAUDE.md`, then build Phase 1 and continue through every phase until the site is finished.
