# Pegwell: landing page, two dashboards, and accounts

The site looks great. Keep its look, board, planner, page transitions and dark mode. Add what is below.

**The visual target is `pegwell-home-preview.html`.** Open it in a browser first and use it. The "Preview as" control in the corner switches between Visitor, Borrower and Steward; it is for the preview only and must not appear on the real site. Search for "tent" on the landing page, try to add an item while signed out, create an account, approve a request, check an item in, press Undo, and turn on dark mode. Match its look and behavior at 390, 820 and 1440 wide. It is one file with sample data, so rebuild its ideas with our real database and separate files. Do not paste it in whole or copy its inline styles.

Rules from `docs/SPEC.md` still hold: from scratch, no frameworks, separate languages, offline, WCAG 2.2 AA. Update `docs/SPEC.md` first so it matches this file. Use the frontend-design skill, and use Playwright to look at screenshots after every change.

## 1. Who sees what

| Person | `/` shows | First item in the dock | Rest of the dock |
|---|---|---|---|
| Visitor | Landing page | Home | The board, Plan an event, dark mode, Sign in |
| Borrower | Goes to `/dashboard` | **Dashboard** | The board, Plan an event, Tray, dark mode, account |
| Steward | Goes to `/dashboard` | **Dashboard** | The board, Plan an event, dark mode, account |

- The word "Home" never shows while signed in. On phones the label is "Dash," with "Dashboard" as its accessible name.
- The steward dashboard replaces the Desk page. Send `/desk` to `/dashboard`.
- Keep `/loans` for a borrower's full history, linked from their dashboard as "See all loans."
- The account button shows initials and opens a menu with name, role, group and Sign out. Signing out clears the tray and returns to the landing page.

## 2. Landing page (signed out)

**First screen.** Left: a very large headline on three lines, "Borrow it. / Use it. / Hang it back." Then the one-sentence description, a round search bar ("What do you need?"), a yellow "Create a borrower account" button, an outlined "Sign in" button, and a link at the bottom, "See what is free on Saturday," that scrolls down. Stay with our green, amber and coral.

**The ring artwork, right side.** Glowing contour lines that start from the outline of one of our items and echo outward. This is our painted-outline idea, so it must be built from our own drawings, not from stock shapes.

- For each item, measure every point's distance to the drawing, then draw a line at each even distance. The preview shows one working way, on a `<canvas>`.
- Typing in the search changes the item, and the rings flow from one shape to the next in 0.8 seconds. The answer appears under the bar: "Canopy: 4 of 6 free on Saturday."
- The rings lean slightly with the pointer. Nothing moves by itself. With less motion, shapes change at once.
- If the drawings are loaded as data images, add only `img-src 'self' data:` to the content policy.

**Below it.** The live board with its day strip, then the rest of the current home page as it is now. Visitors never see who borrowed something. Tags say "Out, back Monday."

## 3. Greeting, on both dashboards

A large heading: "Good morning," "Good afternoon" or "Good evening," then a name. Borrowers are greeted by group ("Good morning, Riverside Choir"). Stewards are greeted by first name. Morning is before noon and evening starts at 5 PM, using the visitor's own device time, with "Hello" as the version without JavaScript. Under it, one sentence says what matters now: "3 requests are waiting for you, and 1 return is late."

## 4. Steward dashboard

| Panel | Shows | Where the numbers come from |
|---|---|---|
| Loans out today (coral to plum) | Big count, a 14-day line with today marked, then groups, units and late | Active request lines |
| Where everything is | Ring chart: all here, some out, all out, with counts beside it | Availability today |
| Handed out, Checked in | "1 of 3" with a filling bar each | Today's pickups and returns |
| Work list, the largest panel | Tabs with live counts: Waiting for you, Going out, Coming back. Late ones first with a red label | Requests and movements |
| Loans this week | Seven bars. Tap one to see that day's count and its pickups and returns | Bookings by day |

- Approve, Decline, Hand out and Check in work right in the list. The row slides away, counts and bars update, and a message offers **Undo** for 10 seconds. Undo adds a reversing movement and never deletes.
- Decline asks for a short reason. Check in asks how many came back and "Good to lend again?"
- Every number is computed from the database. If a number cannot be computed, leave the panel out.

## 5. Borrower dashboard

| Panel | Shows |
|---|---|
| Bring back next (coral to plum) | A countdown ring, the day, the items, and "Ask for more time" |
| What you have | Each item with days left and a small ring. Late items are red and come first |
| Your next request | Four steps: Sent, Approved, Picked up, Hung back, with the current one marked. Moves live when the steward acts |
| Next event | Minus and plus for the number of people, then "Plan for this many," which opens the planner already set |
| Borrow again | Four items this group has borrowed before, with how many are free next Saturday |

A new account gets a friendly first version: "Your first loan" with three steps, and popular items in place of "Borrow again." Borrowers only ever see their own group's loans.

## 6. Signed out and adding to the tray

- "Add to tray" and the planner's reserve button stay visible. Pressing either while signed out opens a small window: the item's drawing, "Sign in to use your tray," then Sign in, Create a borrower account, and Keep looking.
- **Remember what they wanted.** After signing in or creating an account, add it to the tray, return them to the page they were on, and say "2 added to your tray." Check stock again first. If less is free now, add what is left and say so.
- Keep the saved item in the server session for 30 minutes, and forget it if they press Keep looking or Escape.
- **The server enforces this, not just the button.** Every tray and request route refuses visitors. With JavaScript off, the same button goes to the sign-in page with the same message.
- After signing in, only send people to pages on our own site.

## 7. Accounts

- `/signup` is for borrowers only: name, group (pick one or add a new one), email, password of at least 10 characters with a show button.
- **The server always sets the role to borrower** and ignores any role sent with the form. The page says plainly, "Steward accounts are set up by your equipment library." Stewards are created only with a command: `python run.py --add-steward`.
- Anyone can type an existing group's name, so a person who joins an existing group sees only their own requests until a steward confirms them. Show these in the steward's work list as "Jordan wants to join Riverside Choir," with Confirm and Decline.
- Reuse the spec's password hashing, form tokens and sign-in limits, and limit sign-ups too. If an email is taken, do not confirm it on screen; show the same "Check your details or sign in" message.
- Demo mode prints one steward and two borrower accounts, one with loans and one brand new.

## 8. Look and behavior

- The large panels are glass. Small panels use the solid version, `rgba(9,36,30,.80)` with no blur, so the page stays smooth.
- The coral panel runs `#B4432B` to `#8C2C57` with white text, and appears once per dashboard. In dark mode it becomes a black panel with a yellow border and a yellow number.
- On arrival, once: numbers count up, the line draws, the ring fills, bars grow. Then everything stays still until touched.
- Dashboards update live through `/events`. A borrower receives only their own group's changes.
- Page transitions work between the landing page, sign-in and dashboards. Both looks work on every new page.
- Phone: one column, most urgent panel first. Tablet: two columns with no gaps.

## 9. Done when

Tests prove all of these, with no console errors, at all three sizes and in both looks:

1. Signed out: no tray, no borrower names in the page source, and every tray route refuses.
2. Add while signed out, sign in, and the item is in the tray on the same page. The same for the planner, and for a new account.
3. A sign-up that also sends `role=steward` still creates a borrower.
4. The dock says Home when signed out and Dashboard when signed in.
5. The greeting is right at 8 AM, 2 PM and 8 PM, for both roles.
6. A steward approves on a laptop, and the borrower's phone moves to "Approved" within a second. Undo reverses it.
7. One borrower cannot see another group's loans by any route.
8. Every dashboard number matches a separate query.
9. The accessibility scan is clean, charts have text versions, and the small window traps focus, closes with Escape and returns focus.

Do it all without stopping to ask. Update `docs/STUDY_GUIDE.md` with how sign-in, the remembered item and the dashboards work, log this in `docs/AI_USE.md`, and finish with screenshots of every new page.
