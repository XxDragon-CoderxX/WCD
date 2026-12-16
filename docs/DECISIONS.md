# Decisions

Choices made where the spec left room, newest phase last.

1. **Returned units are free at once.** Cleaning days are planned into bookings, but when a steward checks a unit in as good, it is ready. A late loan keeps its cleaning days after today.
2. **A day shows what can be promised.** Pegs, list and item pages all use `free_units`, so the board never shows a unit you could not reserve.
3. **Never picked up.** An approved or waiting request holds stock through its return date, then stops. Only loans that are out can be late.
4. **How two requests can compete.** Waiting requests hold stock, so the second of two is normally refused. They compete when stock shrinks afterward. In the demo, a drink cooler goes to repair.
5. **Approving ignores other waiting requests.** The steward is choosing between them.
6. **More time is given at once** when no later booking needs the units. The steward is told.
7. **"Reserve 7 items" counts kinds of item,** not units.
8. **No public sign-up.** A steward adds people on the Desk. The first steward comes from `run.py --add-steward`.
9. **The tray lives in the signed session cookie,** so it works before sign-in and without JavaScript. All items in it share one pair of dates.
10. **Extra tables:** `meta`, `waitlist`, `wishes` and `form_keys`. `form_keys` is what stops a double tap.
11. **Extra core files:** `stock`, `board`, `catalog`, `notices`, `words` and `errors`, to keep each file about one thing.
12. **The demo has its own database file,** so `--reset` can never touch real records.
13. **Forms with mistakes answer with status 200.** Browsers write other codes to the console as errors, and the spec asks for none.
14. **Peg holes are a small SVG tile,** because a CSS dot pattern needs a gradient, which the spec rules out.
15. **The home planner assumes a seated meal next Saturday,** and says so.
16. **Undo shows for 10 seconds;** the server allows 5 more for slow networks.
17. **Style rule "one class per rule"** allows one class plus the child it contains, where a separate class would repeat itself. A test enforces this.
18. **Item sizes, weights and notes are demo values,** like the groups. House rules are our own judgment and are labeled.
19. **Search words under 4 letters need exact spelling in search;** 4 to 6 letters allow one mistake, longer words two.
20. **Port 8000,** because macOS uses 5000.
