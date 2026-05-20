#!/usr/bin/env python3

import io
from unittest import TestCase

from rich.console import Console

from boxtools.Logs import (
    LogDisplay,
    LogLevel,
    i_info_msg,
    i_error_msg,
    i_warn_msg,
    i_success_msg,
    i_loading_msg,
    i_gear_msg,
    print_str_array,
    object_to_2d_list,
)


def _make_logger(level: int = LogLevel.DEBUG) -> tuple[LogDisplay, io.StringIO]:
    """Return a LogDisplay wired to an in-memory buffer for assertion."""
    buf = io.StringIO()
    logger = LogDisplay(app_log_level=level)
    logger._console = Console(file=buf, highlight=False, markup=False, no_color=True)
    return logger, buf


def _output(buf: io.StringIO) -> str:
    return buf.getvalue()


class TestLogLevel(TestCase):

    def test_silent_suppresses_info_and_debug(self):
        logger, buf = _make_logger(LogLevel.SILENT)
        logger.show_info_log('should not appear')
        logger.show_debug_log('should not appear')
        assert _output(buf) == ''

    def test_silent_shows_silent_messages(self):
        logger, buf = _make_logger(LogLevel.SILENT)
        logger.show_log('always visible')
        assert 'always visible' in _output(buf)

    def test_info_shows_info_suppresses_debug(self):
        logger, buf = _make_logger(LogLevel.INFO)
        logger.show_info_log('info visible')
        logger.show_debug_log('debug hidden')
        out = _output(buf)
        assert 'info visible' in out
        assert 'debug hidden' not in out

    def test_debug_shows_all(self):
        logger, buf = _make_logger(LogLevel.DEBUG)
        logger.show_log('silent')
        logger.show_info_log('info')
        logger.show_debug_log('debug')
        out = _output(buf)
        assert 'silent' in out
        assert 'info' in out
        assert 'debug' in out


class TestShowColorLog(TestCase):

    def test_show_critical_log_renders_text(self):
        logger, buf = _make_logger(LogLevel.SILENT)
        logger.show_critical_log('boom')
        assert 'boom' in _output(buf)

    def test_show_help_log_renders_text(self):
        logger, buf = _make_logger(LogLevel.SILENT)
        logger.show_help_log('hint')
        assert 'hint' in _output(buf)

    def test_show_title_log_gated_by_info(self):
        logger, buf = _make_logger(LogLevel.SILENT)
        logger.show_title_log('title')
        assert 'title' not in _output(buf)

        logger2, buf2 = _make_logger(LogLevel.INFO)
        logger2.show_title_log('title')
        assert 'title' in _output(buf2)

    def test_show_color_log_gated_by_level(self):
        from boxtools.data.Color import ShellColor as Color
        logger, buf = _make_logger(LogLevel.SILENT)
        logger.show_color_log(Color.OK_GREEN, 'green text', level=LogLevel.INFO)
        assert 'green text' not in _output(buf)

        logger2, buf2 = _make_logger(LogLevel.INFO)
        logger2.show_color_log(Color.OK_GREEN, 'green text', level=LogLevel.INFO)
        assert 'green text' in _output(buf2)

    def test_show_info_color_log_gated(self):
        logger, buf = _make_logger(LogLevel.SILENT)
        logger.show_info_color_log('colored info')
        assert 'colored info' not in _output(buf)

        logger2, buf2 = _make_logger(LogLevel.INFO)
        logger2.show_info_color_log('colored info')
        assert 'colored info' in _output(buf2)

    def test_show_debug_color_log_gated(self):
        logger, buf = _make_logger(LogLevel.INFO)
        logger.show_debug_color_log('debug color')
        assert 'debug color' not in _output(buf)

        logger2, buf2 = _make_logger(LogLevel.DEBUG)
        logger2.show_debug_color_log('debug color')
        assert 'debug color' in _output(buf2)


class TestShowArray(TestCase):

    def test_single_column_list(self):
        logger, buf = _make_logger(LogLevel.SILENT)
        logger.show_array(['header', 'row1', 'row2'])
        out = _output(buf)
        assert 'header' in out
        assert 'row1' in out
        assert 'row2' in out

    def test_multi_column_table_header_row(self):
        logger, buf = _make_logger(LogLevel.SILENT)
        data = [
            ['Name', 'Value'],
            ['alpha', '1'],
            ['beta', '2'],
        ]
        logger.show_array(data)
        out = _output(buf)
        assert 'Name' in out
        assert 'Value' in out
        assert 'alpha' in out
        assert 'beta' in out
        assert '1' in out
        assert '2' in out

    def test_array_gated_by_log_level(self):
        logger, buf = _make_logger(LogLevel.SILENT)
        logger.show_array([['Col'], ['val']], log_level=LogLevel.INFO)
        assert _output(buf) == ''

    def test_empty_array(self):
        logger, buf = _make_logger(LogLevel.SILENT)
        logger.show_array([])
        # Should not raise, output may be empty
        assert isinstance(_output(buf), str)


class TestInputFeedback(TestCase):

    def test_show_input_feedback_replaces_placeholder(self):
        logger, buf = _make_logger(LogLevel.SILENT)
        logger.show_input_feedback_log('Hello {1}!', 'world')
        assert 'Hello' in _output(buf)
        assert 'world' in _output(buf)

    def test_show_command_log_shows_command(self):
        logger, buf = _make_logger(LogLevel.SILENT)
        logger.show_command_log('git status')
        assert 'git status' in _output(buf)

    def test_show_command_log_shows_result(self):
        logger, buf = _make_logger(LogLevel.SILENT)
        logger.show_command_log('git status', 'nothing to commit')
        out = _output(buf)
        assert 'git status' in out
        assert 'nothing to commit' in out

    def test_show_command_log_list_command(self):
        logger, buf = _make_logger(LogLevel.SILENT)
        logger.show_command_log(['git', 'status'])
        assert 'git status' in _output(buf)


class TestEmojiHelpers(TestCase):

    def test_i_info_msg(self):
        assert 'ℹ️' in i_info_msg('hello')
        assert 'hello' in i_info_msg('hello')

    def test_i_error_msg(self):
        assert '❌' in i_error_msg('fail')
        assert 'fail' in i_error_msg('fail')

    def test_i_warn_msg(self):
        assert '⚠️' in i_warn_msg('careful')

    def test_i_success_msg(self):
        assert '✅' in i_success_msg('done')

    def test_i_loading_msg(self):
        assert '⏳' in i_loading_msg('wait')

    def test_i_gear_msg(self):
        assert '⚙️' in i_gear_msg('processing')


class TestGetLogLevel(TestCase):

    def test_returns_configured_level(self):
        logger, _ = _make_logger(LogLevel.INFO)
        assert logger.get_log_level() == LogLevel.INFO


class TestObjectTo2dList(TestCase):

    def test_converts_object_fields(self):
        class Dummy:
            def __init__(self):
                self.x = 1
                self.y = 'hello'

        result = object_to_2d_list(Dummy())
        assert ['x', '1'] in result
        assert ['y', 'hello'] in result


class TestPrintStrArray(TestCase):

    def test_logger_path_renders_str_list(self):
        logger, buf = _make_logger(LogLevel.SILENT)
        print_str_array(str_lst=['line one', 'line two'], logger=logger)
        out = _output(buf)
        assert 'line one' in out
        assert 'line two' in out

    def test_logger_path_renders_array(self):
        logger, buf = _make_logger(LogLevel.SILENT)
        print_str_array(a_str_lst=[['Col'], ['val']], logger=logger)
        out = _output(buf)
        assert 'Col' in out
        assert 'val' in out

    def test_file_path_writes_content(self):
        import tempfile, os
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            tmp = f.name
        try:
            print_str_array(
                str_lst=['header line'],
                a_str_lst=[['A', 'B'], ['1', '2']],
                file_path=tmp,
            )
            with open(tmp) as f:
                content = f.read()
            assert 'header line' in content
            assert 'A' in content
            assert 'B' in content
        finally:
            os.unlink(tmp)
