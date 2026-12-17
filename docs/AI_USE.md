# How AI was used

**The code in this project was written by Claude Code** (model: Claude Opus 5.5), an AI tool made by Anthropic, from the student's written direction.

| Date | Asked for | What the AI did | What the student did |
|---|---|---|---|
| December 16, 2026 | The whole site described in `docs/SPEC.md` | Wrote all Python, SQL, HTML, CSS, JavaScript, item drawings, tests and documents. Chose the details listed in `docs/DECISIONS.md`. Looked up the web addresses, author and title for the sources. | Supplied the specification, including the idea, design system, rules, required test values and source claims |
| December 16, 2026 | The glass redesign in `pegwell-glass-redesign-prompt.md`, matching `pegwell-glass-preview.html` | Rewrote all CSS and pages and most of the JavaScript, added the dial and page transitions, and left the Python, SQL and data alone. Rewrote the tests that described the old look and added new ones; both are listed in `docs/TESTING.md`. Picked and fixed the ten weakest things in `docs/DECISIONS.md`. | Supplied the redesign brief and the preview page |
| December 16, 2026 | Dark mode in place of the contrast setting, with an animation; display choices that work at once; a Home button that opens an overview | Wrote the dark colors, the spreading animation, the switches, the Home tab, the overview and its counts, and their tests. | Asked for the three changes |
| December 16, 2026 | The landing page, borrower sign-up, the item remembered through sign-in, and the steward and borrower dashboards in `pegwell-home-dashboards-prompt.md`, matching `pegwell-home-preview.html` | Wrote the new Python, SQL, pages, CSS and JavaScript, including the ring drawing, the tables for decisions and group membership, live updates for each group, the demo accounts, and the tests. Rewrote the older tests that the new rules changed; `docs/TESTING.md` lists them. Chose decisions 35 to 46 in `docs/DECISIONS.md`. | Supplied the brief and the preview page |
| December 17, 2026 | The eleven features in `pegwell-tools-and-tour-prompt.md`: corners, card links, the 60-day strip, repairs, popularity, scanning, calendar reserving, search and help, the impact counter, the quick tour and more demo loans | Wrote the Python, SQL, pages, CSS, JavaScript and tests. Wrote the 39 answers in `data/answers.csv` from what the site does, and the ranking that finds them. Invented the extra demo loans. Chose decisions 47 to 62 in `docs/DECISIONS.md`. The search box uses no AI. | Supplied the brief |
| December 17, 2026 | A small chatbot in the bottom right corner that needs no connection and takes its answers from the website | Wrote the Python, page, CSS, JavaScript and tests, one more row in `data/answers.csv`, and decisions 63 to 67. The chat itself uses no AI. | Asked for the chat, where it sits and where its answers come from |

As of December 17, 2026, the student has not edited the code. Each later change should get its own row, saying who made it and what it was.

## Suggested citation (MLA)

Claude Code, model Claude Opus 5.5. Anthropic, 16 Dec. 2026, claude.com/claude-code.

Check the current FBLA guidelines for the wording they require.
