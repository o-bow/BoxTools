from unittest import TestCase
from unittest.mock import patch

from boxtools.env.OsxApp import has_intellij


class TestHasIntellij(TestCase):

    @patch('boxtools.env.OsxApp.glob.glob')
    def test_returns_true_when_ultimate_found(self, mock_glob):
        mock_glob.side_effect = lambda p: [p.replace('*', ' IDEA')] if '/Applications/IntelliJ' in p else []
        assert has_intellij() is True

    @patch('boxtools.env.OsxApp.glob.glob')
    def test_returns_true_when_community_edition_found(self, mock_glob):
        mock_glob.side_effect = lambda p: [p.replace('*', ' IDEA CE')] if str(p).endswith('IntelliJ IDEA*.app') else []
        assert has_intellij() is True

    @patch('boxtools.env.OsxApp.glob.glob')
    def test_returns_true_when_found_in_user_applications(self, mock_glob):
        def side_effect(p):
            return [p.replace('*', ' IDEA')] if 'Applications' in p and 'IntelliJ' in p and not p.startswith('/Applications') else []
        mock_glob.side_effect = side_effect
        assert has_intellij() is True

    @patch('boxtools.env.OsxApp.glob.glob')
    def test_returns_false_when_not_found(self, mock_glob):
        mock_glob.return_value = []
        assert has_intellij() is False

    @patch('boxtools.env.OsxApp.glob.glob')
    def test_checks_both_locations(self, mock_glob):
        mock_glob.return_value = []
        has_intellij()
        assert mock_glob.call_count == 2
