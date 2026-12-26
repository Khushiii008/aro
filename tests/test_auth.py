import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.database import db
from backend.database import operations


class AuthOperationTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "test_auth.db"
        self.database_path_patch = patch.object(db, "DATABASE_PATH", self.database_path)
        self.database_path_patch.start()
        db.initialize_database()

    def tearDown(self):
        self.database_path_patch.stop()
        self.temp_dir.cleanup()

    def test_register_member_successfully(self):
        user_id = operations.register_user("member_one", "secure-pass", "member")

        self.assertIsInstance(user_id, int)
        user = operations.authenticate_user("member_one", "secure-pass")
        self.assertEqual(user["role"], "member")

    def test_register_trainer_successfully(self):
        user_id = operations.register_user("trainer_one", "secure-pass", "trainer")

        self.assertIsInstance(user_id, int)
        user = operations.authenticate_user("trainer_one", "secure-pass")
        self.assertEqual(user["role"], "trainer")

    def test_duplicate_username_is_rejected(self):
        first_id = operations.register_user("same_user", "first-pass", "member")
        second_id = operations.register_user("same_user", "second-pass", "trainer")

        self.assertIsInstance(first_id, int)
        self.assertIsNone(second_id)

    def test_authenticate_with_correct_password(self):
        user_id = operations.register_user("member_one", "secure-pass", "member")

        user = operations.authenticate_user("member_one", "secure-pass")

        self.assertEqual(
            user,
            {"id": user_id, "username": "member_one", "role": "member"},
        )

    def test_incorrect_password_is_rejected(self):
        operations.register_user("member_one", "secure-pass", "member")

        self.assertIsNone(operations.authenticate_user("member_one", "wrong-pass"))

    def test_unknown_username_returns_none(self):
        self.assertIsNone(operations.authenticate_user("unknown_user", "secure-pass"))

    def test_empty_username_and_password_are_rejected(self):
        with self.assertRaises(ValueError):
            operations.register_user("", "secure-pass", "member")
        with self.assertRaises(ValueError):
            operations.register_user("member_one", "", "member")
        with self.assertRaises(ValueError):
            operations.authenticate_user("", "secure-pass")
        with self.assertRaises(ValueError):
            operations.authenticate_user("member_one", "")

    def test_invalid_role_is_rejected(self):
        with self.assertRaises(ValueError):
            operations.register_user("member_one", "secure-pass", "coach")

    def test_password_hashes_hide_plaintext_and_use_unique_salts(self):
        password = "shared-secret"
        operations.register_user("member_one", password, "member")
        operations.register_user("member_two", password, "member")

        connection = db.get_connection()
        try:
            hashes = [
                row[0]
                for row in connection.execute(
                    "SELECT password_hash FROM users WHERE username IN (?, ?)",
                    ("member_one", "member_two"),
                )
            ]
        finally:
            connection.close()

        self.assertEqual(len(hashes), 2)
        self.assertTrue(all(password not in stored_hash for stored_hash in hashes))
        self.assertNotEqual(hashes[0], hashes[1])


if __name__ == "__main__":
    unittest.main()
