#!/usr/bin/env python3

# import-dkv2-qt - Direktkredit-Daten nach DKV2 importieren aus XLSX- oder ODS-Dateien.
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

import argparse
import sys

from pathlib import Path

from .convert import import_to_dkv2
from .gui.app import main as gui_main


def parse_arguments():
    parser = argparse.ArgumentParser(description="Daten über XLSX nach DKV2 importieren.")
    subparsers = parser.add_subparsers(help="Kurzkommandos", dest="action")
    # create the parser for the "import" command
    parser_import = subparsers.add_parser(
        "import", help="""
        Direkter Import über die Kommandozeile (ohne GUI).
        Bitte `import -h` eingeben für mehr Hilfe.""")

    parser_import.add_argument("--xlsx", "-x", required=True, help="Die XLSX-Datei mit den Daten")
    parser_import.add_argument("--dkv2", "-d", required=True,
                               help="Die DKV2-Datei.  Wird nicht verändert.")
    parser_import.add_argument(
        "--output", "-o", required=True,
        help="""Dateiname für die neue DKV2-Datei, in die die Daten geschrieben werden sollen.
        ACHTUNG: Wenn diese Datei bereits existiert, wird sie überschrieben!""")

    return parser.parse_args()


def main():
    args = parse_arguments()
    if not args.action:
        sys.exit(gui_main())
    elif args.action == "import":
        import_to_dkv2(xlsx_filename=Path(args.xlsx),
                       dkv2_orig=Path(args.dkv2),
                       dkv2_new=Path(args.output))


if __name__ == "__main__":
    main()
