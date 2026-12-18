import shlex
import unittest

from window_picker.menu import (
    accept,
    complete_command,
    rename_action,
    filter_indices,
    text_width,
    truncate_columns,
)


class RenameActionTests(unittest.TestCase):
    def test_enter_without_editing_does_not_create_custom_name(self):
        self.assertIsNone(rename_action(["user@pc"], [0], 0, "user@pc"))

    def test_changed_title_returns_rename_action(self):
        self.assertEqual(
            rename_action(["user@pc"], [0], 0, "terminal"),
            ("rename", 0, "terminal"),
        )


class MenuCommandTests(unittest.TestCase):
    def test_exact_command_is_ranked_before_prefix_and_substring(self):
        names = ["xvim", "vim-editor", "gvim", "vim"]
        shown = filter_indices(names, "vim", command_mode=True)
        self.assertEqual([names[index] for index in shown], [
            "vim", "vim-editor", "gvim", "xvim"
        ])

    def test_enter_selects_the_exact_command_without_cursor_movement(self):
        names = ["gvim", "vim"]
        shown = filter_indices(names, "vim", command_mode=True)
        self.assertEqual(shown, [1, 0])
        self.assertEqual(
            accept(names, shown, 0, "vim", False, True),
            ["vim"],
        )

    def test_enter_does_not_turn_a_prefix_into_another_command(self):
        names = ["gio", "git"]
        shown = filter_indices(names, "gi", command_mode=True)
        self.assertEqual(
            accept(names, shown, 0, "gi", False, True),
            ["gi"],
        )

    def test_cursor_movement_selects_the_highlighted_prefix_match(self):
        names = ["gio", "git"]
        shown = filter_indices(names, "gi", command_mode=True)
        self.assertEqual(
            accept(names, shown, 1, "gi", True, True),
            ["git"],
        )

    def test_cursor_movement_selects_the_highlighted_command(self):
        names = ["gvim", "vim"]
        shown = filter_indices(names, "vim", command_mode=True)
        self.assertEqual(
            accept(names, shown, 1, "vim", True, True),
            ["gvim"],
        )

    def test_case_insensitive_command_uses_real_path_name(self):
        names = ["vim"]
        shown = filter_indices(names, "VIM", command_mode=True)
        self.assertEqual(accept(names, shown, 0, "VIM", False, True), ["vim"])

    def test_tab_completion_preserves_quoted_command_and_arguments(self):
        query = '"my app" --flag "two words"'
        completed = complete_command(query, "my app")
        self.assertEqual(
            shlex.split(completed),
            ["my app", "--flag", "two words"],
        )

    def test_unclosed_quote_is_reported_as_parse_error(self):
        with self.assertRaises(ValueError):
            complete_command('"unfinished', "application")
        with self.assertRaises(ValueError):
            accept(["application"], [0], 0, '"unfinished', False, True)


class TerminalWidthTests(unittest.TestCase):
    def test_wide_characters_are_counted_as_two_columns(self):
        self.assertEqual(text_width("A中B"), 4)

    def test_truncation_does_not_split_wide_characters(self):
        self.assertEqual(truncate_columns("A中B", 2), "A")
        self.assertEqual(truncate_columns("中AB", 2), "中")

    def test_combining_marks_do_not_consume_columns(self):
        self.assertEqual(text_width("e\u0301"), 1)
        self.assertEqual(truncate_columns("e\u0301x", 1), "e\u0301")


class UnicodeCategoryWidthTests(unittest.TestCase):
    def test_private_use_icons_and_spacing_marks_use_one_column(self):
        self.assertEqual(text_width("\ue000"), 1)  # Co: Nerd Font/private use
        self.assertEqual(text_width("\u0903"), 1)  # Mc: spacing combining mark
        self.assertEqual(text_width("\u0378"), 1)  # Cn: unassigned code point

    def test_nonspacing_marks_and_format_controls_use_zero_columns(self):
        self.assertEqual(text_width("\u0301"), 0)  # Mn
        self.assertEqual(text_width("\u0488"), 0)  # Me
        self.assertEqual(text_width("\u200d"), 0)  # Cf: zero-width joiner


class CompletionWhitespaceTests(unittest.TestCase):
    def test_tab_completion_preserves_trailing_space(self):
        self.assertEqual(complete_command("vim ", "gvim"), "gvim ")
        completed = complete_command('"my app" --flag ', "my app")
        self.assertTrue(completed.endswith(" "))
        self.assertEqual(shlex.split(completed), ["my app", "--flag"])


if __name__ == "__main__":
    unittest.main()
