# Progress

Last updated December 16, 2026.

| Phase | State |
|---|---|
| 1 Foundation | Done |
| 2 Logic | Done |
| 3 The board | Done |
| 4 Borrow and return | Done |
| 5 Plan and prove | Done |
| 6 Test and freeze | Done |
| 7 Extras | Done: waitlist, item editing, labels, import, insights |
| Glass redesign | Done on the `glass-redesign` branch: every page, page transitions, contrast measured from pictures |
| Dark mode, instant display switches, Home overview | Done on the `dark-mode-and-home` branch |
| Landing page, dashboards, accounts | **Started** on the `dashboards-and-accounts` branch. See below |

## In progress: `pegwell-home-dashboards-prompt.md`

Done: the spec; tables and queries (`membership`, `decisions`, the `borrowers` view, `upgrade.sql`, `queries/dashboard.sql`); core logic (`core/decisions.py`, `core/dashboard.py`, loans shared by confirmed group members, other names for items such as "tent" in `core/search.py`). None of it shows on a page yet.

Next, in order:

1. Routes: `/dashboard` (and `/desk` to it), `/signup`, `/want` for the remembered item (30 minutes in the session), visitors refused on every tray route, Undo for decisions, JSON answers for the work list, `/events?about=loans`, sign-up limit, `img-src 'self' data:`.
2. Demo data: Lakeside Tutoring (brand new) and Jordan, who asks to join Riverside Choir. Print three accounts.
3. Pages, CSS and scripts: landing page with the rings, dock and account menu, sign-in dialog, both dashboards, greeting. `views/pages/desk.html` goes away.
4. Tests for all nine points in section 9 of the brief, tests for `upgrade.sql` and the new core files, then the older tests that the brief changes.
5. `STUDY_GUIDE.md`, `AI_USE.md`, `DECISIONS.md`, `ARCHITECTURE.md`, `TESTING.md`, and screenshots.

## Next, for a person

- Open all five sources and mark them verified in `data/sources.csv`. See `docs/SOURCES.md`.
- Try the site in Safari, and on a real phone.
- Practice the USB backup once.

## Known problems

None open. Limits are listed in `docs/ARCHITECTURE.md` and `docs/TESTING.md`.
