import unittest
from copy import deepcopy
from zoneinfo import ZoneInfo

from dinner_store import DinnerStore
from pin_auth import LOCK_SECONDS, PinAuth, save_authenticated_response


class FakeSheet:
    def __init__(self):
        self.rows = [["name", "salt", "pin_hash"], ["Hima"], ["Mouni"], ["M K"]]
        self.writes = []

    def get(self, range_name):
        assert range_name == "A1:C4"
        return deepcopy(self.rows)

    def update(self, range_name, values, value_input_option):
        self.writes.append((range_name, deepcopy(values), value_input_option))
        index = int(range_name[1]) - 1
        self.rows[index] = [self.rows[index][0], *values[0]]


class PinAuthTests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.sheet = FakeSheet()
        self.invites = {"Hima": "h" * 24, "Mouni": "m" * 24, "M K": "k" * 24}
        self.auth = PinAuth(self.sheet, self.invites, lambda: self.now)

    def test_invited_setup_stores_hash_and_pin_survives_new_instance(self):
        self.auth.verify_or_create("Hima", "0123", self.invites["Hima"], "0123")
        self.assertEqual(self.auth.registered(), {"Hima": True, "Mouni": False, "M K": False})
        self.assertEqual(len(self.sheet.writes), 1)
        self.assertNotIn("0123", self.sheet.rows[1])
        self.assertNotIn(self.invites["Hima"], str(self.sheet.rows))
        restarted = PinAuth(self.sheet, self.invites)
        restarted.verify_or_create("Hima", "0123", "")
        with self.assertRaisesRegex(ValueError, "Incorrect"):
            restarted.verify_or_create("Hima", "4321", self.invites["Hima"])
        self.assertEqual(len(self.sheet.writes), 1)

    def test_wrong_invitation_and_pin_format_do_not_claim_name(self):
        with self.assertRaisesRegex(ValueError, "Incorrect"):
            self.auth.verify_or_create("Hima", "0123", self.invites["Mouni"], "0123")
        with self.assertRaisesRegex(ValueError, "4 digits"):
            self.auth.verify_or_create("Hima", "１２３４", self.invites["Hima"])
        with self.assertRaisesRegex(ValueError, "4 digits"):
            self.auth.verify_or_create("Hima", "12345", self.invites["Hima"])
        with self.assertRaisesRegex(ValueError, "4 digits"):
            self.auth.verify_or_create("Hima", "123", self.invites["Hima"])
        with self.assertRaisesRegex(ValueError, "do not match"):
            self.auth.verify_or_create("Hima", "0123", self.invites["Hima"], "4321")
        self.assertEqual(self.sheet.writes, [])

    def test_failures_lock_individual_name_then_expire(self):
        for _ in range(5):
            with self.assertRaises(ValueError):
                self.auth.verify_or_create("Hima", "0123", "wrong", "0123")
        with self.assertRaisesRegex(ValueError, "Too many"):
            self.auth.verify_or_create("Hima", "0123", self.invites["Hima"], "0123")
        self.auth.verify_or_create("Mouni", "0123", self.invites["Mouni"], "0123")
        self.now += LOCK_SECONDS
        self.auth.verify_or_create("Hima", "0123", self.invites["Hima"], "0123")

    def test_incomplete_or_misconfigured_records_fail_closed(self):
        self.sheet.rows[1] = ["Hima", "salt-without-hash"]
        with self.assertRaisesRegex(ValueError, "incomplete"):
            self.auth.verify_or_create("Hima", "0123", self.invites["Hima"])
        with self.assertRaises(ValueError):
            PinAuth(self.sheet, {"Hima": "weak", "Mouni": "weak", "M K": "weak"})
        self.assertEqual(self.sheet.writes, [])

    def test_checkins_require_the_selected_persons_pin(self):
        store = DinnerStore(ZoneInfo("UTC"))
        save_authenticated_response(store, self.auth, {
            "name": "Hima", "decision": "in", "pin": "0123",
            "confirm_pin": "0123", "invitation": self.invites["Hima"]
        })
        with self.assertRaises(ValueError):
            save_authenticated_response(store, self.auth, {
                "name": "Hima", "decision": "out", "pin": "4321", "invitation": self.invites["Hima"]
            })
        with self.assertRaises(ValueError):
            save_authenticated_response(store, self.auth, {
                "name": "Mouni", "decision": "in", "pin": "0123",
                "confirm_pin": "0123", "invitation": self.invites["Hima"]
            })
        self.assertEqual(store.snapshot()[1], [("Hima", "Joining")])


if __name__ == "__main__":
    unittest.main()
