"""Live updates: tells every open page when something on the board has changed.

Each open page holds one Server-Sent Events stream. A broadcast carries only item
numbers and a version, never names. The page then asks for the pegs it needs.
"""
from __future__ import annotations

import json
import queue
import threading
import time
from collections.abc import Callable, Iterable, Iterator

MOST_STREAMS = 10
HEARTBEAT_SECONDS = 15
LOOK_SECONDS = 1


class Broadcaster:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._listeners: set[queue.Queue[str]] = set()
        # Starting from the clock means the number still goes up after a restart.
        self.version = int(time.time())

    def broadcast(self, item_ids: Iterable[int]) -> None:
        """Call this only after the change has been saved."""
        with self._lock:
            self.version += 1
            message = json.dumps({"items": sorted(set(item_ids)), "version": self.version})
            for listener in self._listeners:
                listener.put(message)

    def stream(self, has_left: Callable[[], bool]) -> Iterator[str]:
        """The text sent down one connection, until the browser leaves."""
        listener: queue.Queue[str] = queue.Queue()
        with self._lock:
            is_full = len(self._listeners) >= MOST_STREAMS
            if not is_full:
                self._listeners.add(listener)
        if is_full:
            # The page hears this and checks the version every few seconds instead.
            yield "event: full\ndata: {}\n\n"
            return
        try:
            yield f"event: hello\ndata: {json.dumps({'version': self.version})}\n\n"
            yield from self._messages(listener, has_left)
        finally:
            with self._lock:
                self._listeners.discard(listener)

    @staticmethod
    def _messages(listener: queue.Queue[str], has_left: Callable[[], bool]) -> Iterator[str]:
        last_sent = time.monotonic()
        while not has_left():
            try:
                yield f"data: {listener.get(timeout=LOOK_SECONDS)}\n\n"
                last_sent = time.monotonic()
            except queue.Empty:
                if time.monotonic() - last_sent >= HEARTBEAT_SECONDS:
                    yield ": still here\n\n"
                    last_sent = time.monotonic()

    @property
    def open_streams(self) -> int:
        return len(self._listeners)
