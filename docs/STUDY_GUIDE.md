# Study guide

Read this with the site open. Try to say each answer in your own words.

## The site in one minute

Small nonprofits each buy the same canopy and tables, use them a few days a year, and store them the rest. Pegwell is one shared pool with one place to see it, reserve from it and return to it. The board works like a workshop wall where each tool's outline is painted behind it: an empty outline means the item is out, and its tag says when it is back. Tap a day and the board shows any of the next 14 days.

Three kinds of people use it. **Visitors** look, but never see names. **Borrowers** plan, reserve and return. **Stewards** approve, hand out, check in and look after items.

## The important files

- **`run.py`** starts everything. It makes the database if there is none, prints the addresses, and runs the Waitress server.
- **`pegwell/__init__.py`** builds the app: joins the routes together and sets the error pages.
- **`pegwell/db.py`** opens the database and runs queries by name. `write()` is the all-or-nothing transaction.
- **`pegwell/schema.sql`** is every table. Look at the two triggers that protect the ledger.
- **`pegwell/core/availability.py`** answers "how many are free?" It is the most important file. Know it well.
- **`pegwell/core/reservations.py`** makes, approves, declines, cancels and extends requests.
- **`pegwell/core/ledger.py`** hands out, checks in and undoes.
- **`pegwell/core/planner.py`** turns "120 people, outdoors" into a list, using `data/rules.csv`.
- **`pegwell/core/search.py`** finds items despite typing mistakes, and ranks substitutes.
- **`pegwell/core/board.py`** decides what each peg and tag says.
- **`pegwell/security.py`** holds form tokens, headers, the role check and the sign-in limit.
- **`pegwell/live.py`** tells open pages that something changed.
- **`pegwell/static/js/board.js`** runs the board in the browser. `ruler.js` (the day strip), `pegs.js` and `motion.js` each do one part.
- **`pegwell/static/js/item.js`**, **`plan.js`** and **`dial.js`** run the item page and the planner.
- **`pegwell/static/js/display.js`** runs the dark mode, larger text and less motion switches.
- **`pegwell/static/js/transitions.js`** decides what moves when one page changes into the next.
- **`pegwell/static/css/tokens.css`** is every color and size.
- **`pegwell/static/art/items.svg`** is every drawing.

## Availability, worked through

We own 12 tables. Choir has 5 on April 16-17. Food pantry has 4 on April 17-18. Scouts have 8 on April 19-20. How many are free for all of April 16-20?

**The tempting wrong answer:** 5 + 4 + 8 = 17, more than 12, so none. But they are not all out on the same day.

**The right way:** find the busiest single day.

| Day | What changes | In use |
|---|---|---|
| April 16 | Choir takes 5 | 5 |
| April 17 | Pantry takes 4 | **9** |
| April 18 | Choir's 5 are back | 4 |
| April 19 | Pantry's 4 are back, Scouts take 8 | 8 |
| April 20 | Nothing | 8 |

The busiest day uses 9, so 12 - 9 = **3 are free**.

The code does this with a **sweep**. Each booking becomes two changes: plus its quantity on the first day, minus its quantity on the day after the last. Sort the changes by date, keep a running total, and remember the highest. With *n* bookings, the slowest step is the sort, so it takes about *n* log *n* steps however long the dates are.

Three extras: units in repair come off the total first; cleaning days make each booking longer; a late loan counts as out through today.

## 25 questions judges may ask

**1. What problem does this solve?**
Small nonprofits buy the same gear, use it a few days a year and store it the rest, because nobody knows what the group down the road owns. Pegwell makes one pool everyone can see. *Show: the home page.*

**2. Who wrote the code?**
Claude Code, an AI tool, wrote it from my specification. I decided the idea, the rules, the design system and the test values. It is credited on the Credits page and in `AI_USE.md`. *Show: `docs/AI_USE.md`.*

**3. Then what do you understand about it?**
Ask me how availability works. It finds the busiest single day, rather than adding every booking together. I can work the tables example by hand. *Show: `core/availability.py`.*

**4. Why does the board look like this?**
Workshops paint an outline behind each tool so a missing one is obvious. You understand the board before you read a word. *Show: `/board`, then tap a day.*

**5. Did you use a template or framework for the design?**
No. There is no CSS framework, theme, icon pack or site builder. Flask is used on the server to connect addresses to pages. The CSS, JavaScript and drawings were made for this site. *Show: `static/css/`.*

**6. How do you stop two people from booking the last speaker?**
Checking and saving happen in one transaction that locks writing at the start. The second person waits a moment, then is told it is gone. A test sends 40 requests at once, 20 times, and there is always exactly one winner. *Show: `reserve` in `core/reservations.py`.*

**7. How does the outline always match the item?**
It is the same drawing used twice. Every color in it is a variable. One copy gets real colors; the other sets them all to outline green. *Show: `.peg__outline` in `components.css`.*

**8. How do other screens update without a refresh?**
Each open page keeps a connection called Server-Sent Events. After a change is saved, the server sends the item numbers, and the page fetches those pegs. *Show: `live.py`, with two windows open.*

**9. Why not WebSockets?**
Those are for talking both ways. We only need the server to talk to the page, so the simpler tool fits, and the browser reconnects by itself. *Show: `static/js/live.js`.*

**10. What if the live connection drops?**
The page checks a version number every 5 seconds and shows "Reconnecting" if the server does not answer. Nothing is lost, because the truth is in the database. *Show: `static/js/live.js`.*

**11. How are passwords kept safe?**
We store a scrypt hash, not the password. Scrypt is slow on purpose, which makes guessing expensive. Five wrong tries mean a one-minute wait, and errors never say whether an account exists. *Show: `web/accounts.py`.*

**12. What stops SQL injection?**
Queries live in `.sql` files with named gaps. Values are sent separately, so typed text can never become a command. *Show: `queries/items.sql`.*

**13. What stops another website from sending our forms?**
Every form carries a secret token that matches the person's session. Another site cannot know it. Without it, the server refuses. *Show: `check_form_token` in `security.py`.*

**14. How do you know permissions are right?**
Every route has an `@access` line. A test loops over every route as a visitor and as a borrower, and fails if anything is open that should not be. *Show: `tests/web/test_security.py`.*

**15. What does the privacy rule for visitors mean?**
Visitors see "Out, back Monday," never who has it. The server leaves the name out, so it is not hidden in the page either. *Show: `_out_tag` in `core/board.py`.*

**16. How is it accessible?**
Everything works by keyboard. Status uses words and shape as well as color. Because the glass lets color through, a test measures text contrast from pictures of every page. There is a plain list view, dark mode with strong contrast, larger text and less motion. axe finds no problems on any page at three sizes. We have not yet tested with people who use screen readers daily. *Show: the day strip with arrow keys.*

**17. What does it do on a phone?**
The dock moves to the bottom, pegs go two across, the day strip swipes, and the Desk becomes tabs. *Show: a phone, or a narrow window.*

**18. Where do your figures come from?**
From `data/sources.csv`. Each figure has a link beside it and an entry on the Sources page. Our own planning numbers say "House rule." Before presenting, I open each source myself. *Show: `/sources`.*

**19. How does the planner decide?**
Each rule is a row in a spreadsheet: an item, a formula, a number and a reason. For 120 people at 8 to a table, 120 / 8 = 15 tables. Canopy weights depend on canopies, so they run last. *Show: `data/rules.csv`, then `/plan`.*

**20. How does search handle typing mistakes?**
It counts the fewest letter changes between two words, called edit distance. One change is allowed for words of 4 to 6 letters and two for longer. Try "canpy." *Show: `edit_distance` in `core/search.py`.*

**21. How does Undo work?**
Nothing is erased. Undo adds an opposite row, the way an accountant corrects a mistake. The database refuses to change or delete old rows. *Show: the triggers in `schema.sql`.*

**22. Why SQLite?**
It is one file, needs no separate server, and works offline. It allows one writer at a time, which is enough for a town's groups. *Show: `db.py`.*

**23. What happens without JavaScript, or without internet?**
Both work. Pages are complete HTML with ordinary forms, and scripts add speed and movement. The font and drawings are served from this computer. *Show: turn off Wi-Fi and reload.*

**24. How did you test it?**
Over 200 automated tests: the logic, every permission, every page for accessibility, spelling, dead links, and the whole loan ten times in a row in a real browser. *Show: run `pytest tests/core`.*

**25. What would you do next?**
Try it with real groups and a real steward, test with screen reader users, add email reminders before a return date, and test in more browsers. *Show: the limits in `docs/ARCHITECTURE.md`.*

## Practice

Run `--demo --reset` just before you present. Then do this, talking as you go: tap a few days; turn the planner dial; reserve lanterns as the garden; approve and hand them out as the steward; check in the megaphone on the phone while the laptop shows the board.
