#!/usr/bin/env python3

import pytest

from boxtools.exception.Error import (
    InputException,
    GitException,
    CoreException,
    UnreachableException,
    ToolboxException,
)
from boxtools.exception.Exceptions import ParseException


class TestInputException:
    def test_str_contains_message(self):
        e = InputException("x > 0", "must be positive")
        assert "must be positive" in str(e)

    def test_str_contains_expression(self):
        e = InputException("x > 0", "must be positive")
        assert "x > 0" in str(e)

    def test_message_attribute(self):
        e = InputException("x > 0", "must be positive")
        assert e.message == "must be positive"

    def test_expression_attribute(self):
        e = InputException("x > 0", "must be positive")
        assert e.expression == "x > 0"

    def test_is_toolbox_exception(self):
        assert isinstance(InputException("x", "msg"), ToolboxException)


class TestGitException:
    def test_str_is_message(self):
        e = GitException("some log", "branch not found")
        assert str(e) == "branch not found"

    def test_message_attribute(self):
        e = GitException("some log", "branch not found")
        assert e.message == "branch not found"

    def test_log_attribute(self):
        e = GitException("some log", "branch not found")
        assert e.log == "some log"

    def test_is_toolbox_exception(self):
        assert isinstance(GitException("log", "msg"), ToolboxException)


class TestCoreException:
    def test_str_is_message(self):
        e = CoreException("something failed", ValueError)
        assert str(e) == "something failed"

    def test_message_attribute(self):
        e = CoreException("something failed", ValueError)
        assert e.message == "something failed"

    def test_error_attribute(self):
        e = CoreException("something failed", ValueError)
        assert e.error is ValueError


class TestUnreachableException:
    def test_str_is_message(self):
        e = UnreachableException("should never happen")
        assert str(e) == "should never happen"

    def test_message_attribute(self):
        e = UnreachableException("should never happen")
        assert e.message == "should never happen"


class TestParseException:
    def test_str_is_message(self):
        e = ParseException("invalid config")
        assert str(e) == "invalid config"

    def test_message_attribute(self):
        e = ParseException("invalid config")
        assert e.message == "invalid config"

    def test_is_catchable_as_exception(self):
        with pytest.raises(ParseException):
            raise ParseException("boom")
