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

"""Actually importing data into DKV2."""

import shutil
from datetime import date
from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.ext.automap import automap_base
from sqlalchemy.orm import Session

from .utils import xlsx
from .utils.error import DKVBaseError, NoVersion, WrongVersion

_VERSIONS_OK = {  # Should work for these versions.
    "16",
}


def import_to_dkv2(xlsx_filename: Path | str, dkv2_orig: Path | str, dkv2_new: Path | str):
    """Import the ``data`` into the DKV 2 database in ``filename_dkv2``.

    Parameters
    ----------

    xlsx_filename: Path | str
      Filename of the XLSX file with the data.  Will be parsed by ``xlsx.read()``.

    dkv2_orig: Path | str
      Filename of the original DKV2 Sqlite file.  Will not be changed.

    dkv2_new: Path | str
      Filename of the new Sqlite file, in which DKV2's data shall b4b stored.
    """

    if isinstance(xlsx_filename, str):
        xlsx_filename = Path(xlsx_filename)
    if isinstance(dkv2_orig, str):
        dkv2_orig = Path(dkv2_orig)
    if isinstance(dkv2_new, str):
        dkv2_new = Path(dkv2_new)

    data = xlsx.read(xlsx_filename)

    shutil.copy2(dkv2_orig, dkv2_new)

    sql_mapper = SqlMapper(dkv2_new)
    sql_mapper.import_data(data)


class SqlMapper:

    def __init__(self, filename: Path):
        """
        Parameters
        ----------

        filename: Path
          Filename of the DKV2 data file.
        """
        self._engine = create_engine(f"sqlite:///{filename.absolute()}", echo=False)

        Base = automap_base()
        Base.prepare(autoload_with=self._engine)
        self.Kreditor = Base.classes.Kreditoren
        self.Vertrag = Base.classes.Vertraege
        self.Buchung = Base.classes.Buchungen

        for MappedClass in (self.Kreditor, self.Vertrag, self.Buchung):
            MappedClass.__table__.c.id.autoincrement = True
            MappedClass.__table__.c.id.nullable = False

    def import_data(self, data: list[dict]) -> None:
        """Import the given data into the SQL database.

        Parameters
        ----------
        data : list[dict]

        """
        self.check_db()
        with Session(self._engine) as sess:
            for el_data in data:
                objects = self._build_objects(el_data)
                sess.add_all(objects)
            sess.commit()

    def check_db(self):
        """Check if the configured database can be worked with, return status information.

        # Returns
        # -------

        # out: dict[str, int]
        #   The last used IDs.  One entry for each of:
        #   - ``Kreditoren``
        #   - ``Vertraege``
        #   - ``Buchungen``
        """

        Base = automap_base()
        Base.prepare(self._engine)
        Meta = Base.classes.Meta

        with Session(self._engine) as sess:
            stmt = select(Meta).where(Meta.Name == "Version")
            version_row = sess.scalar(stmt)
            if version_row is None:
                raise NoVersion()
            # version_row is an instance of Meta; access column as attribute
            if version_row.Wert not in _VERSIONS_OK:
                raise WrongVersion(version_row.Wert, _VERSIONS_OK)

    def _build_objects(self, data: dict) -> list:
        """Build all ORM objects from the data.

        Returns
        -------
        out: tuple[self.Kreditor, int]
          The created Kreditor, and its ID (from ``data``, not the database).
        """
        result = []
        data_copy = data.copy()
        kred_id = data_copy.pop("id_kreditor")
        contracts = data_copy.pop("contracts")
        kreditor = self.Kreditor(**data_copy)
        result.append(kreditor)
        for contract in contracts:
            # Vertrag
            contract = contract.copy()
            if not (cred_id := contract.pop("KreditorId")) == kred_id:
                raise DKVBaseError(main_text=(f"Falsche Kreditor:innen-ID: {cred_id}.\n\n"
                                              "Vertragsdaten:\n`{contract!s}`"),
                                   title="Kreditor:innen-ID")
            importjahr = contract.pop("Importjahr")
            saldo = contract.pop("Saldo")
            vertrag = self.Vertrag(**contract)
            vertrag.kreditoren = kreditor
            if vertrag.ZSatz == 0:
                vertrag.thesaurierend = 3
            else:
                if vertrag.thesaurierend:
                    vertrag.thesaurierend = 1
                else:
                    vertrag.thesaurierend = 0
            result.append(vertrag)

            # Buchungen: Einzahlung + Zinsbuchung
            buchungsdatum = date(importjahr-1, 12, 30)
            einzahlung = self.Buchung(vertraege=vertrag,
                                      Datum=buchungsdatum,
                                      BuchungsArt=1,  # magic number, see documentation
                                      Betrag=vertrag.Betrag,
                                      )
            result.append(einzahlung)
            buchungsdatum = date(importjahr-1, 12, 31)
            zins_akkumulation = self.Buchung(vertraege=vertrag,
                                             Datum=buchungsdatum,
                                             BuchungsArt=8,  # magic number, see documentation
                                             Betrag=saldo-vertrag.Betrag,
                                             )
            result.append(zins_akkumulation)
        return result
