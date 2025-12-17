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
from pathlib import Path

import pytest
from sqlalchemy import MetaData, Table, Column, String, create_engine, update

from import_dkv2_qt.convert import SqlMapper
from import_dkv2_qt.utils.error import WrongVersion


@pytest.fixture
def plain_dkv2(tmp_path):
    "Provides plain DKV2 file."
    orig_file = Path(__file__).parent / "data" / "plain.dkdb"
    (tmp_path / "data").mkdir()
    target_file = tmp_path / "data" / "plain.dkdb"
    shutil.copy2(orig_file, target_file)

    # Return the path to the temporary data file
    return target_file


def _set_version(filename, version: str):
    """Set a different version in this file.
    """
    engine = create_engine(f"sqlite:///{filename.absolute()}", echo=False)
    metadata_obj = MetaData()
    meta = Table(
        "Meta",
        metadata_obj,
        Column("Name", String),
        Column("Wert", String),
    )
    stmt = (
        update(meta)
        .where(meta.c.Name == "Version")
        .values(Wert=version)
    )
    # print(stmt)
    with engine.begin() as conn:
        conn.execute(stmt)


def test_version_check(plain_dkv2):  # pylint: disable=redefined-outer-name
    """Test if the version is checked correctly.
    """
    # Unmodified.
    SqlMapper(plain_dkv2).check_db()

    # Change to unsupported versions.
    _set_version(plain_dkv2, "15")
    with pytest.raises(WrongVersion) as err:
        SqlMapper(plain_dkv2).check_db()
    assert err.value.main_text.startswith(
        "Die DKV2-Datenbank scheint keine der erwarteten Versionen zu haben: 15\n")

    _set_version(plain_dkv2, "17")
    with pytest.raises(WrongVersion) as err:
        SqlMapper(plain_dkv2).check_db()
    assert err.value.main_text.startswith(
        "Die DKV2-Datenbank scheint keine der erwarteten Versionen zu haben: 17\n")

    _set_version(plain_dkv2, "")
    with pytest.raises(WrongVersion) as err:
        SqlMapper(plain_dkv2).check_db()
    assert err.value.main_text.startswith(
        "Die DKV2-Datenbank scheint keine der erwarteten Versionen zu haben: \n")
