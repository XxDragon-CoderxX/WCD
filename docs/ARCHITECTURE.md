# How Pegwell fits together

```text
Browser  ->  web/ (routes)  ->  core/ (decisions)  ->  db.py  ->  queries/*.sql  ->  SQLite
   ^              |
   |              v
   +-- live.py: "these items changed"
```

## The layers

| Folder | Job | Rule |
|---|---|---|
| `views/` | HTML pages | No styles or scripts inside |
| `static/css/` | Looks. Layers: tokens, base, layout, components, pages, still | Colors only in `tokens.css` |
| `static/js/` | Movement and instant updates | Pages still work without it |
| `web/` | One function for each address: check who, read the form, call core, answer | Thin |
| `core/` | All decisions: what is free, what is late, who can reserve | Never imports Flask |
| `queries/` | All SQL, each with a name | None in Python |

## One reservation, step by step

1. The browser sends the form to `tray_reserve` in `web/board.py`.
2. `security.py` has already checked the form token. The `@access("borrower")` line checks the person is signed in.
3. `reserve` in `core/reservations.py` opens a transaction with `BEGIN IMMEDIATE`. From here nobody else can write.
4. It records the form's one-time key. If the key was used before, this is a double tap, and it stops.
5. It loads bookings and repairs, and asks `availability.py` about each item.
6. Anything short: undo everything and name each item. Nothing short: save the request and its lines, then commit.
7. After the commit, `live.py` sends the item numbers to every open page. Each page fetches just those pegs.

## The tables that matter most

- `requests` and `request_lines`: who wants what, and when.
- `movements`: the ledger. Every hand-out and check-in adds a row. Triggers block changing or deleting rows.
- `decisions`: the same idea for approvals and for people joining a group. Undo adds a row that reverses an earlier one.
- `users.membership`: `asked` until a steward confirms that someone belongs to a group that already exists. The `borrowers` view gives the name each kind of reader may see.

`upgrade.sql` adds the newer parts to an older database when the site starts. A test checks that it agrees with `schema.sql`.
- `repairs`: units that cannot be lent.

Nothing stores "how many are free" or "late." Both are worked out when asked, so they cannot go out of date.

## Live updates

Each open board keeps one Server-Sent Events connection to `/events`. That costs one server thread, so there are 24 threads and at most 10 streams. The eleventh page, or one whose connection drops, asks `/api/board/version` every 5 seconds instead. Messages hold item numbers and a version, never names.

Dashboards use `/events?about=loans`. The server decides whose changes each one hears: all of them for a steward, and only the group's for a borrower. The message says only that something changed. The page fetches itself again, and `js/morph.js` changes what is different without touching a form in use.

## The tools

- **Loans page.** `core/loanbook.py` sorts every request into lists such as Late and Going out. The dashboard's numbers and the page's lists are counted the same way, and a test compares them.
- **Repairs.** `core/repairs.py` adds a row to `repairs`. `stock.py` takes open repairs off the total, so every page that asks "how many are free?" changes at once.
- **Popularity.** `core/popularity.py` counts rows from the query `item_loans`. `web/board.py` asks for it only when the reader is a steward, so nobody else's page ever holds it. `core/impact.py` uses the same query.
- **Scanning.** `web/scan.py` answers `/i/<code>`. It only reads. The buttons on it are the same forms as the work list.
- **Calendar.** Each day is a link with the dates in its address. `js/calendar.js` turns two taps into a range, and the server draws the bar.
- **The chat.** `web/chat.py` answers `/api/chat` and the page `/chat`. `core/facts.py` reads what is asked and fills in sentences from an item's row and `availability.py`. `core/passages.py` cuts the public pages into paragraphs, which `answers.py` ranks like any written answer. `js/chat.js` shows the messages.
- **Search and help.** `web/help.py` builds the results for `/help` and `/api/ask` from one function. `core/answers.py` ranks `data/answers.csv`. Rows for other roles are left out before ranking.
- **Tour.** `web/tour.py` holds the stops. `js/tour.js` draws the light.

## Movement

The server always sends the finished page. Scripts add movement on the way to it.

- **Between pages:** the browser's own cross-document view transitions, in `css/transitions.css`. `js/transitions.js` loads in the head and decides the direction, which drawing travels, and where the dock's highlight starts. A press during the movement ends it at once and still counts.
- **On a page:** `js/motion.js` holds every animation. With less motion it makes each change instant.
- **Planner and item page:** `js/fresh.js` asks the server for the new page and the script merges it into the old one. The rules stay in Python and are never copied into JavaScript.
- **Glass:** a pane's blur stops working if a parent has opacity, a filter or a transition name, so names sit on the panes themselves. A test checks this.

## Security in one list

Scrypt password hashes; signed, HttpOnly, SameSite cookies; a new session at sign-in; a form token on every change; a role on every route, proved by a test that visits them all; sign-up that can only make borrowers; visitors refused by every tray route on the server; SQL values always passed separately; a one-minute wait after five wrong passwords; a limit of eight sign-ups in ten minutes from one address; a content policy that refuses code from anywhere else. The policy allows `data:` pictures, because the landing page turns our own drawings into pictures for its rings.

## Limits to know about

- One process only, because the list of live streams is in memory.
- SQLite allows one writer at a time. That is plenty for a town, not for a country.
- The sign-in and sign-up limits are in memory and reset when the server restarts.
- The sign-up page lists the names of the groups so people can pick theirs. It shows nothing about their loans.
- Search and help finds only what is written in `data/answers.csv`. The chat adds the shed's records and the site's pages. It matches words and does not understand language, so an unusual wording can miss or get a nearby answer.
- The tray and the remembered item live in the signed session cookie. People cannot change it, but they could read their own.
