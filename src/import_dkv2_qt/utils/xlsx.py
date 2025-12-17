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

import json
from openpyxl.utils import get_column_letter
from datetime import date, datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

from openpyxl import Workbook, load_workbook
from openpyxl.cell.cell import Cell

from .error import DKVBaseError, KreditorNotUnique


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
    handler = XLSXHandler(filename)
    result = handler.get_DKV2()
    return result


class XLSXHandler:
    def __init__(self, filename: str | Path):
        self._workbook: Workbook = load_workbook(filename)

    def get_DKV2(self) -> list[dict]:
        """Extract the data contained in the XLSX file."""
        kreditoren: list[dict] = []
        # TODO Replace verträge by dict[list[dict]], where the first key is the Kreditor ID.
        verträge: list[dict] = []

        # 1. Iterate over all sheets, convert and gather data.
        sheets = [
            {"sheet_name": "DK-Gebende", "target": kreditoren},
            {"sheet_name": "DK-Verträge", "target": verträge},
        ]

        for sheet_meta in sheets:
            sheet_name, target = sheet_meta["sheet_name"], sheet_meta["target"]

            sheet = self._workbook[sheet_name]

            for idx in range(1, sheet.max_row + 1):
                # Skip rows with content in first (hidden) column.  Data rows have empty cells in
                # the first column.
                if sheet[f"A{idx}"].value:
                    continue
                row_data = {}

                for name, content in _DATA_MODEL[sheet_name].items():
                    col = self._get_column(sheetname=sheet_name, name=name)
                    pos = f"{col}{idx}"
                    row_data[name] = self.cast(sheet[pos], content["type"])
                    if name == "ZSatz" and row_data[name] is not None:
                        row_data[name] = int(round(row_data[name] * 10000))
                # Skip lines without ID.
                if row_data.get("id_kreditor") is None and row_data.get("KreditorId") is None:
                    # But only if everything is None.
                    if all(x is None for x in row_data.values()):
                        continue
                    raise DKVBaseError(
                        title="Fehlende Kreditor:innen-ID",
                        main_text=("Fehlende Kreditor:innen-ID in dieser Zeile:\n\n```"
                                   + json.dumps(row_data, indent=2) + "\n```")
                    )
                target.append(row_data)

        # 2. Attach Verträge to Kreditoren.
        to_delete = []
        ids_seen = set()
        for kred in kreditoren:
            k_id = kred["id_kreditor"]
            if k_id in ids_seen:
                raise DKVBaseError(
                    title="Kreditor:innen-ID nicht eindeutig",
                    main_text=f"Diese Kreditor:innen-ID ist nicht eindeutig: `{k_id}`")
            ids_seen.add(k_id)
            kred["contracts"] = []
            for vertrag in verträge:
                if vertrag["KreditorId"] == k_id:
                    to_delete.append(vertrag)
                    kred["contracts"].append(vertrag)
        for item in to_delete:
            verträge.remove(item)
        if verträge:
            raise DKVBaseError(
                title="Nicht zuordenbare Verträge",
                main_text=("Diese Verträge konnten keinen Kreditor:innen zugeordnet werden:\n\n"
                           + "\n".join(f"KreditorId: `{vertrag['KreditorId']}`"
                                       + f"\tKennung: `{vertrag['Kennung']}`"
                                       for vertrag in verträge))
            )

        self.sanity_check(kreditoren)

        # Return enriched Kreditoren.
        return kreditoren

    @lru_cache(maxsize=2000)
    def _get_column(self, sheetname: str, name: str) -> str:
        """Return the correct column letter for this key.
        """
        ws = self._workbook[sheetname]

        # Find header row.
        col1 = ws[f"A1:A{ws.max_row}"]
        hrow = None
        for cell in col1:
            if cell[0].value == "HEADER":
                hrow = cell[0].row
        if hrow is None:
            raise DKVBaseError(
                title="Formatfehler",
                main_text="Konnte Titelzeile mit `HEADER` in der ersten Zelle nicht finden.")

        # Find matching column
        row = ws[f"B{hrow}:{get_column_letter(ws.max_column)}{hrow}"]
        # print(f"Searching for {name} in row: {hrow}")
        # print(f"B{hrow}:{get_column_letter(ws.max_column)}{hrow}")
        for cell in row[0]:
            # print(cell.value)
            if name == cell.value:
                return get_column_letter(cell.column)
        raise DKVBaseError(
            title="XLSS-Fehler",
            main_text=f"Konnte Spalte `{name}` nicht finden im Arbeitsblatt `{sheetname}`."
        )

    @staticmethod
    def cast(cell: Cell, typ: object) -> Any:
        """Cast the cell's content to the specified type.

        Empty cells always return None.

        Parameters
        ----------
        cell : Cell
          Cell whose content shall be cast.

        typ: object
          The type to cast to.  Known types are:
          - int, float, str: Simple casting
          - bool:
            - ``None``, 0, "Nein", "Falsch", "no", "False" (all case insensitive) -> ``False``
            - 1, "ja", "WAHR", "yes", "True" (all case insensitive) -> ``True``
            - everything else raises an error
          - ``datetime.date``: Parsing to a date object
          - "currency": Input should be interpretable as a real numeric, result is an integer,
            representing 1/100 units of a currency.  For example, `1.23` will be returned as
            ``123``.

        Returns
        -------
        out : Any
          The value, cast into the matching type.
        """
        value = cell.value
        cast_error = DKVBaseError(
            title="Konvertierung fehlgeschlagen",
            main_text=(
                f"Konvertierung nach `{typ!s}` fehlgeschlagen für Zelle `{cell.coordinate!s}`:\n"
                f"Wert ist: `{value!s}`")
        )

        # Simple cases.
        if value is None:
            return value
        if isinstance(typ, type) and isinstance(value, typ):
            if typ is not date:
                return value

        # "Normal" casting.
        if typ in {float, str}:
            return typ(value)

        # Slightly more error handling for integers.
        if typ is int:
            if isinstance(value, int):
                return value
            cast_float = float(value)
            rounded = round(cast_float)
            if rounded != cast_float:
                raise cast_error
            return rounded

        # Special cases.
        if typ is date:
            if type(value) is date:
                return value
            if isinstance(value, datetime):
                return date(value.year, value.month, value.day)
            if isinstance(value, str):
                # We only try ISO 8601 and German.
                try:
                    return date.fromisoformat(value)
                except ValueError:
                    pass
                try:
                    value = datetime.strptime(value, "%d.%m.%Y")  # German
                    return date(value.year, value.month, value.day)
                except ValueError:
                    pass
            raise cast_error
        if typ is bool:
            if isinstance(value, bool):
                return value
            if value is None:
                return False
            if isinstance(value, (float, int)):
                if value == 0:
                    return False
                if value == 1:
                    return True
                raise cast_error
            if isinstance(value, str):
                if value.lower() in {"nein", "falsch", "no", "false", "false()", "=false()"}:
                    return False
                if value.lower() in {"ja", "wahr", "yes", "true", "true()", "=true()"}:
                    return True
                raise cast_error
            raise cast_error
        if typ == "currency":
            # Decimal representation should have only about 2 digits after the dot.
            value = float(value) * 100
            difference = value - round(value)
            if abs(difference) > 0.1:
                raise cast_error
            return round(value)

        raise cast_error

    def sanity_check(self, kreditoren: list[dict]):
        """Check if the content looks plausible.  Raise error if not."""

        # Kreditoren unique?
        checked: dict[set, int] = {}
        duplicates = set()
        for kreditor in kreditoren:
            uniq_cols = (kreditor["Vorname"],
                         kreditor["Nachname"],
                         kreditor["Strasse"],
                         kreditor["Stadt"],
                         )
            if uniq_cols in checked:
                duplicates.add(kreditor["id_kreditor"])
                duplicates.add(checked[uniq_cols])
            else:
                checked[uniq_cols] = kreditor["id_kreditor"]
        if duplicates:
            raise KreditorNotUnique(ids=list(duplicates))
