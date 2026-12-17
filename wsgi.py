"""Starts Pegwell on Vercel, which looks for `app` in this file. On your own computer, use run.py.

This is always the demo. Vercel's disk is wiped often and is not shared between its copies of the site,
so changes made there come and go. Never keep a real shed's records there.
"""
from __future__ import annotations

import logging
import os
import tempfile
import time
from pathlib import Path

from werkzeug.middleware.proxy_fix import ProxyFix

import config
from pegwell import create_app, db, seed

# US Eastern time, written out so it needs no time zone files. Vercel's own clock is five hours ahead.
EASTERN = "EST5EDT,M3.2.0,M11.1.0"


def build_demo() -> Path:
    """Fresh demo data in the one folder that can be written to."""
    path = Path(tempfile.mkdtemp(prefix="pegwell-")) / "demo.db"
    conn = db.connect(path)
    seed.build(conn, demo=True)
    conn.close()
    return path


if hasattr(time, "tzset"):
    os.environ["TZ"] = EASTERN
    time.tzset()
if not os.environ.get("PEGWELL_SECRET"):
    logging.getLogger("pegwell").warning("PEGWELL_SECRET is not set, so people will be signed out often.")

app = create_app(build_demo(), config.secret_key(demo=True))
# A stream would keep a paid function running for every open page. Pages check every five seconds instead.
app.config["LIVE"].most_streams = 0
# Vercel stands in front and says who is asking, and that the page came over HTTPS.
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
