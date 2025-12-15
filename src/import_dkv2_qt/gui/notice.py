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
import traceback

from PyQt6.QtCore import QObject, QTimer, Qt
from PyQt6.QtGui import (
    QGuiApplication,
    QFont,
    QIcon,
    QPalette,
    QColor,
)
from PyQt6.QtWidgets import (
    QApplication,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QStyle,
    QTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..utils.error import DKVBaseError

def handle_unknown_error(exc_type, exc_value, exc_tb):
    """Handle unknown exceptions."""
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
        # Special handling for foreseen exceptions.
        if isinstance(exc, DKVBaseError):
            if title is None:
                title = exc.title
            if main_text is None:
                main_text = exc.main_text
        if title is None:
            title = "Unerwarteter Fehler"
        if main_text is None:
            main_text = """
### Upsie...

Dieser Fehler hätte nicht vorkommen sollen.

Wenn du mithelfen willst, dieses Programm besser zu machen, lege hier einen Bug Report an:

> https://gitlab.com/wiese28/import-dkv-qt

oder schreibe eine Email mit dem folgenden Fehlertext an:

> <quazgar@posteo.de>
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
        icon_label.setAlignment(Qt.AlignmentFlag.Align)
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
            self._trace_edit = QTextEdit(self)
            self._trace_edit.setReadOnly(True)
            self._trace_edit.setFont(QFont("Courier", 9))
            self._trace_edit.setLineWrapMode(QTextEdit.LineWrapMode.NoWrap)
            if traceback_text is None:
                traceback_text = self._format_exception(exc)
            self._trace_edit.setPlainText(traceback_text)
            main_layout.addWidget(self._trace_edit, stretch=1)

            copy_btn = QPushButton("Fehlertext in die Zwischenablage kopieren", self)
            copy_btn.clicked.connect(self._copy_to_clipboard)
            button_layout.addWidget(copy_btn)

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

    def _copy_to_clipboard(self) -> None:
        """Copy the traceback text to the system clipboard."""
        prefix = """
Fehler bei der Ausführung vom dkv2-import.

Stacktrace:
-----------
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
