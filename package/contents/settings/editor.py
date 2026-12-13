"""On-demand Qt 6 settings dialog. The KWin script runs independently."""

import sys

from PyQt6 import uic
from PyQt6.QtGui import QIcon, QKeySequence
from PyQt6.QtWidgets import (QApplication, QCheckBox, QDialog, QDialogButtonBox, QFormLayout,
                             QGroupBox, QKeySequenceEdit, QLabel, QMessageBox, QVBoxLayout)

from kde import ACTIONS, EFFECT_ACTIONS, ROOT, DesktopSettings, defaults


def codes(sequence):
    return tuple(sequence[i].toCombined() for i in range(sequence.count()))


class Editor(QDialog):
    def __init__(self, backend):
        super().__init__()
        self.backend = backend
        self.original = backend.snapshot()
        self.setWindowTitle("Dynamic Desktops")
        self.setWindowIcon(QIcon.fromTheme("preferences-desktop-virtual"))
        self.setMinimumWidth(480)
        layout = QVBoxLayout(self)
        self.preferences = uic.loadUi(str(ROOT / "ui/config.ui"))
        layout.addWidget(self.preferences)
        group = QGroupBox("Global shortcuts")
        form = QFormLayout(group)
        layout.addWidget(group)
        self.editors = {}
        for name, (label, _) in ACTIONS.items():
            if name not in backend.ids:
                form.addRow(label, QLabel("Unavailable"))
                continue
            field = QKeySequenceEdit()
            field.setClearButtonEnabled(True)
            field.setAccessibleName(label)
            form.addRow(label, field)
            self.editors[name] = field
        help_text = ("Click a field and press the new shortcut. Only the primary binding changes. "
                     "Use Desktop Grid to see all desktops and drag windows between them.")
        if not EFFECT_ACTIONS.issubset(backend.ids):
            help_text += " Enable Overview in Desktop Effects and reopen this window for its shortcuts."
        note = QLabel(help_text)
        note.setWordWrap(True)
        layout.addWidget(note)
        button = QDialogButtonBox.StandardButton
        buttons = QDialogButtonBox(button.Save | button.Cancel | button.RestoreDefaults)
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        buttons.button(button.RestoreDefaults).clicked.connect(self.restore)
        layout.addWidget(buttons)
        self.populate(*self.original)

    def populate(self, keys, settings):
        for name, field in self.editors.items():
            field.setKeySequence(QKeySequence(*next(iter(keys[name]), ())))
        for name, value in settings.items():
            widget = getattr(self.preferences, "kcfg_" + name)
            if isinstance(widget, QCheckBox):
                widget.setChecked(value.lower() in ("true", "1", "yes", "on"))
            else:
                try:
                    number = int(value)
                except ValueError:
                    number = int(defaults()[name])
                if not widget.minimum() <= number <= widget.maximum():
                    number = int(defaults()[name])
                widget.setValue(number)

    def restore(self):
        keys = {name: [codes(QKeySequence(binding))] for name, (_, binding) in ACTIONS.items()}
        self.populate(keys, defaults())

    def values(self):
        settings = {}
        for name in defaults():
            widget = getattr(self.preferences, "kcfg_" + name)
            settings[name] = (str(widget.isChecked()).lower() if isinstance(widget, QCheckBox)
                              else str(widget.value()))
        return ({name: codes(field.keySequence()) for name, field in self.editors.items()}, settings)

    def save(self):
        try:
            self.backend.apply(self.original, *self.values())
        except Exception as error:
            QMessageBox.warning(self, "Cannot save settings", str(error))
            return
        self.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    try:
        dialog = Editor(DesktopSettings())
    except Exception as error:
        QMessageBox.warning(None, "Cannot open Dynamic Desktops", str(error))
        sys.exit(1)
    dialog.show()
    sys.exit(app.exec())
