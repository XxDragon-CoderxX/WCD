"""Starts Pegwell.

python run.py --demo --reset     rebuild the demo data and start
python run.py --demo             start with the demo data as you left it
python run.py                    start with real data (needs PEGWELL_SECRET)
python run.py --add-steward      create a steward account for real use
"""
from __future__ import annotations

import argparse
import getpass
import logging
import socket
import time

from waitress import serve

import config
from pegwell import create_app, db, seed
from pegwell.core.errors import Problem
from pegwell.web.accounts import add_account

# Each open live-update stream holds one thread, and streams are capped at 10.
THREADS = 24


def read_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the Pegwell equipment board.")
    parser.add_argument("--demo", action="store_true", help="use invented groups and loans")
    parser.add_argument("--reset", action="store_true", help="rebuild the demo data first")
    parser.add_argument("--host", default="127.0.0.1", help="use 0.0.0.0 to share on your network")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--dev", action="store_true", help="add the /style page")
    parser.add_argument("--add-steward", action="store_true", help="create a steward account")
    args = parser.parse_args()
    if args.reset and not args.demo:
        parser.error("--reset only works with --demo, so it can never erase real records.")
    return args


def prepare_database(demo: bool, reset: bool) -> None:
    """Create the database the first time, or rebuild the demo when asked."""
    path = config.database_path(demo)
    path.parent.mkdir(exist_ok=True)
    if reset:
        for suffix in ("", "-wal", "-shm"):
            path.with_name(path.name + suffix).unlink(missing_ok=True)
    if path.exists():
        conn = db.connect(path)
        db.bring_up_to_date(conn)
        conn.close()
        return
    started = time.perf_counter()
    conn = db.connect(path)
    seed.build(conn, demo)
    conn.close()
    print(f"Database ready in {time.perf_counter() - started:.1f} seconds.")


def network_address() -> str:
    """This computer's address on the local network. Nothing is sent to find it."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.connect(("10.255.255.255", 1))
            return probe.getsockname()[0]
        except OSError:
            return "127.0.0.1"


def print_welcome(args: argparse.Namespace) -> None:
    print(f"\nPegwell is running. Open http://127.0.0.1:{args.port}")
    if args.host == "0.0.0.0":
        print(f"On a phone or tablet on this network: http://{network_address()}:{args.port}")
    if args.demo:
        print(f"\nDemo accounts. The password for each one is: {seed.DEMO_PASSWORD}")
        for row in seed.accounts_to_show():
            print(f"  {row['email']:<26} {row['show']:<22} {row['name']}")
    print("\nPress Control and C to stop.", flush=True)


def ask_for_steward(demo: bool) -> None:
    """The only way to make a steward. No page on the site can do it."""
    conn = db.connect(config.database_path(demo))
    try:
        add_account(conn, name=input("Name: "), email=input("Email: "),
                    organization=input("Organization: "), role="steward",
                    password=getpass.getpass("Password (10 characters or more): "))
    except Problem as problem:
        raise SystemExit(f"Not added. {problem}") from None
    finally:
        conn.close()
    print("Steward added.")


def main() -> None:
    args = read_arguments()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    prepare_database(args.demo, args.reset)
    if args.add_steward:
        ask_for_steward(args.demo)
        return
    app = create_app(config.database_path(args.demo), config.secret_key(args.demo), dev=args.dev)
    print_welcome(args)
    # channel_request_lookahead lets live.py notice when a browser has gone away.
    serve(app, host=args.host, port=args.port, threads=THREADS, channel_request_lookahead=1,
          ident="Pegwell")


if __name__ == "__main__":
    main()
