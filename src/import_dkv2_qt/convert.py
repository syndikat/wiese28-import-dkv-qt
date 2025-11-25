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
        Base.prepare(self._engine, reflect=True)  # , only=["Kreditoren", "Vertraege", "Buchungen"])

        self.Kreditor = Base.classes.Kreditoren   # note: table name lower‑cased by default
        self.Vertrag = Base.classes.Vertraege
        self.Buchung = Base.classes.Buchungen
        # # reflect existing tables
        # metadata = MetaData()
        # metadata.reflect(self._engine, only=["Kreditoren", "Vertraege", "Buchungen"])
        # kreditoren_tbl = metadata.tables["Kreditoren"]
        # vertraege_tbl = metadata.tables["Vertraege"]
        # buchungen_tbl = metadata.tables["Buchungen"]

        # # ORM mapping, populate classes
        # mapper_registry = registry()

        # class Kreditor:
        #     pass
        # mapper_registry.map_imperatively(Kreditor, kreditoren_tbl)
        # self.Vertrag = mapper_registry.map_imperatively(type("Vertrag", (), {}), vertraege_tbl)
        # self.Buchung = mapper_registry.map_imperatively(type("Buchung", (), {}), buchungen_tbl)
        # self.Kreditor = Kreditor

    def import_data(self, data: list[dict]) -> None:
        """Import the given data into the SQL database.

        Parameters
        ----------
        data : list[dict]

        """
        with Session(self._engine) as sess:
            for el_data in data:
                el_dict = el_data.copy()
                el_id = el_dict.pop("id_kreditor")
                k = self.Kreditor(**el_dict)
                print(el_id)
                sess.add(k)
            sess.commit()

        from IPython import embed
        embed()
