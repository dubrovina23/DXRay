import sqlite3
import unittest

from dxray import Journal


class JournalTests(unittest.TestCase):
    def setUp(self):
        self.j = Journal()
        self.addCleanup(self.j.db.close)
        self.a = self.j.register("alpha", "000012")
        self.b = self.j.register("beta", "B-007")

    def test_reverse_arrival_and_leading_zeros(self):
        first = self.j.reserve(self.a)
        second = self.j.reserve(self.b)
        self.j.receive(second + ".tif")
        self.assertEqual(self.j.report(), [
            ("000012", 1, None), ("B-007", 2, "IMG-000002.tif")
        ])
        self.j.receive(first + ".tif")
        self.assertEqual(self.j.report(), [
            ("000012", 1, "IMG-000001.tif"), ("B-007", 2, "IMG-000002.tif")
        ])

    def test_repeated_registration(self):
        self.assertEqual(self.j.register("alpha", "000012"), self.a)
        with self.assertRaises(ValueError):
            self.j.register("alpha", "12")

    def test_multiple_images_per_entry(self):
        self.assertEqual(self.j.reserve(self.b), "IMG-000001")
        self.assertEqual(self.j.reserve(self.b), "IMG-000002")
        self.assertEqual([r[0] for r in self.j.report()], ["B-007", "B-007"])

    def test_repeated_notification(self):
        name = self.j.reserve(self.a) + ".tif"
        self.j.receive(name)
        self.j.receive(name)
        self.assertEqual(self.j.report(), [("000012", 1, name)])

    def test_unrecognized_images_leave_entry_unchanged(self):
        self.j.reserve(self.a)
        with self.assertRaises(LookupError):
            self.j.receive("IMG-000099.tif")
        for name in ("IMG-1.tif", "IMG-0000001.tif", "IMG-000001.jpg"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.j.receive(name)
        self.assertEqual(self.j.report(), [("000012", 1, None)])

    def test_missing_entry_rolls_back(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.j.reserve(999)
        self.assertEqual(self.j.report(), [])
        self.assertEqual(self.j.reserve(self.a), "IMG-000001")


if __name__ == "__main__":
    unittest.main()
