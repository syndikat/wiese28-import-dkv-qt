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

"""Notifications."""

import sys
import tomllib
import traceback
from pathlib import Path
from importlib.metadata import metadata, version

from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtGui import (
    QGuiApplication,
    QFont,
    QIcon,
)
from PyQt6.QtWidgets import (
    QApplication,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..utils.error import DKVBaseError


def handle_exception(exc_type, exc_value, exc_tb):
    """Handle exceptions, known and unknown."""
    tb_text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))

    # Schedule dialog safely on Qt thread
    def show_dialog():
        ErrorDialog(exc_value, show_trace=not isinstance(exc_value, DKVBaseError),
                    traceback_text=tb_text).exec()
        QApplication.quit()
    QTimer.singleShot(0, show_dialog)

    # Keep default behavior (prints to stderr)
    sys.__excepthook__(exc_type, exc_value, exc_tb)


class ErrorDialog(QDialog):
    """Show a notification about exceptions."""
    def __init__(self, exc: Exception, parent: QWidget = None, title: str = None,
                 main_text: str = None,
                 show_trace: bool = False, traceback_text: str = None):
        """Show a notification about the exception.

The user shall be told that this exception is unknown and that they may send an email to the
support.  There is a field with the exception text, and a button to copy the exception text.

Parameters
----------
exc : Exception
  An unhandled exception.

parent : QWidget, optional
  Parent to this window.

title : str, optional
  Title of the dialog.

main_text : str, optional
  Main text of the dialog.  If ``None``, implies ``show_trace``.

show_trace : bool, default=False
  If True, show the stack trace as well.

traceback_text : str, optional
  A reay-made traceback string to show (if ``show_trace`` is True).
        """
        super().__init__(parent)
        self.exc = exc
        self.traceback_text = traceback_text
        # Special handling for foreseen exceptions.
        if isinstance(self.exc, DKVBaseError):
            if title is None:
                title = self.exc.title
            if main_text is None:
                main_text = self.exc.main_text
        if title is None:
            title = "Unerwarteter Fehler"
        if main_text is None:
            main_text = """
### Upsie...

Dieser Fehler hätte nicht vorkommen sollen.
"""
            show_trace = True
        self.setWindowTitle(title)
        self.setModal(True)
        self.resize(560, 380)

        # Main UI
        main_layout = QVBoxLayout(self)
        icon_label_layout = QHBoxLayout()
        icon = QIcon.fromTheme("dialog-error")
        pix = icon.pixmap(64, 64)
        icon_label = QLabel()
        icon_label.setPixmap(pix)
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_label_layout.addWidget(icon_label)

        info_label = QLabel(main_text)
        info_label.setTextFormat(Qt.TextFormat.MarkdownText)
        info_label.setOpenExternalLinks(True)
        info_label.setWordWrap(True)
        icon_label_layout.addWidget(info_label)
        main_layout.addLayout(icon_label_layout)

        # Buttons: Copy + Close
        button_layout = QHBoxLayout()

        # Text area with the traceback (read‑only)
        if show_trace:
            self._add_trace(main_layout, button_layout)
        else:
            more_btn = QPushButton("Weitere Informationen", self)
            more_btn.clicked.connect(lambda: self._add_trace(main_layout, button_layout))
            button_layout.addWidget(more_btn)

        button_layout.addStretch()
        close_btn_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        close_btn_box.rejected.connect(self.reject)   # same as clicking “Close”
        button_layout.addWidget(close_btn_box)
        main_layout.addLayout(button_layout)

    @staticmethod
    def _format_exception(exc: Exception | str) -> str:
        """Return a nicely formatted traceback string."""
        if isinstance(exc, BaseException):
            return "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
        # All other exception objects.
        return str(exc)

    def _add_trace(self, main_layout, button_layout):
        """Add trace and copy button.

Parameters
----------
main_layout :
  Add the traceback here.

button_layout :
  Add the copy button here.
        """
        bug_text = """
Wenn du mithelfen willst, dieses Programm besser zu machen, lege hier einen Bug Report an:

> https://gitlab.com/wiese28/import-dkv-qt

oder schreibe eine Email mit dem folgenden Fehlertext an:

> <quazgar@posteo.de>
        """
        bug_label = QLabel(bug_text)
        bug_label.setTextFormat(Qt.TextFormat.MarkdownText)
        bug_label.setOpenExternalLinks(True)
        bug_label.setWordWrap(True)
        main_layout.addWidget(bug_label)

        self._trace_edit = QTextEdit(self)
        self._trace_edit.setReadOnly(True)
        self._trace_edit.setFont(QFont("Courier", 9))
        self._trace_edit.setLineWrapMode(QTextEdit.LineWrapMode.NoWrap)
        if not self.traceback_text:
            self.traceback_text = self._format_exception(self.exc)
        self._trace_edit.setPlainText(self.traceback_text)
        main_layout.addWidget(self._trace_edit, stretch=1)

        copy_btn = QPushButton("Fehlertext in die Zwischenablage kopieren", self)
        copy_btn.clicked.connect(self._copy_to_clipboard)
        button_layout.addWidget(copy_btn)

        # Clean up button layout, if necessary
        if button_layout.itemAt(0).widget().text() == "Weitere Informationen":
            button_layout.removeItem(button_layout.itemAt(0))

    def _copy_to_clipboard(self) -> None:
        """Copy the traceback text to the system clipboard."""
        proj_name = metadata(__package__.split('.', maxsplit=1)[0])["Name"]

        # Attempt 1: find pyproject.toml
        fpath = Path(__file__)
        _version = None
        try:
            for _dir in fpath.parents:
                f_toml = _dir / "pyproject.toml"
                if not f_toml.exists():
                    continue
                with open(f_toml, mode="rb") as myfile:
                    toml = tomllib.load(myfile)
                if not toml["project"]["name"] == proj_name:
                    continue
                _version = toml["project"]["version"]
                break
            # Else: get from stored project version
            if not _version:
                _version = version(proj_name)
        except BaseException:  # pylint: disable=broad-except
            _version = "Unknown"
        prefix = f"""
Fehler bei der Ausführung vom dkv2-import.

Metadata
--------

- Version: {_version}

Stacktrace
----------
"""
        clipboard = QGuiApplication.clipboard()
        clipboard.setText(prefix + self._trace_edit.toPlainText())
        # Give the user a tiny confirmation
        QMessageBox.information(
            self,
            "Erfolgreich kopiert",
            "Der Fehlertext wurde in die Zwischenablage kopiert.\n"
            "Du kannst ihn nun (mit Strg + V) anderswo einfügen.",
            QMessageBox.StandardButton.Ok,
        )
