import base64
import hashlib
import hmac
import secrets
import threading
import time

from dinner_store import FRIENDS

ROWS = {"Hima": 2, "Mouni": 3, "M K": 4}
MAX_FAILURES = 5
LOCK_SECONDS = 900


class PinAuth:
    def __init__(self, worksheet, invitations, clock=time.monotonic):
        if set(invitations) != set(FRIENDS) or any(
            not isinstance(code, str) or len(code) < 20 for code in invitations.values()
        ) or len(set(invitations.values())) != len(FRIENDS):
            raise ValueError("Configure three different invitation codes of at least 20 characters.")
        self._sheet = worksheet
        self._invitations = invitations
        self._clock = clock
        self._lock = threading.RLock()
        self._failures = {}

    def _records(self):
        rows = self._sheet.get("A1:C4")
        if not rows or rows[0] != ["name", "salt", "pin_hash"]:
            raise ValueError("PIN sheet must have the headers name, salt, pin_hash in A1:C1.")
        records = {}
        for index, name in enumerate(FRIENDS, start=1):
            row = rows[index] if len(rows) > index else []
            if not row or row[0] != name or len(row) > 3:
                raise ValueError("PIN sheet must list Hima, Mouni and M K in rows 2–4.")
            salt = row[1] if len(row) > 1 else ""
            pin_hash = row[2] if len(row) > 2 else ""
            if bool(salt) != bool(pin_hash):
                raise ValueError("A PIN record is incomplete. Contact the app owner.")
            records[name] = (salt, pin_hash)
        return records

    def registered(self):
        with self._lock:
            return {name: bool(salt) for name, (salt, _) in self._records().items()}

    def verify_or_create(self, name, pin, invitation, confirmation=None):
        if name not in FRIENDS:
            raise ValueError("Choose a friend.")
        with self._lock:
            failures, locked_until = self._failures.get(name, (0, 0))
            now = self._clock()
            if now < locked_until:
                raise ValueError("Too many attempts. Try again in 15 minutes.")
            if locked_until:
                failures = 0
                self._failures.pop(name, None)

            if not isinstance(pin, str) or len(pin) != 4 or not pin.isascii() or not pin.isdigit():
                raise ValueError("Your PIN must be exactly 4 digits.")
            salt, saved_hash = self._records()[name]
            if not salt:
                if confirmation != pin:
                    raise ValueError("Your PINs do not match.")
                if not isinstance(invitation, str) or len(invitation) > 256 or not hmac.compare_digest(
                    self._invitations[name].encode("utf-8"), invitation.encode("utf-8")
                ):
                    self._reject(name, failures, now)
                salt = base64.b64encode(secrets.token_bytes(16)).decode("ascii")
                saved_hash = self._hash(pin, salt)
                row = ROWS[name]
                self._sheet.update(
                    range_name=f"B{row}:C{row}",
                    values=[[salt, saved_hash]],
                    value_input_option="RAW",
                )
            elif not hmac.compare_digest(self._hash(pin, salt), saved_hash):
                self._reject(name, failures, now)
            self._failures.pop(name, None)

    def _reject(self, name, failures, now):
        failures += 1
        self._failures[name] = (failures, now + LOCK_SECONDS if failures >= MAX_FAILURES else 0)
        raise ValueError("Incorrect PIN or invitation code.")

    @staticmethod
    def _hash(pin, salt):
        raw_salt = base64.b64decode(salt, validate=True)
        if len(raw_salt) != 16:
            raise ValueError("A PIN record is invalid. Contact the app owner.")
        digest = hashlib.scrypt(pin.encode("ascii"), salt=raw_salt, n=16384, r=8, p=1, dklen=32)
        return base64.b64encode(digest).decode("ascii")


def save_authenticated_response(store, auth, body):
    if not isinstance(body, dict) or body.get("decision") not in ("in", "out"):
        raise ValueError("Choose a friend and a dinner response.")
    auth.verify_or_create(body.get("name"), body.get("pin"), body.get("invitation"), body.get("confirm_pin"))
    store.save(body.get("name"), "Joining" if body["decision"] == "in" else "Sitting out")
