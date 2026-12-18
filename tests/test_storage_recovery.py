import os
import tempfile
import unittest
from unittest.mock import patch

from window_picker.i3 import I3Error
from window_picker.window_names import (
    load_window_names,
    prune_window_names,
    rename_window,
    window_names_path,
)


class PruneBestEffortTests(unittest.TestCase):
    def test_i3_error_during_prune_is_swallowed(self):
        with tempfile.TemporaryDirectory() as config_home:
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": config_home}):
                self.assertTrue(rename_window("100", "terminal"))

                def broken_live_ids():
                    raise I3Error("i3 недоступен")

                self.assertFalse(prune_window_names(broken_live_ids))
                # Best-effort: запись не потеряна.
                self.assertEqual(load_window_names(), {"100": "terminal"})


class CorruptStorageRecoveryTests(unittest.TestCase):
    def test_rename_recreates_corrupt_storage(self):
        with tempfile.TemporaryDirectory() as config_home:
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": config_home}):
                path = window_names_path()
                os.makedirs(os.path.dirname(path))
                with open(path, "w", encoding="utf-8") as file:
                    file.write("{битый json")

                self.assertTrue(rename_window("100", "terminal"))
                self.assertEqual(load_window_names(), {"100": "terminal"})
                self.assertTrue(os.path.exists(f"{path}.corrupt"))


if __name__ == "__main__":
    unittest.main()
