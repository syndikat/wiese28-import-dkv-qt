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

from pathlib import Path

from sqlalchemy import create_engine, MetaData, Table, select, insert
from sqlalchemy.orm import Session, registry


def import_to_dkv2(data: list[dict], filename_dkv2: Path):
    """Import the ``data`` into the DKV 2 database in ``filename_dkv2``.

    Parameters
    ----------

    data: list[dict]
      Data, as created by ``xlsx.read()``.

    filename_dkv2: Path
      Filename of the Sqlite file, in which DKV2's data is stored.
    """
    sql_mapper = SqlMapper(filename_dkv2)


class SqlMapper:

    def __init__(self, filename: Path):
        """
        Parameters
        ----------

        filename: Path
          Filename of the DKV2 data file.
        """
        self._engine = create_engine(
            f"sqlite:///{filename.absolute}", echo=False)

        # reflect existing tables
        metadata = MetaData()
        metadata.reflect(self._engine, only=["Kreditoren", "Vertraege", "Buchungen"])
        kreditoren_tbl = metadata.tables["Kreditoren"]
        vertraege_tbl = metadata.tables["Vertraege"]
        buchungen_tbl = metadata.tables["Buchungen_Tbl"]

        # ORM mapping
        mapper_registry = registry()

        # class Kreditor:
        #     pass

        # class Vertrag:
        #     pass

        # class Buchung:
        #     pass

        Kreditor = mapper_registry.map_imperatively(type("Kreditor", (object,), {}), kreditoren_tbl)
        Vertrag = mapper_registry.map_imperatively(type("Vertrag", (object,), {}), vertraege_tbl)
        Buchung = mapper_registry.map_imperatively(type("Buchung", (object,), {}), buchungen_tbl)
        from IPython import embed
        embed()
