"""The file Vercel starts. It runs by itself, because it sets the time zone for the whole program."""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parents[2]
TRY_IT = """
import re, wsgi
from flask import Flask
assert type(wsgi.app) is Flask
https = {"X-Forwarded-Proto": "https", "X-Forwarded-For": "203.0.113.5"}
person = wsgi.app.test_client()
for path in ("/", "/board", "/plan", "/help", "/chat?q=how+heavy+is+the+canopy", "/static/css/tokens.css", "/static/js/main.js"):
    assert person.get(path, headers=https).status_code == 200, path
assert "event: full" in person.get("/events", headers=https).text
person = wsgi.app.test_client()
page = person.get("/sign-in", headers=https, base_url="https://localhost")
assert "Secure" in page.headers["Set-Cookie"]
token = re.search(r'name="token" value="([^"]+)', page.text)[1]
person.post("/sign-in", headers=https, base_url="https://localhost",
            data={"token": token, "email": "steward@pegwell.example", "password": "hang-it-back"})
assert person.get("/dashboard", headers=https, base_url="https://localhost").status_code == 200
print("works")
"""


def test_it_starts_and_serves_the_demo(tmp_path):
    # Run from another folder, with only a temporary folder to write in.
    ran = subprocess.run([sys.executable, "-c", TRY_IT], cwd=tmp_path, capture_output=True, text=True, timeout=60,
                         env={**os.environ, "PYTHONPATH": str(ROOT), "TMPDIR": str(tmp_path), "PEGWELL_SECRET": "x" * 40})
    assert ran.stdout.strip() == "works", ran.stderr


def test_an_account_number_alone_is_not_enough(choir):
    assert choir.get("/loans").status_code == 200
    with choir.client.session_transaction() as session:
        session["email"] = "somebody-else@example.org"
    assert "/sign-in" in choir.get("/loans").location
