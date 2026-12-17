# Pegwell

A shared equipment board for local nonprofits. Built for FBLA Website Coding & Development 2026-2027.

## Start it on a Mac

1. Install Python 3.12 or newer from python.org. To check, open Terminal and type `python3 --version`.
2. In Terminal, go to this folder: type `cd ` (with a space), drag the folder onto the window, and press Return.
3. Type these lines one at a time:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python run.py --demo --reset
```

4. Open http://127.0.0.1:8000 in a browser. To stop, press Control and C in Terminal.

## Start it on Windows

1. Install Python 3.12 or newer from python.org. Tick "Add python.exe to PATH" in the installer.
2. Open this folder in File Explorer, click the address bar, type `powershell` and press Enter.
3. Type these lines one at a time:

```powershell
py -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python run.py --demo --reset
```

4. Open http://127.0.0.1:8000. To stop, press Control and C.

The internet is needed only for the `pip install` line. After that, Pegwell never uses it.
The commands below are written for a Mac. On Windows, use `.venv\Scripts\python` in place of `.venv/bin/python`.

## Demo accounts

The password for every account is `hang-it-back`. The first three are printed when the demo starts.

| Email | Who |
|---|---|
| steward@pegwell.example | The steward |
| choir@pegwell.example | Riverside Choir, a borrower with loans |
| new@pegwell.example | Lakeside Tutoring, brand new |
| pantry@pegwell.example | Eastside Food Pantry |
| scouts@pegwell.example | Scout Troop 12 |
| garden@pegwell.example | Maple Street Garden |
| band@pegwell.example | Oak Hill Band Boosters |
| readers@pegwell.example | Northgate Reading Club |
| jordan@pegwell.example | Jordan, waiting to join Riverside Choir |

Anyone can also create a borrower account from the first page.

## Show it on a phone and a laptop together

1. Connect both to the same Wi-Fi.
2. Run `.venv/bin/python run.py --demo --reset --host 0.0.0.0`. If the computer asks to allow connections, say yes.
3. Type the "On a phone or tablet" address it prints into the phone.

School Wi-Fi often stops devices from seeing each other. If the phone cannot connect, use a phone hotspot, or show two browser windows on the laptop.

## All the ways to run it

| Command | What it does |
|---|---|
| `python run.py --demo --reset` | Rebuilds the demo so every date is fresh, then starts |
| `python run.py --demo` | Starts with the demo as you left it |
| `python run.py --demo --dev` | Also turns on the style guide at `/style` |
| `python run.py --add-steward` | Creates a steward account for real use. This is the only way to make one. Add `--demo` for the demo |
| `python run.py` | Runs with real data. Needs a secret key; it tells you how to make one |

Add `--port 8001` if another program is using 8000. `--reset` refuses to run without `--demo`, so it cannot erase real records.

## Put the demo on Vercel

`wsgi.py` is the file Vercel starts. It always runs the demo.

1. Import the GitHub repository at vercel.com/new and leave every build setting as it is.
2. Under Environment Variables add `PEGWELL_SECRET`. Make a value with `python3 -c "import secrets; print(secrets.token_hex(32))"`. Never put it in a file here.
3. Press Deploy.

Changes made on that site do not last. Vercel can run several copies, each with its own demo, and wipes them when they are idle. Live updates check every five seconds there. Use your own computer to present, and never keep real records on Vercel.

## Backup plan: run from a USB drive

Do this at home, on the same kind of computer (Mac or Windows) with the same Python version that you will present on.

1. Copy this whole folder to the drive, but leave out `.venv`. It does not work after being moved.
2. Save the packages onto the drive: `.venv/bin/pip download -r requirements.txt -d wheels`
3. On the other computer, open the folder from the drive and run:

```bash
python3 -m venv .venv
.venv/bin/pip install --no-index --find-links wheels -r requirements.txt
.venv/bin/python run.py --demo --reset
```

This needs no internet. If the drive does not allow creating `.venv`, copy the folder to the desktop first. Practice it once before the event.

## Tests

```bash
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/playwright install chromium
.venv/bin/python -m pytest
```

More in `docs/TESTING.md`. How the code fits together: `docs/ARCHITECTURE.md`. Preparing for judges: `docs/STUDY_GUIDE.md`.
