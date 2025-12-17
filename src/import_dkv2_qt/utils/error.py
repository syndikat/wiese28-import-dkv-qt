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

"""Errors and exceptions."""

from typing import Optional


class DKVBaseError(BaseException):
    """Base class for all exceptions here."""
    def __init__(self, main_text: Optional[str] = None, title: Optional[str] = None):
        """Basic constructor."""
        super().__init__(main_text)
        self.title = title
        self.main_text = main_text


class FileNotFound(DKVBaseError):
    """If a file can not be found."""
    def __init__(self, file_path: str):
        """Initialization."""
        super().__init__()
        self.title = "Datei existiert nicht"
        self.main_text = f"Konnte diese Datei nicht finden:\n\n`{str(file_path)}`"


class NoVersion(DKVBaseError):
    """Could not find version of database."""
    def __init__(self):
        """Constructor."""
        super().__init__()
        self.title = "Keine Datenbankversion"
        self.main_text = "Konnte keine Versionsangabe in der DKV2-Datenbank finden."


class WrongVersion(DKVBaseError):
    """Database does not have one of the expected versions."""
    def __init__(self, version: str, allowed: Optional[list[str]] = None):
        """Constructor."""
        super().__init__()
        self.title = "Falsche Datenbankversion"
        self.main_text = \
            f"Die DKV2-Datenbank scheint keine der erwarteten Versionen zu haben: {version}"
        if allowed:
            self.main_text += f"\n\nDiese Versionen sollten funktionieren:\n{', '.join(allowed)}"

class KreditorNotUnique(DKVBaseError):
    """Kreditors must be unique."""
    def __init__(self, ids: list):
        """Constructor."""
        super().__init__()
        self.ids = ids
        ids = [str(x) for x in ids]
        self.title = "Mehrfache Kreditgeber:innen"
        self.main_text = (
            "Kreditgeber:innen dürfen nur einfach vorkommen.  "
            "Bei den folgenden IDs kommt es allerdings zu Dopplungen:\n\n"
        ) + ", ".join(ids)
