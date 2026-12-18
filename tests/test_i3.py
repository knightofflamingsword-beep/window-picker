import subprocess
import unittest
from unittest.mock import patch

from window_picker.i3 import I3Error, i3, i3_json


class I3CommandTests(unittest.TestCase):
    @patch("window_picker.i3.subprocess.run")
    def test_missing_i3_msg_has_actionable_error(self, run):
        run.side_effect = FileNotFoundError()
        with self.assertRaisesRegex(I3Error, "i3-msg"):
            i3("focus")

    @patch("window_picker.i3.subprocess.run")
    def test_command_rejection_is_not_silently_ignored(self, run):
        run.return_value = subprocess.CompletedProcess(
            args=["i3-msg", "focus"],
            returncode=0,
            stdout='[{"success": false, "error": "No matching container"}]',
            stderr="",
        )
        with self.assertRaisesRegex(I3Error, "No matching container"):
            i3("focus")

    @patch("window_picker.i3.subprocess.run")
    def test_empty_i3_response_has_actionable_error(self, run):
        run.return_value = subprocess.CompletedProcess(
            args=["i3-msg", "-t", "get_tree"],
            returncode=0,
            stdout="",
            stderr="",
        )
        with self.assertRaisesRegex(I3Error, "не вернул ответ"):
            i3_json("get_tree")


if __name__ == "__main__":
    unittest.main()
