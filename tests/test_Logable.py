#!/usr/bin/env python3

from datetime import datetime
from pathlib import PurePath

import pytest

from boxtools.extendables.Logable import Logable


class ConcreteLogable(Logable):
    def get_logs_file_path(self, log_type: str, file_name: str) -> PurePath:
        return PurePath('/tmp') / log_type / file_name


class TestLogableUnitTestMode:
    def setup_method(self):
        self.logable = ConcreteLogable(log_file_path='/tmp/test.log', unit_test_mode=True)

    def test_log_prints_in_unit_test_mode(self, capsys):
        self.logable.log('hello')
        assert 'hello' in capsys.readouterr().out

    def test_log_error_prints_in_unit_test_mode(self, capsys):
        self.logable.log_error(ValueError('boom'), 'my_method')
        out = capsys.readouterr().out
        assert 'my_method' in out
        assert 'boom' in out

    def test_log_error_with_error_type(self, capsys):
        self.logable.log_error(ValueError('boom'), 'my_method', error_type='CRITICAL')
        out = capsys.readouterr().out
        assert 'CRITICAL' in out

    def test_log_error_hide_details(self, capsys):
        self.logable.log_error(ValueError('boom'), 'my_method', show_details=False)
        out = capsys.readouterr().out
        # in unit_test_mode the error line always prints; show_details only affects the file-log path
        assert 'my_method' in out

    def test_tlog_formats_timestamp(self, capsys):
        self.logable.tlog('msg', headers=['H1', 'H2'])
        out = capsys.readouterr().out
        assert 'H1' in out
        assert 'H2' in out
        assert 'msg' in out
        # timestamp bracket
        assert '[' in out

    def test_change_log_file_path(self):
        self.logable.change_log_file_path('/tmp/other.log')
        assert self.logable.get_log_file_path() == '/tmp/other.log'

    def test_get_log_file_path(self):
        assert self.logable.get_log_file_path() == '/tmp/test.log'


class TestLogableInitLogFile:
    def setup_method(self):
        self.logable = ConcreteLogable(log_file_path='/tmp/test.log', unit_test_mode=True)

    def test_init_log_file_returns_path(self, tmp_path):
        class TmpLogable(Logable):
            def get_logs_file_path(self, log_type, file_name):
                return tmp_path / file_name

        l = TmpLogable(log_file_path=str(tmp_path / 'test.log'), unit_test_mode=True)
        path = l.init_log_file('monitor', 'logs', datetime(2025, 3, 7), prefix='pfx')
        assert '2025-03-07' in str(path)
        assert 'pfx' in str(path)

    def test_init_log_file_with_symbol_and_suffix(self, tmp_path):
        class TmpLogable(Logable):
            def get_logs_file_path(self, log_type, file_name):
                return tmp_path / file_name

        l = TmpLogable(log_file_path=str(tmp_path / 'test.log'), unit_test_mode=True)
        path = l.init_log_file('monitor', 'logs', datetime(2025, 3, 7),
                               prefix='pfx', symbol='SYM', suffix='sfx')
        name = str(path)
        assert 'SYM' in name
        assert 'sfx' in name

    def test_init_log_file_empty_symbol(self, tmp_path):
        class TmpLogable(Logable):
            def get_logs_file_path(self, log_type, file_name):
                return tmp_path / file_name

        l = TmpLogable(log_file_path=str(tmp_path / 'test.log'), unit_test_mode=True)
        path = l.init_log_file('monitor', 'logs', datetime(2025, 3, 7),
                               prefix='pfx', symbol='', suffix=None)
        name = str(path)
        assert '2025-03-07' in name

    def test_get_logs_file_path(self):
        result = self.logable.get_logs_file_path('mytype', 'myfile.log')
        assert str(result) == '/tmp/mytype/myfile.log'
