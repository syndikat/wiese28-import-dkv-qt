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

import json
import shutil
from pathlib import Path
from typing import Any

import pytest
from openpyxl import load_workbook


from import_dkv2_qt.utils import error, xlsx


@pytest.fixture
def tmp_xlsx(tmp_path: Path):
    """Provide a new xlsx file."""
    orig_file = Path(__file__).parent / "data" / "import.xlsx"
    (tmp_path / "data").mkdir()
    target_file = tmp_path / "data" / "import.xlsx"
    shutil.copy2(orig_file, target_file)

    return XLSX(target_file)


class XLSX:
    def __init__(self, path: Path):
        """XLSX file handling, made convenient."""
        self.path = path
        self._reload()

    def _reload(self):
        self.handler = xlsx.XLSXHandler(self.path)
        self.workbook = load_workbook(self.path)

    def convert(self) -> list[dict]:
        """Convert the given XLSX into a list of dicts."""
        return self.handler.get_DKV2()

    def cast_cell(self, sheet_name: str, pos: str) -> Any:
        """Cast the specified cell to its target type."""
        sheet = self.workbook[sheet_name]
        cell = sheet[pos]
        return xlsx.XLSXHandler.cast(cell)

    def set_cell(self, sheet_name: str, pos: str, value):
        """Cast the specified cell to its target type."""
        sheet = self.workbook[sheet_name]
        sheet[pos] = value
        self.workbook.save(self.path)
        self._reload()


class TestXLSX:
    """Test XLSX handling."""

    def test_convert_default(self, tmp_xlsx):
        """Test if importing an XLSX works at all."""
        result = tmp_xlsx.convert()
        expected = """[
  {
    "id_kreditor": 1,
    "Vorname": "Vorname1",
    "Nachname": "Nachname1",
    "Strasse": null,
    "Plz": null,
    "Stadt": null,
    "Land": null,
    "Telefon": null,
    "Email": "meinemail@example.com",
    "Anmerkung": null,
    "Kontakt": null,
    "Buchungskonto": null,
    "IBAN": "DE1234567890",
    "BIC": null,
    "contracts": [
      {
        "KreditorId": 1,
        "Kennung": "01",
        "Anmerkung": null,
        "ZSatz": 50,
        "Betrag": 1000000,
        "thesaurierend": true,
        "Vertragsdatum": "2024-01-01",
        "Kfrist": 6,
        "LaufzeitEnde": null,
        "Importjahr": 2025,
        "Saldo": 1020000
      },
      {
        "KreditorId": 1,
        "Kennung": "02",
        "Anmerkung": null,
        "ZSatz": 0,
        "Betrag": 2000000,
        "thesaurierend": null,
        "Vertragsdatum": "2024-05-01",
        "Kfrist": -1,
        "LaufzeitEnde": "2026-06-01",
        "Importjahr": 2025,
        "Saldo": 2000000
      }
    ]
  },
  {
    "id_kreditor": 2,
    "Vorname": "VN2",
    "Nachname": "NN2",
    "Strasse": null,
    "Plz": null,
    "Stadt": null,
    "Land": null,
    "Telefon": null,
    "Email": "nummer2@example.info",
    "Anmerkung": null,
    "Kontakt": null,
    "Buchungskonto": null,
    "IBAN": "DE987654321",
    "BIC": null,
    "contracts": [
      {
        "KreditorId": 2,
        "Kennung": "03",
        "Anmerkung": null,
        "ZSatz": 10,
        "Betrag": 3000000,
        "thesaurierend": null,
        "Vertragsdatum": "2024-01-01",
        "Kfrist": 18,
        "LaufzeitEnde": null,
        "Importjahr": 2025,
        "Saldo": 3000000
      }
    ]
  }
]"""
        assert json.dumps(result, indent=2, default=str) == expected

    def test_unique_kreditor(self, tmp_xlsx):
        """Exception should be raised if Kreditor is not unique."""
        tmp_xlsx.set_cell("DK-Gebende", "C5", "Vorname1")
        tmp_xlsx.set_cell("DK-Gebende", "D5", "Nachname1")
        with pytest.raises(error.KreditorNotUnique) as exc:
            tmp_xlsx.convert()
        exc = exc.value
        assert exc.ids == [1, 2]
        assert exc.main_text.endswith("Dopplungen:\n\n1, 2")

