# Pegwell: working notes for Claude Code

The full specification is `docs/SPEC.md`. Read it and `docs/PROGRESS.md` before changing anything.

## How to work (spec section 1)

1. Build everything, start to finish. No stubs, placeholders or files left for the owner.
2. Decide, don't ask. Note choices in `docs/DECISIONS.md`.
3. Keep `docs/PROGRESS.md` current. On "continue," read it and the spec, then pick up there.
4. Look at your work: Playwright at 390x844, 820x1180 and 1440x900. Fix what is wrong.
5. Write tests alongside the code. Run the full suite at the end of every phase. Never weaken or skip a test.
6. Never invent facts. Figures and sources come only from `data/sources.csv`.
7. Credit AI honestly in `docs/AI_USE.md` and on the Credits page. Never call the code hand-written by the owner.
8. Make it explainable. Clear code over clever code.
9. Commit small, with clear messages. Never commit secrets.

## Rules that cannot be broken (spec section 2)

- Coded from scratch. No templates, themes, UI kits, CSS or front-end frameworks, icon packs or site builders.
- Languages stay separate: HTML in `views/`, CSS in `.css`, JavaScript in `.js`, SQL in `.sql`, Python in `.py`.
  No `<style>` or `<script>` with content, no `style=""`, no `onclick=""`, no SQL strings in Python.
- Works with no internet once installed. No outside request of any kind.
- Packages: Flask, Waitress, Segno. Development only: pytest, Playwright, axe-core. Nothing else.
  Record every package in `docs/CREDITS.md`.
- Accessible to WCAG 2.2 AA. Part of "done," never a later step.
- Zero console errors, unhandled exceptions, dead links or placeholder text.
- The Flask page folder is `views`, set with `template_folder="views"`.

## Commands

- Run the demo: `python run.py --demo --reset`
- Development mode (adds `/style`): `python run.py --demo --dev`
- All tests: `.venv/bin/python -m pytest`
- Only the fast tests: `.venv/bin/python -m pytest tests/core tests/web`
