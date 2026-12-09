from datetime import datetime
from threading import RLock
from zoneinfo import ZoneInfo

FRIENDS = ("Hima", "Mouni", "M K")
DECISIONS = ("Joining", "Sitting out")


class DinnerStore:
    def __init__(self, timezone: ZoneInfo, clock=None):
        self._timezone = timezone
        self._clock = clock or (lambda: datetime.now(self._timezone))
        self._lock = RLock()
        self._day = None
        self._responses = {}

    def _rollover(self):
        day = self._clock().astimezone(self._timezone).date()
        if day != self._day:
            self._responses.clear()
            self._day = day
        return day

    def snapshot(self):
        with self._lock:
            day = self._rollover()
            return day, list(reversed(list(self._responses.items())))

    def save(self, name, decision):
        if name not in FRIENDS or decision not in DECISIONS:
            raise ValueError("Choose a friend and a dinner response.")
        with self._lock:
            self._rollover()
            self._responses.pop(name, None)
            self._responses[name] = decision

    def clear(self):
        with self._lock:
            self._rollover()
            self._responses.clear()
