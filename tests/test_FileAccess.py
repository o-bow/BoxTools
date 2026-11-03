#!/usr/bin/env python3

import sys
import pytest
from pathlib import PurePath
from unittest.mock import patch

from boxtools.data.access.fileAccess import get_box_root_path


def _mock_caller(path: str):
    return patch("boxtools.data.access.fileAccess.get_caller_path", return_value=path)


class TestGetBoxRootPath:
    def test_returns_root_when_src_in_path(self, tmp_path):
        src_dir = tmp_path / "myproject" / "src" / "mypkg"
        src_dir.mkdir(parents=True)
        script = src_dir / "main.py"
        script.touch()
        with _mock_caller(str(script)):
            result = get_box_root_path()
        from pathlib import Path
        assert Path(result).resolve().name == "myproject"

    def test_src_directly_under_root(self, tmp_path):
        src_dir = tmp_path / "src" / "pkg"
        src_dir.mkdir(parents=True)
        script = src_dir / "script.py"
        script.touch()
        with _mock_caller(str(script)):
            result = get_box_root_path()
        from pathlib import Path
        assert Path(result).resolve() == tmp_path.resolve()

    def test_raises_when_no_src_in_path(self, tmp_path):
        # No 'src' ancestor — fallback returns caller.parent (the script's directory)
        deep = tmp_path / "a" / "b" / "c"
        deep.mkdir(parents=True)
        script = deep / "main.py"
        script.touch()
        with _mock_caller(str(script)):
            result = get_box_root_path()
        from pathlib import Path
        assert Path(result).resolve() == deep.resolve()

    def test_does_not_hang_at_filesystem_root(self):
        # No 'src' ancestor — fallback returns caller.parent, not an infinite loop
        with _mock_caller("/no_src_here/script.py"):
            result = get_box_root_path()
        assert str(result) == "/no_src_here"
