# Study guide

Read this with the site open. Try to say each answer in your own words.

## The site in one minute

Small nonprofits each buy the same canopy and tables, use them a few days a year, and store them the rest. Pegwell is one shared pool with one place to see it, reserve from it and return to it. The board works like a workshop wall where each tool's outline is painted behind it: an empty outline means the item is out, and its tag says when it is back. Tap a day and the board shows any of the next 14 days.

Three kinds of people use it. **Visitors** look and plan, but have no tray and never see who has an item. **Borrowers** reserve and return, and start at their group's dashboard. **Stewards** approve, hand out, check in and look after items, all from their own dashboard.

## The important files

- **`run.py`** starts everything. It makes the database if there is none, prints the addresses, and runs the Waitress server.
- **`pegwell/__init__.py`** builds the app: joins the routes together and sets the error pages.
- **`pegwell/db.py`** opens the database and runs queries by name. `write()` is the all-or-nothing transaction.
- **`pegwell/schema.sql`** is every table. Look at the two triggers that protect the ledger.
- **`pegwell/core/availability.py`** answers "how many are free?" It is the most important file. Know it well.
- **`pegwell/core/reservations.py`** makes, approves, declines, cancels and extends requests.
- **`pegwell/core/ledger.py`** hands out, checks in and undoes.
- **`pegwell/core/dashboard.py`** works out every number on both dashboards.
- **`pegwell/core/decisions.py`** records approvals and takes them back for Undo.
- **`pegwell/web/auth.py`** signs people in and creates borrower accounts.
- **`pegwell/web/wanted.py`** remembers what a visitor picked until they sign in.
- **`pegwell/core/planner.py`** turns "120 people, outdoors" into a list, using `data/rules.csv`.
- **`pegwell/core/search.py`** finds items despite typing mistakes, and ranks substitutes.
- **`pegwell/web/chat.py`** is the chat in the corner. It tries one small reader after another until one has an answer. `core/facts.py` knows about items and days, and `core/passages.py` reads the site's own pages.
- **`pegwell/core/answers.py`** ranks the answers in `data/answers.csv`. `web/help.py` adds items, pages and actions.
- **`pegwell/core/loanbook.py`**, **`repairs.py`**, **`popularity.py`** and **`impact.py`** are the steward's lists, repairs and counts.
- **`pegwell/web/scan.py`** answers a scanned label, and **`tour.py`** holds the tour's three stops.
- **`pegwell/core/board.py`** decides what each peg and tag says.
- **`pegwell/security.py`** holds form tokens, headers, the role check, and the limits on sign-in and sign-up.
- **`pegwell/live.py`** tells open pages that something changed.
- **`pegwell/static/js/board.js`** runs the board in the browser. `ruler.js` (the day strip), `pegs.js` and `motion.js` each do one part.
- **`pegwell/static/js/item.js`**, **`plan.js`** and **`dial.js`** run the item page and the planner.
- **`pegwell/static/js/dashboard.js`** runs both dashboards. `morph.js` changes only the parts of the page that are different.
- **`pegwell/static/js/search.js`**, **`calendar.js`**, **`days.js`** and **`tour.js`** run the search box, the 60-day calendar, the dashboard's strip and the tour.
- **`pegwell/static/js/gate.js`** is the small "Sign in to use your tray" window.
- **`pegwell/static/js/rings.js`** draws the landing page's rings.
- **`pegwell/static/js/display.js`** runs the dark mode button, and the larger text and less motion switches.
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

## Signing in, the remembered item and the dashboards

**Signing in.** The server looks up the email and compares scrypt hashes. It then throws the old session away and starts a new one that holds only the person's number, signed so it cannot be edited. Every route has an `@access` line that names who may use it: public, account, borrower or steward.

**Signing up.** The word "borrower" is written in the code in `sign_up_send`. Any role sent with the form is never read, so nobody can make themselves a steward. The only way to make one is `python run.py --add-steward` on the computer itself. If you name a group that already exists, you are only `asked`. You see your own requests until a steward confirms you, because otherwise anyone could type "Riverside Choir" and read the choir's loans.

**The remembered item.** A visitor presses "Add to tray."

1. `gate.js` sends the choice to `/want`, and the server checks it and saves it in the signed session with the time.
2. The window opens. "Keep looking" or Escape makes the server forget the choice.
3. After sign-in or sign-up, `claim()` in `web/wanted.py` runs. Older than 30 minutes: forgotten. Otherwise it counts the stock again, because someone else may have booked it.
4. It adds what is left, says how many, and returns to the same page. The return address must be on our own site.

With JavaScript off, the same button goes to the sign-in page, which shows the same message.

**The numbers.** Nothing on a dashboard is stored. `core/dashboard.py` counts from the database each time. Today's loans come from the ledger. Past days use the dates items really left and came back, and later days use the dates of approved loans. A test works out each number again with a different query and compares them.

**Live changes.** A dashboard listens to `/events?about=loans`. The server works out who may hear: stewards hear about every loan, and a borrower only about their group's. The message carries no details. It only says "look again," and the page asks for its own data, which goes through the same permission checks.

**Undo for approvals.** The `decisions` table works like the ledger. Undo adds a second row that points at the first, and the request is waiting again.

**The rings.** The item's drawing becomes a grid of points. Each point knows its distance from the drawing. A line through all the points at one distance is one ring, and there are 17. Searching for a new item blends one grid of distances into the next, so the lines flow.

## How Search and help ranks an answer

There is no AI in it. Every answer is a row in `data/answers.csv`, written beforehand, and is shown word for word. The ranking is called **BM25**. It is the classic way search engines order pages.

For each word you type, a row earns points:

1. **Does the row hold the word, and how often?** The second time helps less than the first. A word counts 3 in the row's question, 2 in its extra words and 1 in its answer.
2. **How rare is the word?** A word in one row says more than a word in every row.
3. **How long is the row?** A long row holds many words by luck, so it gets a little less.

**One worked example.** Pretend there are three rows, all the same length, and someone asks "late loan."

| Row | "late" | "loan" |
|---|---|---|
| A, returning late | 3 | 1 |
| B, cancelling a loan | 0 | 3 |
| C, dark mode | 0 | 0 |

*Rarity* is ln(1 + (rows without it + 0.5) / (rows with it + 0.5)). "Late" is in 1 row: ln(1 + 2.5 / 1.5) = **0.98**. "Loan" is in 2: ln(1 + 1.5 / 2.5) = **0.47**.

*Amount* is count x 2.2 / (count + 1.2). A count of 1 gives 1.00. A count of 3 gives 1.57, not 3, because repeating a word helps less and less.

- Row A: 0.98 x 1.57 + 0.47 x 1.00 = **2.01**
- Row B: 0.47 x 1.57 = **0.74**

A wins. B is then dropped altogether: it holds only 0.47 of the 1.45 that was asked for, which is 32%, and an answer needs 55%. That last rule is why "What is the capital of France?" gets "I could not find that." The same example is a test in `tests/core/test_answers.py`.

Small words such as "how" and "the" are ignored. If no row holds a word, the search looks for a typing mistake of it, with the same edit distance as the item search.

## How the popularity line is counted

The line shows how many times an item **really went out** in each month or week.

1. Start from the ledger of movements. Take each item that left on each request, once, on the day it left. 60 chairs for one concert is one loan.
2. Leave out hand-outs that were undone, and requests that were only approved.
3. Drop each loan into its month. The current month is dashed, because it is not finished.
4. The quieter line is the average: all loans that month, divided by the number of kinds of item.

Only stewards see it. The server never sends it to anyone else, so it cannot be found in the page's code. The count on the landing page, "loans shared instead of bought," adds up the same rows.

## How a repair changes what is free

Nothing stores "3 free." It is worked out each time: **owned, minus in repair, minus in use on the busiest day.** So a repair is only one new row that says "1 drink cooler, the spout drips."

We own 3 coolers. 1 goes to repair, so 2 can be lent. A group has 1 on Saturday. Free on Saturday: 3 - 1 - 1 = **1**. The board, the item page, the planner and the tray all ask the same function, so they all say 1 straight away. Finishing the repair closes the row, and it is 2 again.

Two checks: you cannot send more than are in the shed now, because the others are with someone. And if an approved loan would be left short, the page names it and asks once more. It does not refuse, because a broken cooler is broken either way.

## 34 questions judges may ask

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
The dock moves to the bottom, pegs go two across, the day strip swipes, and the dashboards become one column with the most urgent part first. *Show: a phone, or a narrow window.*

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
Over 400 automated tests: the logic, every permission, every page for accessibility, spelling, dead links, and the whole loan ten times in a row in a real browser. *Show: run `pytest tests/core`.*

**25. What would you do next?**
Try it with real groups and a real steward, test with screen reader users, add email reminders before a return date, and test in more browsers. *Show: the limits in `docs/ARCHITECTURE.md`.*

**26. Can someone sign up as a steward?**
No. The sign-up code only ever writes "borrower." A test sends `role=steward` with the form and still gets a borrower. *Show: `sign_up_send` in `web/auth.py`.*

**27. What if someone claims to be in another group?**
They are only asking. Until a steward confirms them, they see their own requests and no names on the board. *Show: "Jordan wants to join Riverside Choir" on the steward's dashboard.*

**28. How do you know the dashboard numbers are right?**
They are counted from the database on every visit, and a test checks each one against a separate query. *Show: `tests/web/test_dashboard.py`.*

**29. What if an item runs out while someone is signing in?**
We count again after sign-in, add what is left, and say which item was short. *Show: `claim` in `web/wanted.py`.*

**30. Is the search box AI?**
No. It ranks answers that were written beforehand, using word counts. It works with no internet, and it can only ever show a row from the file. *Show: `data/answers.csv`, then ask "how do I give it back late."*

**31. What if it does not know?**
It says "I could not find that," and offers the board, the planner and How it works. A wrong answer would be worse than none. *Show: ask it about the weather.*

**32. Can a borrower see how popular an item is?**
No, and not in the page's code either. The server leaves it out. A test asks every address for it as a borrower and as a visitor. *Show: `tests/web/test_desk_loans.py`.*

**33. Can someone check in a loan by scanning the label?**
Only a signed-in steward sees the button. Everyone else gets the item's page. Opening the address never changes anything, because changes need a form with the secret token. *Show: `web/scan.py`.*

**34. Does "loans shared instead of bought" prove money was saved?**
No, and the site says so under "How we count." It counts loans. We do not know which groups would have bought the item. While the demo is loaded it is labeled "Demo data." *Show: `/how-it-works#count`.*

## Practice

Run `--demo --reset` just before you present. Then do this, talking as you go: search for "tent" and watch the rings; tap a few days; turn the planner dial; reserve lanterns as the garden; approve and hand them out as the steward; check in the megaphone on the phone while the laptop shows the board.
