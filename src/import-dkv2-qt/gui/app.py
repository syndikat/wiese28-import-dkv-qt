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

"""The main app of import-dkv2-qt."""

import sys
from pathlib import Path

from PyQt6.QtWidgets import (
    QApplication,
    QWidget,
    QVBoxLayout,
    QPushButton,
    QFileDialog,
    QMessageBox,
)


def choose_file(caption: str, filt: str) -> Path | None:
    f, _ = QFileDialog.getOpenFileName(None, caption, "", filt)
    return Path(f) if f else None


def import_to_dkv2(xlsx: Path, dkv2: Path):
    # placeholder for actual import logic
    QMessageBox.information(
        None, "Import", f"Importing {xlsx.name} → {dkv2.name}"
    )


class Main(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("XLSX → DKV2")
        layout = QVBoxLayout(self)

        self.btn_template = QPushButton("Open XLSX Template")
        self.btn_filled = QPushButton("Load Filled XLSX → DKV2")
        layout.addWidget(self.btn_template)
        layout.addWidget(self.btn_filled)

        self.btn_template.clicked.connect(self.open_template)
        self.btn_filled.clicked.connect(self.load_filled)

    def open_template(self):
        f = choose_file("Select template", "Excel Files (*.xlsx)")
        if f:
            QMessageBox.information(self, "Template", f"Opened {f.name}")

    def load_filled(self):
        xlsx = choose_file("Select filled XLSX", "Excel Files (*.xlsx)")
        if not xlsx:
            return
        dkv2 = choose_file("Select DKV2 file", "DKV2 Files (*.dkv2)")
        if dkv2:
            import_to_dkv2(xlsx, dkv2)


def main(args: list = sys.argv) -> int:
    """Start the QApplication and show the main window, then return an exit code.

    Returns
    -------

    exit_code: int
    """
    app = QApplication(sys.argv)
    Main().show()

    return app.exec()
