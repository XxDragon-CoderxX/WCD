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
14. **Peg holes were a small SVG tile.** Since the glass redesign they are a CSS gradient.
15. **The home planner assumes a seated meal next Saturday,** and says so.
16. **Undo shows for 10 seconds;** the server allows 5 more for slow networks.
17. **Style rule "one class per rule"** allows one class plus the child it contains, where a separate class would repeat itself. A test enforces this.
18. **Item sizes, weights and notes are demo values,** like the groups. House rules are our own judgment and are labeled.
19. **Search words under 4 letters need exact spelling in search;** 4 to 6 letters allow one mistake, longer words two.
20. **Port 8000,** because macOS uses 5000.

## Glass redesign

21. **The day strip is still a native slider** under the tappable days, so mouse, touch and every arrow key work without extra code.
22. **The dial number is a real field.** It works without JavaScript, and typing allows up to 2,000 people. The ring covers 10 to 200.
23. **The dock's tray count is kinds of item,** like "Reserve 7 items." The preview counted units.
24. **Links open the board on the next Saturday.** A bare `/board` still opens today, because the server was not to change.
25. **The planner form lists the kinds of event itself,** because the result page is not given them. A test compares it with the database.
26. **Yellow is the one main action.** Approve, Hand out and Check in repeat on a screen, so they are white.
27. **Messages are solid white paper,** not glass, so a screen never has more than four blurred panes.
28. **Approve has no Undo.** The server can undo a hand-out or a check-in only, and the redesign was not to change it. A steward can decline or cancel instead.
29. **Without JavaScript, pages change with no movement,** because no script could stop it early.

## The ten weakest things, and the fixes

Found by using the finished redesign as a first-time visitor.

1. A quick second tap on the dock was lost while a page was changing. The tap now goes through.
2. The new-message badge covered the word "Menu" on a phone. It moved up.
3. With larger text, the 14 day bars ran off a phone. They now take two rows.
4. Links to one part of the Desk did nothing if the Desk was already open. They now switch tabs.
5. After adding to the tray there was no clear next step. "Go to your tray" now appears, and the button turns white.
6. A late loan had an empty grey ring. It is now full and red.
7. Two Desk pages were hidden off the side of a phone. The Desk menu now wraps.
8. On a phone, the planner list was out of sight below the dial. "Go to your list" jumps to it.
9. Dates in the 60 day list wrapped unevenly. Day and number now have their own lines.
10. Text straight on the brightest part of the scene was slightly too faint. The lights are dimmer.

## Dark mode, instant display choices and Home

30. **Dark mode took the place of "Higher contrast."** It has solid panes and clear edges, and a test holds its text to 7 to 1, above the 4.5 needed. A device set to more contrast still gets the solid green look by itself.
31. **Paper tags and labels stay white in dark mode.** They are paper, and the red late tag must stand out.
32. **The display cookie can be read by scripts.** That is what lets a choice work at once with no request to the server. It holds only the three choices. The sign-in cookie is still closed to scripts. It has a new name, `look`, because a script cannot replace the older closed cookie.
33. **A Save button appears only when JavaScript is off,** because nothing else could send the choice.
34. **On a phone the dock says "Plan,"** so five places fit on one line. Screen readers still hear "Plan an event."
