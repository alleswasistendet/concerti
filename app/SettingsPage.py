import json

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .TypologiesDialog import TypologiesDialog


class SettingsPage(QWidget):
    theme_changed = Signal(str)

    def __init__(self, theme_mode="system"):
        super().__init__()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 36, 40, 36)
        layout.setSpacing(16)

        # Heading
        heading = QLabel("Impostazioni")
        heading.setObjectName("pageHeading")

        layout.addWidget(heading)

        layout.addStretch(1)

        # Appearance section
        appearance_label = QLabel("Aspetto")
        appearance_label.setObjectName("sectionHeading")
        layout.addWidget(appearance_label)

        theme_layout = QHBoxLayout()
        theme_layout.setSpacing(16)

        theme_text = QLabel("Tema")
        theme_text.setMinimumWidth(120)

        self.theme_combo = QComboBox()
        self.theme_combo.addItem("Automatico", "system")
        self.theme_combo.addItem("Chiaro", "light")
        self.theme_combo.addItem("Scuro", "dark")

        index = self.theme_combo.findData(theme_mode)
        self.theme_combo.setCurrentIndex(max(index, 0))

        self.theme_combo.currentIndexChanged.connect(self.on_theme_changed)

        theme_layout.addWidget(theme_text)
        theme_layout.addWidget(self.theme_combo)
        theme_layout.addStretch()

        layout.addLayout(theme_layout)

        layout.addStretch(2)

        # Data
        data_label = QLabel("Dati")
        data_label.setObjectName("sectionHeading")
        layout.addWidget(data_label)

        typologies_layout = QHBoxLayout()
        typologies_layout.setSpacing(16)

        typologies_text = QVBoxLayout()
        typologies_title = QLabel("Tipologie e sottotipologie")
        typologies_description = QLabel(
            "Gestisci le categorie e le relative sottocategorie degli eventi."
        )
        typologies_description.setObjectName("secondaryText")

        typologies_text.addWidget(typologies_title)
        typologies_text.addWidget(typologies_description)

        typologies_button = QPushButton("Gestisci")
        typologies_button.clicked.connect(self.open_typologies_dialog)

        typologies_layout.addLayout(typologies_text)
        typologies_layout.addWidget(typologies_button)
        typologies_layout.addStretch()

        layout.addLayout(typologies_layout)
        layout.addStretch(4)

    def on_theme_changed(self):
        self.theme_changed.emit(self.theme_combo.currentData())

    def open_typologies_dialog(self):
        dialog = TypologiesDialog(self)
        dialog.exec()
