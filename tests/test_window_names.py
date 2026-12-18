import os
import tempfile
import unittest
from unittest.mock import patch

from window_picker.window_names import (
    load_window_names,
    prune_window_names,
    rename_window,
)


class WindowNameStorageTests(unittest.TestCase):
    def test_rename_and_prune_preserve_only_live_window_names(self):
        with tempfile.TemporaryDirectory() as config_home:
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": config_home}):
                self.assertTrue(rename_window("100", "terminal"))
                self.assertTrue(rename_window("200", "browser"))
                self.assertEqual(
                    load_window_names(),
                    {"100": "terminal", "200": "browser"},
                )

                self.assertTrue(prune_window_names(lambda: {"100"}))
                self.assertEqual(load_window_names(), {"100": "terminal"})

    def test_empty_name_removes_custom_title(self):
        with tempfile.TemporaryDirectory() as config_home:
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": config_home}):
                self.assertTrue(rename_window("100", "terminal"))
                self.assertTrue(rename_window("100", ""))
                self.assertEqual(load_window_names(), {})

    def test_read_only_lookup_does_not_create_a_lock_file(self):
        with tempfile.TemporaryDirectory() as config_home:
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": config_home}):
                directory = os.path.join(config_home, "window-picker")
                os.makedirs(directory)
                path = os.path.join(directory, "window-names.json")
                with open(path, "w", encoding="utf-8") as file:
                    file.write('{"100": "terminal"}')

                self.assertEqual(load_window_names(), {"100": "terminal"})
                self.assertFalse(os.path.exists(path + ".lock"))

    def test_parallel_renames_do_not_overwrite_each_other(self):
        from concurrent.futures import ThreadPoolExecutor

        with tempfile.TemporaryDirectory() as config_home:
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": config_home}):
                with ThreadPoolExecutor(max_workers=8) as pool:
                    results = list(pool.map(
                        lambda index: rename_window(str(index), f"window-{index}"),
                        range(24),
                    ))
                self.assertTrue(all(results))
                self.assertEqual(len(load_window_names()), 24)


if __name__ == "__main__":
    unittest.main()
