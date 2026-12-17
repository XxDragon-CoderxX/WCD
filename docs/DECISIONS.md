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

## Landing page, accounts and dashboards

35. **Undo for approvals has its own table.** Movements record items, and an approval moves nothing. `decisions` follows the same rule: add a reversing row, never delete.
36. **Typing an existing group's name counts as asking to join,** the same as picking it, even with different capitals or extra spaces. Otherwise typing would be a way around the steward.
37. **Until confirmed, a person is greeted by their own name** and sees no borrower names on the board. They may still send requests, marked "Not confirmed" for the steward.
38. **A taken email and a badly typed one get the same message,** "Check your details or sign in." Nobody can use the form to learn who has an account, except by trying to finish a sign-up, which is limited to eight in ten minutes.
39. **The People page makes only borrowers now.** The brief says stewards come only from the command line.
40. **Stewards have no tray anywhere.** The item page points them to their dashboard.
41. **"Your next request" shows the soonest one coming up.** A request for May stays out of the way of one for this Friday.
42. **"Check in" opens a short form** for how many and "Good to lend again?" "Hand out" is one press, with "Change amounts" beside it.
43. **The landing board opens on Saturday,** to match its link and the search answers.
44. **Larger text and Less motion moved to the bottom of every page,** because the dock now has only dark mode and the account.
45. **New messages are a small button on the dashboard,** so they do not push the day's work down.
46. **Jordan and Lakeside Tutoring joined the invented demo data,** to show someone asking to join and a brand new account.

## Tools and tour

47. **"Loans out" counts items, and work to do counts requests.** One group picks everything up at once, so "Going out 2" means two groups. The Loans page counts the same way as the card that leads to it.
48. **The 60-day strip has its own scroll bar,** made from a slider, because phones and some computers hide the browser's. With JavaScript off the browser's own bar is there.
49. **Less motion is the last style layer.** A class rule had beaten it once. Now nothing can.
50. **An undone repair stays in the records,** closed at the second it was opened. Lists leave it out.
51. **The address of a scanned label adds `?scanned=yes` for everyone who is not a steward.** That is how the item page knows to show the small "Steward?" link, and only then.
52. **On the scan page one button is yellow.** If an item is out and also due to leave today, Check in comes first.
53. **The reserve bar says the dates cannot be used, instead of hiding,** when someone stretches past 30 days.
54. **Search and help is also a link in the footer and a page,** `/help`, which lists every question. That is what people see with JavaScript off.
55. **Typing mistakes are only looked for when no answer holds the word,** and a four-letter guess is never enough alone. "Play" is one letter from "plan."
56. **An answer must hold at least 55% of what was asked,** counted by how rare the words are. The number was chosen by trying about fifty real and unrelated questions.
57. **There is no password reset, and the answer says so.** Pegwell sends no email. A new account and a steward's yes is the honest way back in.
58. **On small phones and with larger text the dock uses a second row when it must.** Search was one button too many for the narrowest screens.
59. **Stewards get their work list as the tour's third stop,** because they have no tray.
60. **The tour runs from the address** (`?tour=2`), so it works with JavaScript off. Scripts add the light. Starting it counts as an answer, so it is never offered again.
61. **The tour's offer sits in the page on phones and floats in a corner on larger screens.** Floating, it covered "Create a borrower account" on a phone.
62. **Forty finished loans and six future ones joined the demo.** A test adds them up day by day to show the shed was never overbooked, and another holds today's work in the same order.

### The five weakest things after using the new tools as each person

1. "How do I borrow a tent" answered the question but did not show the canopy. Questions now show the thing they name.
2. Some answers came alone. The two related ones are now found from the best answer's own words.
3. When no day was free, the suggested days broke across two lines on a phone. They are shorter now.
4. Nothing on the screen mentioned the keyboard shortcut. The search box now names its keys, except on phones and tablets.
5. After the first tap on the calendar, nothing said what a second tap does. The bar now says it.

### The chat in the corner

63. **The chat has no AI, no packages and no connection.** It tries a list of small readers in order: the shed's records for items, days and loans, then the written answers, then the text of the site's own pages. If none fits, it says so.
64. **A message may be about the last thing named.** "How heavy is the canopy?" then "Is it free on Saturday?" works. The page sends the item's name back with each question, and the server keeps nothing.
65. **The conversation lives in the browser tab only** and is thrown away when a different person signs in, because it may hold a group's loans.
66. **The button sits above the dock on phones** and hides while the reserve bar or a tour card needs the corner. The tour's offer now sits in the page on upright tablets too.
67. **It does not mention address, hours or phone number, because the site has none.** It says that instead of guessing.

### The demo on Vercel

68. **`wsgi.py` starts a demo that does not last,** because Vercel's disk is temporary. Real use needs one computer that keeps its disk, as `run.py` expects.
69. **No live streams there.** Each one would hold a function open. Pages already knew how to check every five seconds, so they do that.
70. **A session holds the email as well as the account number.** Two copies of the demo can give the same number to different people, and neither may become the other.

### More demo history

71. **Thirty-four more finished loans, so every item has both of its graphs.** They are invented, like the rest of the demo. The rule that fewer than three loans is not enough to show a pattern stays, because a real shed starts empty.
