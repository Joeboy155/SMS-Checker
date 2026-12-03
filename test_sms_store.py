import tempfile
import unittest
from pathlib import Path

from sms_store import get_counts, get_messages, initialize_database, save_message


class SmsStoreTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temporary_directory.name) / "nested" / "sms.db"
        initialize_database(self.database_path)

    def tearDown(self):
        self.temporary_directory.cleanup()

    def test_saves_and_filters_records(self):
        save_message("Send money now", "scam", 0.95, self.database_path)
        save_message("Call me later", "trust", 0.80, self.database_path)

        self.assertEqual(
            get_counts(self.database_path),
            {"total": 2, "scam": 1, "trust": 1},
        )
        self.assertEqual(
            [row["message"] for row in get_messages(label="scam", db_path=self.database_path)],
            ["Send money now"],
        )
        self.assertEqual(
            [row["message"] for row in get_messages(search="later", db_path=self.database_path)],
            ["Call me later"],
        )

    def test_rejects_invalid_labels_and_limits(self):
        with self.assertRaises(ValueError):
            save_message("Hello", "unknown", 0.5, self.database_path)
        with self.assertRaises(ValueError):
            get_messages(limit=0, db_path=self.database_path)


if __name__ == "__main__":
    unittest.main()
