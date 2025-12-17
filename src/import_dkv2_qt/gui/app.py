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
import re
import shutil
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..convert import import_to_dkv2
from ..utils.error import DKVBaseError, FileNotFound
from .notice import handle_exception, ErrorDialog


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
    filename, _ = fun(None, caption, "", filt)
    return Path(filename) if filename else None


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
        raise FileNotFound(file_path)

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
    "The main window."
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
        if not target:
            return
        shutil.copy2(xlsx_template, target)
        open_like_doubleclick(target)

    def import_xlsx(self):
        """Open XLSX file, convert to structured data, open DKV2 Sqlite file, insert data there."""

        file_chooser = _FilesChooser(self)
        result = file_chooser.exec()
        if not result:
            return
        files = [editline.text() for editline in file_chooser.chosen]

        try:
            import_to_dkv2(xlsx_filename=files[0],
                           dkv2_orig=files[1],
                           dkv2_new=files[2])
            msg = QMessageBox()
            msg.setIcon(QMessageBox.Icon.Information)
            msg.setWindowTitle("DKV2-Import erfolgreich")
            msg.setText("Der Import nach DKV2 scheint erfolgreich funktioniert zu haben.\n\n"
                        "Du findest die gespeicherte Datei hier:\n\n"
                        + files[2])
            msg.setStandardButtons(QMessageBox.StandardButton.Ok)
            msg.exec()
        except DKVBaseError as exc:
            ErrorDialog(exc).exec()


class _FilesChooser(QDialog):
    def __init__(self, parent):
        """Choose: XLSX input, DKV2 original and DKV2 target file.
        """
        super().__init__(parent)
        self.setWindowTitle("XLSX-Import nach DKV2")
        files = [
            {"label": "XLSX-Datei mit den DK-Daten",
             "type": "Excel-Datei (*.xlsx)",
             "save": False,
             },
            {"label": "DKV2 Datei, in die importiert werden soll",
             "type": "DKV2-Datei (*.dkdb)",
             "save": False,
             },
            {"label": "Name für die neue DKV2 Datei",
             "type": "DKV2-Datei (*.dkdb)",
             "save": True,
             },
        ]

        # Overall layout: Main part, plus confirmation button below.
        # three line‑edits + browse buttons
        vbox = QVBoxLayout(self)
        intro_label = QLabel("""
        Import aus XLSX nach DKV2:

        Bitte 3 Dateien auswählen:
        1. The XLSX-Datei mit den Direktkreditdaten, die nach DKV2 importiert werden sollen.  Als
        Vorlage sollte die XLSX-Datei verwendet werden, die im vorherigen Fenster mit dem ersten
        Knopf angelegt werden kann.
        2. Eine bestehende DKV2-Datei, in die Daten importiert werden sollen. Wenn du noch keine
        solche Datei hast, einfach einmal DKV2 aufrufen und "Datenbank > Wechseln..." aufrufen.
        Diese Datei selbst wird nicht verändert.
        3. Der Dateiname der DKV2-Datei, die geschrieben werden soll. Hier kannst du auch einen
        beliebigen Dateinamen eingeben. Wenn die Datei noch nicht existiert, wird sie angelegt.
        """)
        vbox.addWidget(intro_label)
        self.chosen = []  # This holds the selected file names.
        main_layout = QGridLayout()
        for row, file_meta in enumerate(files):
            label = QLabel(file_meta["label"])
            edit = QLineEdit()
            edit.textChanged.connect(self._check_ready)
            edit.setMinimumSize(240, 0)
            edit.setEnabled(False)
            file_btn = self.FileChooseButton(file_meta, edit)
            main_layout.addWidget(label, row, 0)
            main_layout.addWidget(edit, row, 1)
            main_layout.addWidget(file_btn, row, 2)
            self.chosen.append(edit)
        vbox.addLayout(main_layout)

        # Bottom: Cancel and OK buttons
        hbox = QHBoxLayout()
        self._cancel_btn = QPushButton("Abbrechen")
        self._cancel_btn.clicked.connect(self.reject)
        # OK button (disabled until all three edits are non‑empty)
        self._ok_btn = QPushButton("Datenimport mit diesen Dateien durchführen", self)
        self._ok_btn.setEnabled(False)
        self._ok_btn.clicked.connect(self.accept)
        hbox.addStretch()
        hbox.addWidget(self._cancel_btn)
        hbox.addStretch()
        hbox.addWidget(self._ok_btn, alignment=Qt.AlignmentFlag.AlignRight)
        vbox.addLayout(hbox)

    class FileChooseButton(QPushButton):
        "Customized PushButton"
        def __init__(self, file_meta: dict, line_edit: QLineEdit):
            """A PushButton which opens a matching file dialog.

Parameters
----------
file_meta : dict
  Data about the file to be opened.

line_edit : QLineEdit
  The text of this widget is set when a file is chosen.
            """
            super().__init__("Auswählen")
            self._file_meta = file_meta
            self._line_edit = line_edit
            self.clicked.connect(self.browse)

            self._file_ending = None
            match = re.search(r'\(\*\.(?P<ending>\w+)\)$', self._file_meta["type"])
            if match:
                self._file_ending = match["ending"]

        def browse(self, _):
            "Do the actual file browsing."

            if self._file_meta["save"]:
                fun = QFileDialog.getSaveFileName
            else:
                fun = QFileDialog.getOpenFileName
            chosen, _ = fun(self, "Datei auswählen", "", self._file_meta["type"])
            if chosen:
                if "." not in chosen:
                    with_ending = f"{chosen}.{self._file_ending}"
                    if Path(with_ending).exists():
                        dlg = QMessageBox(self)
                        dlg.setWindowTitle("Dateikollision")
                        dlg.setText(f"Diese Datei existiert bereits:\n{with_ending}\n\n"
                                    "Soll sie überschrieben werden?")
                        dlg.setStandardButtons(
                            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel
                        )
                        dlg.setIcon(QMessageBox.Icon.Warning)
                        button = dlg.exec()
                        if button == QMessageBox.StandardButton.Cancel:
                            chosen = None
                            return
                    chosen = with_ending
                self._line_edit.setText(chosen)

    def _check_ready(self):
        "Ready when first two exist, and last one could be created."
        new_ok = False
        new_file = self.chosen[2].text()
        if new_file and not new_file.endswith(os.pathsep):
            if Path(new_file).parent.exists():
                new_ok = True
        existing_ok = all(e.text() and Path(e.text()).exists() for e in self.chosen[0:2])

        self._ok_btn.setEnabled(new_ok and existing_ok)


def main() -> int:
    """Start the QApplication and show the main window, then return an exit code.

    Returns
    -------

    exit_code: int
    """
    sys.excepthook = handle_exception
    app = QApplication(sys.argv)
    window = Main()
    window.show()
    return_code = app.exec()
    return return_code
