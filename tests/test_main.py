import io
import os
import unittest
from contextlib import redirect_stderr
from unittest.mock import patch

from window_picker import main as main_module
from window_picker.i3 import I3Error


class MainCancellationTests(unittest.TestCase):
    @patch("window_picker.main._main", side_effect=KeyboardInterrupt)
    def test_ctrl_c_exits_without_traceback(self, _main):
        # KeyboardInterrupt is intentionally swallowed by the CLI entry point.
        self.assertIsNone(main_module.main())


class ErrorReportingTests(unittest.TestCase):
    def test_i3_error_falls_back_to_stderr_and_exits_nonzero(self):
        stderr = io.StringIO()
        with (
            patch("window_picker.main._main", side_effect=I3Error("i3 is unavailable")),
            patch("window_picker.main.notify", return_value=False),
            redirect_stderr(stderr),
        ):
            with self.assertRaises(SystemExit) as raised:
                main_module.main()

        self.assertEqual(raised.exception.code, 1)
        self.assertIn("i3 is unavailable", stderr.getvalue())

    def test_move_without_current_window_fails_before_opening_menu(self):
        stderr = io.StringIO()
        with (
            patch.dict(os.environ, {"WINDOW_PICKER_CURRENT": ""}),
            patch("window_picker.main.notify", return_value=False),
            redirect_stderr(stderr),
        ):
            with self.assertRaises(SystemExit) as raised:
                main_module.run_windows_menu("move")

        self.assertEqual(raised.exception.code, 1)
        self.assertIn("WINDOW_PICKER_CURRENT", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
