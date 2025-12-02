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

import importlib.resources as pkg_res
import os
import subprocess
import sys
from pathlib import Path

from PyQt6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..convert import import_to_dkv2


def choose_file(caption: str, filt: str, save: bool = False) -> Path | None:
    """File dialog wrapper.

    Parameters
    ----------
    caption: str
      Caption for the dialog.

    filt: str
      Filter string. See https://doc.qt.io/qt-6/qfiledialog.html#details for details.

    save: bool, default=False
      If False (the default), the file must exist.  Otherwise, it is allowed to enter a new
      filename.
    """
    if save:
        fun = QFileDialog.getSaveFileName
    else:
        fun = QFileDialog.getOpenFileName
    f, _ = fun(None, caption, "", filt)
    return Path(f) if f else None


def open_like_doubleclick(file_path: Path) -> None:
    """Open the file at ``file_path`` as it was doubleclicked in a file browser.

    This function returns nearly immediately, the programm running the file runs in a separate
    process.

    Parameters
    ----------

    file_path: Path
      The file to be opened.
    """

    if not file_path.exists():
        raise FileNotFoundError(file_path)

    if sys.platform.startswith("win"):  # TODO: Untested
        # Windows
        os.startfile(str(file_path))

    elif sys.platform == "darwin":  # TODO Untested
        # macOS
        subprocess.run(["open", file_path], check=False)

    else:
        # Linux / other Unix (requires xdg-utils)
        subprocess.run(["xdg-open", file_path], check=False)


class Main(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("XLSX → DKV2")
        layout = QVBoxLayout(self)

        self.label_intro = QLabel(
            """
            Import von bestehenden DK-Veträgen nach DKV2.

            Ablauf:
            1. Excel-Vorlage speichern und öffnen (oberer Button).
            2. In diese Datei die Daten aus alten DK-Verträgen eingeben.
            3. Datei speichern.
            4. Mit dem zweiten Button diese Excel-Datei laden und DKV2-Datei auswählen, in die die
               Daten importiert werden sollen.
            """)
        self.btn_template = QPushButton("Excel-Vorlage speichern und öffnen")
        self.btn_import = QPushButton("Excel-Datei nach DKV2 importieren")
        layout.addWidget(self.label_intro)
        layout.addWidget(self.btn_template)
        layout.addWidget(self.btn_import)

        self.btn_template.clicked.connect(self.open_template)
        self.btn_import.clicked.connect(self.import_xlsx)

    def open_template(self):
        """Open the template XLSX file its default application."""
        res_dir = (pkg_res.files(__package__) / "../resources").resolve()
        xlsx_template = res_dir / "template.xlsx"

        target = choose_file(
            "Speicherort für die XLSX-Vorlagedatei",
            "Excel-Dateien (*.xlsx)",
            save=True)
        # print(target)
        if not target:
            return
        shutil.copy2(xlsx_template, target)
        open_like_doubleclick(target)

    def import_xlsx(self):
        """Open XLSX file, convert to structured data, open DKV2 Sqlite file, insert data there."""

        filename_xlsx = choose_file("XLSX-Datei mit den DK-Daten", "Excel-Datei (*.xlsx)")
        if not filename_xlsx:
            return

        dkv2_orig = choose_file(
            "DKV2 Datei, in die importiert werden soll", "DKV2 Dateien (*.dkdb)")
        if not dkv2_orig:
            return

        dkv2_new = choose_file("Neuer Name für die DKV2 Datei", "DKV2 Dateien (*.dkdb)", save=True)
        if not dkv2_new:
            return

        import_to_dkv2(filename_xlsx, dkv2_orig, dkv2_new)


class _FileChooser(QWidget):
    def __init__(self):
        """Choose: XLSX input, DKV2 original and DKV2 target file.
        """
        super().__init__()
        self.setWindowTitle("XLSX-Import nach DKV2")
        files = [
            {"label": "XLSX-Datei mit den DK-Daten",
             "type": "Excel-Datei (*.xlsx)"},
            {"label": "DKV2 Datei, in die importiert werden soll",
             "type": "DKV2-Datei (*.dkdb)"},
            {"label": "Neuer Name für die DKV2 Datei",
             "type": "DKV2-Datei (*.dkdb)"},
        ]
        # three line‑edits + browse buttons
        self.edits = []
        for file_meta in files:
            label = QLabel(file_meta["label"])
            edit = QLineEdit()
            # edit.setPlaceholderText("")
            edit.textChanged.connect(self._check_ready)
            btn = QPushButton("Auswählen")
            btn.setFixedWidth(30)
            btn.clicked.connect(lambda _, e=edit: self._browse(e))
            row = QHBoxLayout()
            row.addWidget(label)
            row.addWidget(edit)
            row.addWidget(btn)
            self.edits.append(edit)
            self.layout().addLayout(row) if self.layout() else None

        # OK button (disabled until all three edits are non‑empty)
        self.ok_btn = QPushButton("OK")
        self.ok_btn.setEnabled(False)
        self.ok_btn.clicked.connect(self._accept)

        # overall layout
        vbox = QVBoxLayout(self)
        for i in range(3):
            h = QHBoxLayout()
            h.addWidget(self.edits[i])
            browse = QPushButton("…")
            browse.setFixedWidth(30)
            browse.clicked.connect(lambda _, e=self.edits[i]: self._browse(e))
            h.addWidget(browse)
            vbox.addLayout(h)
        vbox.addWidget(self.ok_btn, alignment=Qt.AlignmentFlag.AlignRight)

    def _browse(self, edit: QLineEdit):
        file, _ = QFileDialog.getOpenFileName(self, "Select file")
        if file:
            edit.setText(file)

    def _check_ready(self):
        # enable OK only when every line‑edit contains a path that exists
        all_ok = all(Path(e.text()).exists() for e in self.edits)
        self.ok_btn.setEnabled(all_ok)

    def _accept(self):
        files = [e.text() for e in self.edits]
        print("Selected:", files)          # replace with your logic
        self.close()


def main(args: list = sys.argv) -> int:
    """Start the QApplication and show the main window, then return an exit code.

    Returns
    -------

    exit_code: int
    """
    app = QApplication(sys.argv)
    window = Main()
    window.show()

    return app.exec()
