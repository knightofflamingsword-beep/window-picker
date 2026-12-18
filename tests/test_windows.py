import unittest
from unittest.mock import patch

from window_picker.windows import list_windows


class ListWindowsTests(unittest.TestCase):
    def test_pruning_reuses_the_supplied_tree_without_another_i3_request(self):
        tree = {
            "nodes": [
                {"type": "con", "id": 10, "window": 100, "name": "Terminal"},
                {"type": "con", "id": 20, "window": 200, "name": "Browser"},
            ],
            "floating_nodes": [],
        }

        with (
            patch("window_picker.windows.load_window_names", return_value={
                "100": "My terminal",
                "200": "My browser",
                "300": "Stale window",
            }),
            patch("window_picker.windows.prune_window_names") as prune,
            patch("window_picker.windows.i3_json") as get_tree,
        ):
            windows = list_windows(tree, current=10)

        self.assertEqual(windows, [(20, "200", "My browser")])
        prune.assert_called_once()
        self.assertEqual(prune.call_args.args[0](), {"100", "200"})
        get_tree.assert_not_called()


if __name__ == "__main__":
    unittest.main()
