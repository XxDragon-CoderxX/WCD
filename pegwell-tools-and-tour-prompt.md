# Pegwell: ask box, clickable dashboards, repairs, scanning and a tour

Add the eleven things below to the site as it is now. Keep the look, the logic, dark mode, page transitions and live updates. `CLAUDE.md` and `docs/SPEC.md` still rule: from scratch, no new packages, languages in separate files, works offline, WCAG 2.2 AA, and everything works with JavaScript off.

Start a branch named `tools-and-tour` from `dashboards-and-accounts`. Read `docs/PROGRESS.md` and `docs/DECISIONS.md`, then add these features to `docs/SPEC.md` before writing code. Do it all without stopping to ask. Use the frontend-design skill for design choices, and use Playwright to look at screenshots after every visual change.

## Quick fixes first

### 1. Rounder corners become half as round
- Cards and panes go from 28 px and 26 px to **14 px**. Set `--round-pane: 14px` in `tokens.css`, and make `.dash__panel` and the pane rules in `transitions.css` use that one token instead of their own numbers.
- Nothing inside a card may be rounder than the card, so `--round-control` goes from 20 px to 10 px. Bring the other hard-coded corners (12, 14, 16, 17, 22, 24 px) into line using tokens.
- Keep the dock, pills, switches, rings and paper tags as they are. The phone dock uses `--round-pane` today, so give it its own token first.

### 2. Dashboard cards light up and lead somewhere
- **Hover and keyboard focus:** the border turns gold (`--yellow`, 2 px, with no layout shift), with a soft gold glow and a 2 px lift, over 180 ms. Pressing settles it back. Only use the hover version where the device can hover. With less motion, the border changes and nothing moves. In dark mode, the coral card already has a yellow border, so give it the glow as well.
- **The whole card is clickable.** Make the card's title a real link and stretch it over the card with a pseudo-element. Buttons, forms, tabs and links inside sit above it and keep working. Never put a link inside a link, and never use a click handler on a plain box.
- Each number inside a card is its own link when it has a more exact page.

| Steward card | Card goes to | Numbers inside go to |
|---|---|---|
| Loans out today | `/desk/loans?show=out` | Groups: the same page sorted by group. Units: the same page. Late: `?show=late` |
| Where everything is | `/board` for today | All here, Some out, All out: the board showing only those items, with a clear "Show everything" link |
| Handed out | `/desk/loans?show=handed-out` | |
| Checked in | `/desk/loans?show=checked-in` | |
| Loans by day | `/desk/loans?day=` the chosen day | |
| In repair | `/desk/repairs` | Each item: its page |

| Borrower card | Goes to |
|---|---|
| Bring back next | That loan on `/loans` |
| What you have | `/loans`. Each item goes to its own page |
| Your next request | That request on `/loans` |
| Next event | `/plan` with the number already set |
| Borrow again | The board on that Saturday |

- **`/desk/loans` is a new page,** stewards only: every loan, with filters for Out, Late, Going out, Coming back, Handed out today, Checked in today and Past, plus a day picker and a group filter. Filters live in the address. Each row shows the group, items, dates and status, and has the same action buttons as the work list. Every list length must equal the number on the card that led there. Add it to the steward sub-menu as "Loans."

### 3. Loans by day: see more than a week
- The bar card now covers the next **60 days**, seven at a time, in a strip that scrolls sideways with a **visible, styled scroll bar**. It works by dragging the bar, trackpad, touch and arrow keys, snaps to whole days, and has Earlier and Later buttons at least 44 px wide.
- Show the month when it changes. Keep "Today" one press away once someone scrolls. All bars share one scale, so heights stay comparable.
- Tapping a day still updates the heading and the pickups and returns line. Add "See these loans," which goes to that day on `/desk/loans`.
- Today `loans_by_day` runs a query for every day. Get all the days in one query. The small 14-day line on the coral card stays at 14.

## Stewards

### 4. Add to the repair list
- A "Send to repair" button on the item page (stewards only), and an "Add a repair" form on a new **`/desk/repairs`** page. Fields: item, how many, and what is wrong.
- Only units that are in the shed now can be sent: owned, minus already in repair, minus out on loan. Say so plainly if the number is too high.
- If this leaves too few for loans already promised, show which loans are affected and ask for a second confirmation. Do not block it, because broken is broken.
- `/desk/repairs` lists open repairs with Finish repair, then finished ones with how long each took. The dashboard's repair card always shows, with an "Add a repair" button and a friendly empty message.
- It uses the existing `repairs` table and `open_repair` query with a `batch`, so the 10-second Undo works. The board updates live on every screen.

### 5. How popular is this item?
- On the item page, stewards see a **line graph** of how often the item was borrowed, for the last 6 months by month, with a switch to the last 12 weeks by week.
- Count loans that really went out (`out` and `returned`). Draw a second, quieter line for the average of all items. Make the unfinished current month dashed.
- Above it, one plain sentence worked out from the data: "Borrowed 7 times in 6 months. The 2nd most borrowed of 26 items." Below 3 loans, say there is not enough history yet instead of claiming a trend.
- Points show their number on hover, focus and tap. Include a hidden table with the same numbers. Draw it as SVG on the server, like the existing line.
- Borrowers and visitors never receive this data. Link to the same graph from each row on Insights.

### 6. Scan to check in
- Labels already hold the address `/i/<code>`. When a **signed-in steward** opens it, show a simple phone page for that item: its drawing, who has it, and one large button for the likeliest action. Out now: **Check in**. Due to go out today: **Hand out**. Otherwise: **Send to repair** and **Open item page**.
- If several groups have some, list each with its own button. Late ones come first.
- Everyone else still goes to the item page, as now. If nobody is signed in, that page shows a small "Steward? Sign in to check this in" link that returns to the scan page.
- Reuse the existing check-in form, with how many and "Good to lend again?", and Undo. After a check-in, say "Ready for the next scan."
- Opening the address never changes anything by itself. Only the button does. The phone's own camera does the scanning, so no camera code is needed.

## Everyone

### 7. Tap a day on the calendar to reserve it
- In "The next 60 days" on the item page, every day becomes a link. Tap one day to choose it. Tap a later day to stretch the loan to that day. Tap again to start over. Show the chosen days as one joined band.
- A bar slides in at the bottom of the screen with the dates, the number free for **all** of those days, a quantity stepper and **Add to tray**, so nobody has to scroll up. It updates the date fields and the 14 bars above, and they update it.
- It uses the same forms and checks as now, so visitors still get the sign-in window and keep their item. Stewards can choose days but see no tray button.
- A day with none free can still be tapped. The bar then offers the nearest open days and the waitlist. Days in the past cannot be chosen.
- Arrow keys move by day and by week, Enter chooses, and each day says "Friday, April 16. 7 free." The bar never covers the focused day. With JavaScript off, each link chooses that single day.

### 8. One box for search and questions
- **Control+K, or Command+K on a Mac,** opens it from any page. So does a search button in the dock, because phones have no such keys. Escape closes it and returns focus.
- As you type, results appear in groups: **Answers, Items, Pages, Actions.** Arrow keys move, Enter opens. Before typing, show four useful suggestions for that person's role.
- Items show their drawing and how many are free today. Typing a label's code goes straight to that item. Actions are real ones, such as "Turn on dark mode," "Plan for 80 people" or, for stewards, "Add a repair." Nothing that changes a loan runs from here; it opens the right page.
- People only see pages, loans and actions their role allows, and the server enforces that.

**Answering questions, with no AI and no internet**
- Keep the answers in one file, `data/answers.csv`: question, answer, link, who it is for, and extra words people might use. Write 30 to 40 short ones about borrowing, returning late, sharing a date, membership, repairs, the planner, accounts, accessibility and dark mode. Every answer must match what the site really does.
- Rank them with **BM25**, written by us in `core/answers.py`, using the word matching, typo room and synonyms already in `core/search.py`. The address is `/api/ask`, and it works the same at `/help?q=` with JavaScript off.
- Show the best answer word for word, with a link to the page that explains it, then two related ones. "How do I give it back late" should find the late return answer.
- If nothing scores well enough, say "I could not find that," and offer the board, the planner and How it works. Never guess and never write new text.
- Do not add MiniSearch, FlexSearch, Transformers.js or any model. They break the no-packages rule, and this is small enough to explain to a judge.
- Call it "Search and help." Do not call it AI.

### 9. Impact counter
- On the landing page and the steward dashboard, in one line: "**42** loans shared instead of bought," then "by 6 groups, from one shed." Count every item loan that really went out, from the movements, and never type a number in by hand.
- It counts up once when it first appears. It links to a short "How we count" note on How it works, which says what a loan is and what it does not prove. While demo data is loaded, label it "Demo data."

### 10. Quick tour
- On a first visit, offer it in a small card that blocks nothing: "New here? Take the 20-second tour," with Start and No thanks.
- Three stops: **the board and its days, the planner's dial, the tray.** Each dims the page, lights up the real control, and says one short sentence. Let people use the control while it is lit. Visitors, who have no tray yet, are told it appears after signing in.
- Show "2 of 3" with Back, Next and Skip. Escape skips. Never move on by itself. It moves between pages with the normal page transition.
- Remember the choice in a cookie, so it is never offered twice. "Take the tour" stays in the footer. It must work on phones, in dark mode and with a keyboard.

### 11. Demo data to match
- The demo has only 12 finished loans, so popularity lines would look flat. Add about 40 more finished, invented loans over the last 6 months, with believable ups and downs, and a few approved ones 2 to 8 weeks ahead so the longer strip has something to show.
- They must never overbook, and today's board, the work list and the two competing requests must stay as they are. The reset must still take under 3 seconds.

## Done when

All old tests still pass, and new ones prove, at 390, 820 and 1440 px wide and in both looks, with no console errors:

1. Every dashboard card and number opens the right page, and that page's count matches the card.
2. Buttons inside cards still work and do not open the card's link.
3. The strip reaches day 60 with the mouse, touch and keyboard.
4. A repair lowers the free count everywhere, cannot exceed what is in the shed, warns about promised loans, and can be undone.
5. The graph's numbers match a separate query, and borrowers and visitors cannot get them from any route.
6. Scanning as a steward checks in a loan. As a borrower or visitor it never offers to. Opening the address alone changes nothing.
7. Tapping one day, then a later day, then Add to tray reserves exactly those days. The same for a visitor who signs in halfway.
8. Twenty real questions, some with typos, each find the right answer, and five unrelated ones find nothing.
9. The search box shows nothing a person's role may not see.
10. The tour can be skipped, finished, and is not offered again.
11. The accessibility scan is clean, and contrast passes with the new hover border.

Commit each feature separately. Update `PROGRESS`, `DECISIONS`, `ARCHITECTURE`, `TESTING` and `AI_USE`. Add to `STUDY_GUIDE.md`, in plain words, how BM25 ranks an answer (with one worked example), how the popularity line is counted, and how a repair changes what is free. Finish with screenshots of every new or changed page, then use the site once as a visitor, a borrower and a steward and fix the five weakest things you notice.
