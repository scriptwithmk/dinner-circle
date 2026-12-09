import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from dinner_store import DinnerStore


class DinnerStoreTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 9, 5, 59, tzinfo=timezone.utc)
        self.store = DinnerStore(ZoneInfo("America/Chicago"), lambda: self.now)

    def test_checkins_update_and_clear(self):
        self.store.save("Hima", "Joining")
        self.store.save("Mouni", "Sitting out")
        self.store.save("Hima", "Sitting out")
        self.assertEqual(self.store.snapshot()[1], [("Hima", "Sitting out"), ("Mouni", "Sitting out")])
        self.store.clear()
        self.assertEqual(self.store.snapshot()[1], [])

    def test_new_day_uses_group_timezone(self):
        self.store.save("M K", "Joining")
        self.assertEqual(str(self.store.snapshot()[0]), "2026-12-08")
        self.now += timedelta(minutes=1)
        self.assertEqual(str(self.store.snapshot()[0]), "2026-12-09")
        self.assertEqual(self.store.snapshot()[1], [])

    def test_rejects_unknown_names_and_decisions(self):
        with self.assertRaises(ValueError):
            self.store.save("Someone else", "Joining")
        with self.assertRaises(ValueError):
            self.store.save("Hima", "Maybe")
        self.assertEqual(self.store.snapshot()[1], [])

    def test_concurrent_friends_are_not_lost(self):
        with ThreadPoolExecutor(max_workers=3) as executor:
            list(executor.map(lambda name: self.store.save(name, "Joining"), ("Hima", "Mouni", "M K")))
        self.assertEqual(dict(self.store.snapshot()[1]), {"Hima": "Joining", "Mouni": "Joining", "M K": "Joining"})


if __name__ == "__main__":
    unittest.main()
