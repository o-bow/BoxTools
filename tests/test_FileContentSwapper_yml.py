#!/usr/bin/env python3

import warnings
import pytest

from boxtools.data.swapper.fileContentSwapper import (
    get_line_by_yml_hierarchy,
    get_yml_value,
    set_yml_value,
)

SAMPLE_YAML = """\
toto:
  tata:
    titi: someValue
    other: otherValue
  sibling: siblingValue
top_level: topValue
"""

YAML_WITH_COMMENT = """\
toto:
  # important comment
  tata:
    titi: original  # inline comment
"""


@pytest.fixture
def yaml_file(tmp_path):
    f = tmp_path / "test.yml"
    f.write_text(SAMPLE_YAML)
    return f


@pytest.fixture
def yaml_file_with_comment(tmp_path):
    f = tmp_path / "commented.yml"
    f.write_text(YAML_WITH_COMMENT)
    return f


class TestGetYmlValue:
    def test_deep_hierarchy(self, yaml_file):
        assert get_yml_value(str(yaml_file), ['toto', 'tata', 'titi']) == 'someValue'

    def test_two_levels(self, yaml_file):
        assert get_yml_value(str(yaml_file), ['toto', 'sibling']) == 'siblingValue'

    def test_top_level(self, yaml_file):
        assert get_yml_value(str(yaml_file), ['top_level']) == 'topValue'

    def test_missing_key_returns_none(self, yaml_file):
        assert get_yml_value(str(yaml_file), ['toto', 'tata', 'nonexistent']) is None

    def test_missing_intermediate_key_returns_none(self, yaml_file):
        assert get_yml_value(str(yaml_file), ['toto', 'missing', 'titi']) is None

    def test_sibling_key(self, yaml_file):
        assert get_yml_value(str(yaml_file), ['toto', 'tata', 'other']) == 'otherValue'


class TestSetYmlValue:
    def test_set_deep_value(self, yaml_file):
        set_yml_value(str(yaml_file), ['toto', 'tata', 'titi'], 'newValue')
        assert get_yml_value(str(yaml_file), ['toto', 'tata', 'titi']) == 'newValue'

    def test_set_top_level(self, yaml_file):
        set_yml_value(str(yaml_file), ['top_level'], 'updated')
        assert get_yml_value(str(yaml_file), ['top_level']) == 'updated'

    def test_other_keys_untouched(self, yaml_file):
        set_yml_value(str(yaml_file), ['toto', 'tata', 'titi'], 'changed')
        assert get_yml_value(str(yaml_file), ['toto', 'tata', 'other']) == 'otherValue'
        assert get_yml_value(str(yaml_file), ['toto', 'sibling']) == 'siblingValue'

    def test_preserves_comments(self, yaml_file_with_comment):
        set_yml_value(str(yaml_file_with_comment), ['toto', 'tata', 'titi'], 'changed')
        content = yaml_file_with_comment.read_text()
        assert '# important comment' in content
        assert '# inline comment' in content

    def test_missing_key_raises(self, yaml_file):
        with pytest.raises((KeyError, TypeError)):
            set_yml_value(str(yaml_file), ['toto', 'nonexistent_parent', 'key'], 'x')

    def test_roundtrip(self, yaml_file):
        set_yml_value(str(yaml_file), ['toto', 'tata', 'titi'], 'roundtrip')
        assert get_yml_value(str(yaml_file), ['toto', 'tata', 'titi']) == 'roundtrip'


class TestGetLineByYmlHierarchyDeprecated:
    def test_emits_deprecation_warning(self, yaml_file):
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            get_line_by_yml_hierarchy(str(yaml_file), ['toto', 'tata', 'titi'])
            assert len(w) == 1
            assert issubclass(w[0].category, DeprecationWarning)
            assert 'get_yml_value' in str(w[0].message)

    def test_still_returns_correct_line(self, yaml_file):
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            result = get_line_by_yml_hierarchy(str(yaml_file), ['toto', 'tata', 'titi'])
        assert result == 2  # 0-based: line 3 in the file

    def test_returns_none_for_missing(self, yaml_file):
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            result = get_line_by_yml_hierarchy(str(yaml_file), ['toto', 'tata', 'nonexistent'])
        assert result is None
