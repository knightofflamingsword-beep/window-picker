import unittest
from unittest.mock import patch

from window_picker.desktop import notify


class NotificationTests(unittest.TestCase):
    @patch("window_picker.desktop.subprocess.run", side_effect=FileNotFoundError)
    def test_missing_notify_send_is_reported_as_failure(self, _run):
        self.assertFalse(notify("something happened"))

    @patch("window_picker.desktop.subprocess.run")
    def test_successful_notification_returns_true(self, run):
        run.return_value.returncode = 0
        self.assertTrue(notify("something happened"))

    @patch("window_picker.desktop.subprocess.run")
    def test_failed_notification_returns_false(self, run):
        run.return_value.returncode = 1
        self.assertFalse(notify("something happened"))


if __name__ == "__main__":
    unittest.main()
