#!/usr/bin/env python3

import pytest

from boxtools.data.swapper.fileContentSwapper import (
    update_line,
    add_line,
    add_line_before_text,
    add_to_file,
    append_to_line,
    prepend_to_lines,
    prepend_to_line_by_text,
    remove_lines_by_content,
    find_lines_by_text,
    replace_in_file,
    update_file,
)

SAMPLE = "line0\nline1\nline2\nline3\n"


@pytest.fixture
def f(tmp_path):
    p = tmp_path / "test.txt"
    p.write_text(SAMPLE)
    return p


def lines(p):
    return p.read_text().splitlines()


# ---------------------------------------------------------------------------
# replace_in_file
# ---------------------------------------------------------------------------

class TestReplaceInFile:
    def test_overwrites_content(self, f):
        replace_in_file(str(f), ["a\n", "b\n"])
        assert lines(f) == ["a", "b"]

    def test_empty_list_clears_file(self, f):
        replace_in_file(str(f), [])
        assert f.read_text() == ""


# ---------------------------------------------------------------------------
# add_to_file
# ---------------------------------------------------------------------------

class TestAddToFile:
    def test_appends_lines(self, f):
        add_to_file(str(f), ["extra\n"])
        assert lines(f)[-1] == "extra"

    def test_original_content_preserved(self, f):
        add_to_file(str(f), ["extra\n"])
        assert lines(f)[0] == "line0"


# ---------------------------------------------------------------------------
# update_line
# ---------------------------------------------------------------------------

class TestUpdateLine:
    def test_replaces_target_line(self, f):
        update_line(str(f), 1, "replaced")
        assert lines(f)[1] == "replaced"

    def test_other_lines_untouched(self, f):
        update_line(str(f), 1, "replaced")
        assert lines(f)[0] == "line0"
        assert lines(f)[2] == "line2"


# ---------------------------------------------------------------------------
# add_line
# ---------------------------------------------------------------------------

class TestAddLine:
    def test_inserts_at_position(self, f):
        add_line(str(f), 1, "inserted")
        result = lines(f)
        assert result[1] == "inserted"
        assert result[2] == "line1"

    def test_no_duplicate_skips_when_present(self, f):
        add_line(str(f), 1, "line1", no_duplicate=True)
        assert lines(f).count("line1") == 1

    def test_no_duplicate_inserts_when_absent(self, f):
        add_line(str(f), 1, "new", no_duplicate=True)
        assert "new" in lines(f)


# ---------------------------------------------------------------------------
# add_line_before_text
# ---------------------------------------------------------------------------

class TestAddLineBeforeText:
    def test_inserts_before_matched_line(self, f):
        add_line_before_text(str(f), "line2", "before2")
        result = lines(f)
        idx = result.index("line2")
        assert result[idx - 1] == "before2"

    def test_no_match_leaves_file_unchanged(self, f):
        add_line_before_text(str(f), "nonexistent", "x")
        assert lines(f) == SAMPLE.splitlines()

    def test_no_duplicate_skips_when_already_present(self, f):
        add_line_before_text(str(f), "line2", "before2")
        add_line_before_text(str(f), "line2", "before2", no_duplicate=True)
        assert lines(f).count("before2") == 1


# ---------------------------------------------------------------------------
# append_to_line
# ---------------------------------------------------------------------------

class TestAppendToLine:
    def test_appends_to_target_line(self, f):
        append_to_line(str(f), 0, "_appended")
        assert lines(f)[0] == "line0_appended"

    def test_other_lines_untouched(self, f):
        append_to_line(str(f), 0, "_appended")
        assert lines(f)[1] == "line1"

    def test_no_duplicate_skips_when_already_ends_with_value(self, f):
        append_to_line(str(f), 0, "0", no_duplicate=True)
        assert lines(f)[0] == "line0"

    def test_no_duplicate_appends_when_absent(self, f):
        append_to_line(str(f), 0, "_x", no_duplicate=True)
        assert lines(f)[0] == "line0_x"


# ---------------------------------------------------------------------------
# prepend_to_lines
# ---------------------------------------------------------------------------

class TestPrependToLines:
    def test_prepends_to_given_lines(self, f):
        prepend_to_lines(str(f), [0, 2], ">> ")
        result = lines(f)
        assert result[0] == ">> line0"
        assert result[2] == ">> line2"

    def test_untouched_lines_unchanged(self, f):
        prepend_to_lines(str(f), [0], ">> ")
        assert lines(f)[1] == "line1"

    def test_no_duplicate_skips_already_prefixed(self, f):
        prepend_to_lines(str(f), [0], "li", no_duplicate=True)
        assert lines(f)[0] == "line0"

    def test_no_duplicate_prepends_when_absent(self, f):
        prepend_to_lines(str(f), [0], ">> ", no_duplicate=True)
        assert lines(f)[0] == ">> line0"


# ---------------------------------------------------------------------------
# prepend_to_line_by_text
# ---------------------------------------------------------------------------

class TestPrependToLineByText:
    def test_prepends_to_matching_line(self, f):
        prepend_to_line_by_text(str(f), "line1", ">> ")
        assert lines(f)[1] == ">> line1"

    def test_no_match_leaves_file_unchanged(self, f):
        prepend_to_line_by_text(str(f), "nope", ">> ")
        assert lines(f) == SAMPLE.splitlines()

    def test_no_duplicate_skips_when_already_starts_with(self, f):
        prepend_to_line_by_text(str(f), "line1", "li", no_duplicate=True)
        assert lines(f)[1] == "line1"

    def test_match_cnt_targets_nth_occurrence(self, tmp_path):
        p = tmp_path / "dup.txt"
        p.write_text("foo\nfoo\nfoo\n")
        prepend_to_line_by_text(str(p), "foo", ">> ", match_cnt=2)
        result = lines(p)
        assert result[0] == "foo"
        assert result[1] == ">> foo"
        assert result[2] == "foo"


# ---------------------------------------------------------------------------
# remove_lines_by_content
# ---------------------------------------------------------------------------

class TestRemoveLinesByContent:
    def test_removes_matching_lines(self, f):
        remove_lines_by_content(str(f), ["line1", "line3"])
        result = lines(f)
        assert "line1" not in result
        assert "line3" not in result

    def test_keeps_non_matching_lines(self, f):
        remove_lines_by_content(str(f), ["line1"])
        result = lines(f)
        assert "line0" in result
        assert "line2" in result

    def test_no_match_leaves_file_unchanged(self, f):
        remove_lines_by_content(str(f), ["nope"])
        assert lines(f) == SAMPLE.splitlines()


# ---------------------------------------------------------------------------
# find_lines_by_text
# ---------------------------------------------------------------------------

class TestFindLinesByText:
    def test_finds_matching_line_number(self, f):
        assert find_lines_by_text(str(f), "line2") == [2]

    def test_returns_empty_for_no_match(self, f):
        assert find_lines_by_text(str(f), "nope") == []

    def test_stop_on_first_returns_one(self, tmp_path):
        p = tmp_path / "dup.txt"
        p.write_text("foo\nfoo\nfoo\n")
        assert find_lines_by_text(str(p), "foo", stop_on_first=True) == [0]

    def test_all_matches_returned_by_default(self, tmp_path):
        p = tmp_path / "dup.txt"
        p.write_text("foo\nbar\nfoo\n")
        assert find_lines_by_text(str(p), "foo") == [0, 2]


# ---------------------------------------------------------------------------
# update_file
# ---------------------------------------------------------------------------

class TestUpdateFile:
    def test_substring_replace(self, f):
        update_file(str(f), {"line1": "replaced"})
        assert lines(f)[1] == "replaced"

    def test_wildcard_replace(self, f):
        update_file(str(f), {"line2.*": "wholly new"})
        assert lines(f)[2] == "wholly new"

    def test_if_not_exist_skips_when_value_present(self, f):
        update_file(str(f), {"line": "line"}, if_not_exist=True)
        assert lines(f) == SAMPLE.splitlines()

    def test_append_mode(self, f):
        update_file(str(f), {"line0": "_extra"}, is_append=True)
        assert lines(f)[0] == "line0_extra"
