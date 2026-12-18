import unittest
from unittest.mock import patch

from window_picker import main as main_module


class MainCancellationTests(unittest.TestCase):
    @patch("window_picker.main._main", side_effect=KeyboardInterrupt)
    def test_ctrl_c_exits_without_traceback(self, _main):
        # KeyboardInterrupt is intentionally swallowed by the CLI entry point.
        self.assertIsNone(main_module.main())


if __name__ == "__main__":
    unittest.main()
