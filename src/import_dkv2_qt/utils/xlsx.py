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

"""XLSX utils.

Important functions
-------------------

read
====

Read an XLSX file, returns a list of dicts.  Each dict represents a creditor, possibly with
contracts.

"""

from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any

from openpyxl import Cell, Workbook, load_workbook
from openpyxl.utils import get_column_letter


# The data model as nested dicts.  sheetname > columnname > type information
_DATA_MODEL = {
    "DK-Gebende": {
        "id_kreditor": {"type": int},
        "Vorname": {"type": str},
        "Nachname": {"type": str},
        "Strasse": {"type": str},
        "Plz": {"type": str},
        "Stadt": {"type": str},
        "Land": {"type": str},
        "Telefon": {"type": str},
        "Email": {"type": str},
        "Anmerkung": {"type": str},
        "Kontakt": {"type": str},
        "Buchungskonto": {"type": str},
        "IBAN": {"type": str},
        "BIC": {"type": str},
    },
    "DK-Verträge": {
        "KreditorId": {"type": int},
        "Kennung": {"type": str},
        "Anmerkung": {"type": str},
        "ZSatz": {"type": float},
        "Betrag": {"type": "currency"},
        "thesaurierend": {"type": bool},
        "Vertragsdatum": {"type": date},
        "Kfrist": {"type": int},
        "LaufzeitEnde": {"type": date},
        "Importjahr": {"type": int},
        "Saldo": {"type": "currency"},
    }
}


def read(filename: str | Path) -> list[dict]:
    """Read an XLSX file.

    Returns
    -------
    out: list[dict]
      List of dicts, which represent a creditor.  Each ``creditor["contracts"]`` is a list of
      contract data.
    """
    workbook = load_workbook(filename)
    result = []
    for creditor_dict in CreditorIterator(workbook):
        if creditor_dict["id_kreditor"] is None:
            break
        result.append(creditor_dict)

    # print (result)
    # from IPython import embed
    # embed()
    return result


class CreditorIterator:
    def __init__(self, workbook: Workbook):
        self._workbook = workbook
        self._ws_creditor = workbook.get_sheet_by_name("DK-Gebende")
        self._ws_contract = workbook.get_sheet_by_name("DK-Verträge")
        self._last_row = 0

    def __iter__(self):
        return self

    def __next__(self):
        """Yield the next Creditor."""
        idx = self._last_row + 1
        # Skip rows with content in first (hidden) column.
        while self._ws_creditor[f"A{idx}"].value:
            idx += 1
        print(idx)
        self._last_row = idx
        result = {}
        for name, content in _DATA_MODEL["DK-Gebende"].items():
            col = self._get_column(sheetname="DK-Gebende", name=name)
            pos = f"{col}{idx}"
            result[name] = self.cast(self._ws_creditor[pos], content["type"])
        return result

    @lru_cache(maxsize=2000)
    def _get_column(self, sheetname: str, name: str) -> str:
        """Return the correct column letter for this key.
        """
        ws = self._workbook.get_sheet_by_name(sheetname)

        # Find header row.
        col1 = ws[f"A1:A{ws.max_row}"]
        hrow = None
        for cell in col1:
            if cell[0].value == "HEADER":
                hrow = cell[0].row
        if hrow is None:
            raise ValueError("Could not find row with 'HEADER' in first cell.")

        # Find matching column
        row = ws[f"B{hrow}:{get_column_letter(ws.max_column)}{hrow}"]
        # print(f"Searching for {name} in row: {hrow}")
        # print(f"B{hrow}:{get_column_letter(ws.max_column)}{hrow}")
        for cell in row[0]:
            print(cell.value)
            if name == cell.value:
                return get_column_letter(cell.column)
        raise ValueError(f"Name '{name}' not found in sheet '{sheetname}'.")

    @staticmethod
    def cast(cell: Cell, typ: object) -> Any:
        """Cast the cell's content to the specified type.

        Empty cells always return None.

        Parameters
        ----------
        cell : Cell
          Cell whose content shall be cast.

        typ: object
          The type to cast to.


        Returns
        -------
        out : Any
          The value, cast into the matching type.
        """
        value = cell.value

        # Simple cases.
        if value is None:
            return value
        if isinstance(value, typ):
            return value

        # "Normal" casting.
        if typ in {int, float, str}:
            return typ(value)

        # Special cases.
        if typ == date:
            pass
        elif typ == "currency":
            pass
        raise ValueError(f"Wrong type of data in cell {cell}. Value: {value}, type: {typ}")
