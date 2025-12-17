# This file is part of import-dkv2-qt.
#
# Copyright (C) 2025 Quazgar <quazgar@posteo.de>
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as
# published by the Free Software Foundation, either version 3 of the
# License, or (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Tests for convert.py"""

import shutil
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest
from import_dkv2_qt.gui import app


@pytest.fixture
def plain_dkv2(tmp_path):
    "Provides plain DKV2 file."
    orig_file = Path(__file__).parent / "data" / "plain.dkdb"
    (tmp_path / "data").mkdir()
    target_file = tmp_path / "data" / "plain.dkdb"
    shutil.copy2(orig_file, target_file)

    # Return the path to the temporary data file
    return target_file


@pytest.fixture
def mock_run(monkeypatch):
    """Replace subprocess.run with a dummy that records calls."""
    called = []

    def fake_run(*args, **kwargs):
        called.append((args, kwargs))
        # If result is used, uncomment this line:
        # return subprocess.CompletedProcess(args, returncode=0)

    monkeypatch.setattr(subprocess, "run", fake_run)
    return called


def test_open_template(qtbot, tmp_path, mock_run):
    """Test if the XLSX template is copied and opened.
    """
    _app = app.Main()
    qtbot.addWidget(_app)
    target_path = tmp_path / "template.xlsx"
    with patch.object(app, "choose_file",
                      return_value=target_path):
        _app.open_template()

    # print(target_path)
    assert target_path.exists()
    assert target_path.stat().st_size > 10000 and target_path.stat().st_size < 20000
    assert len(mock_run) == 1
    call = mock_run[0][0][0]
    assert call[0] == "xdg-open"
    assert call[1] is target_path
