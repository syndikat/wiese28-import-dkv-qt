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
from pathlib import Path

from sqlalchemy import create_engine, MetaData, Table, select, insert
from sqlalchemy.ext.automap import automap_base

from sqlalchemy.orm import Session, registry

from .utils import xlsx

_VERSIONS_OK = {  # Should work for these versions.
    "16",
}


def import_to_dkv2(xlsx_filename: Path, dkv2_orig: Path, dkv2_new: Path):
    """Import the ``data`` into the DKV 2 database in ``filename_dkv2``.

    Parameters
    ----------

    xlsx_filename: Path
      Filename of the XLSX file with the data.  Will be parsed by ``xlsx.read()``.

    dkv2_orig: Path
      Filename of the original DKV2 Sqlite file.  Will not be changed.

    dkv2_new: Path
      Filename of the new Sqlite file, in which DKV2's data shall b4b stored.
    """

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
        Base.prepare(autoload_with=self._engine, reflect=True)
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
        kreds = []
        with Session(self._engine) as sess:
            for el_data in data:
                kred, kred_id = self._build_Kreditor(el_data)
                kreds.append(kred)
            sess.add_all(kreds)
            sess.commit()

        from IPython import embed
        embed()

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
        Base.prepare(self._engine, reflect=True)
        Meta = Base.classes.Meta
        # from IPython import embed
        # embed()

        # LastIDs = Base.classes.sqlite_sequence
        # result = {
        #     "Kreditoren": 0,
        #     "Vertraege": 0,
        #     "Buchungen": 0,
        # }
        with Session(self._engine) as sess:
            stmt = select(Meta).where(Meta.Name == "Version")
            version_row = sess.scalar(stmt)
            if version_row is None:
                raise ValueError("Could not find version of database.")
            # version_row is an instance of Meta; access column as attribute
            if version_row.Wert not in _VERSIONS_OK:
                raise ValueError("Database does not have one of the expected versions.")

            # for name in result.keys():
            #     stmt = select(LastIDs).where(LastIDs.name == name)
            #     if row := sess.scalar(stmt):
            #         result[name] = row.seq

        # from IPython import embed
        # embed()

    def _build_Kreditor(self, data: dict) -> tuple[object, int]:
        """Build a ``self.Kreditor`` from the data.  Also returns the given ID.

        Returns
        -------
        out: tuple[self.Kreditor, int]
          The created Kreditor, and its ID (from ``data``, not the database).
        """
        data_copy = data.copy()
        kred_id = data_copy.pop("id_kreditor")
        kreditor = self.Kreditor(**data_copy)

        return (kreditor, kred_id)
