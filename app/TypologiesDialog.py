import json

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QPushButton,
    QVBoxLayout,
)

from database.typologies import CONFIG_PATH, load_typologies

from .AlertDialog import AlertDialog
from .ConfirmDialog import ConfirmDialog
from .InputDialog import InputDialog


class TypologiesDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)

        self.typologies = load_typologies()

        self.setWindowTitle("Tipologie e sottotipologie")
        self.resize(760, 460)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(20)

        # Heading
        heading = QLabel("Tipologie e sottotipologie")
        heading.setObjectName("pageHeading")
        layout.addWidget(heading)

        # Lists
        lists_layout = QHBoxLayout()
        lists_layout.setSpacing(24)

        # Typologies
        typology_layout = QVBoxLayout()
        typology_layout.setSpacing(10)

        typology_label = QLabel("Tipologie")
        typology_label.setObjectName("sectionHeading")
        typology_layout.addWidget(typology_label)

        self.typology_list = QListWidget()
        typology_layout.addWidget(self.typology_list)

        typology_buttons = QHBoxLayout()
        typology_buttons.setSpacing(6)

        add_typology_button = QPushButton("Aggiungi")
        edit_typology_button = QPushButton("Modifica")
        delete_typology_button = QPushButton("Elimina")

        add_typology_button.clicked.connect(self.add_typology)
        edit_typology_button.clicked.connect(self.edit_typology)
        delete_typology_button.clicked.connect(self.delete_typology)

        typology_buttons.addWidget(add_typology_button)
        typology_buttons.addWidget(edit_typology_button)
        typology_buttons.addWidget(delete_typology_button)

        typology_layout.addLayout(typology_buttons)

        # Subtypologies
        subtypology_layout = QVBoxLayout()
        subtypology_layout.setSpacing(10)

        subtypology_label = QLabel("Sottotipologie")
        subtypology_label.setObjectName("sectionHeading")
        subtypology_layout.addWidget(subtypology_label)

        self.subtypology_list = QListWidget()
        subtypology_layout.addWidget(self.subtypology_list)

        subtypology_buttons = QHBoxLayout()
        subtypology_buttons.setSpacing(6)

        add_subtypology_button = QPushButton("Aggiungi")
        edit_subtypology_button = QPushButton("Modifica")
        delete_subtypology_button = QPushButton("Elimina")

        add_subtypology_button.clicked.connect(self.add_subtypology)
        edit_subtypology_button.clicked.connect(self.edit_subtypology)
        delete_subtypology_button.clicked.connect(self.delete_subtypology)

        subtypology_buttons.addWidget(add_subtypology_button)
        subtypology_buttons.addWidget(edit_subtypology_button)
        subtypology_buttons.addWidget(delete_subtypology_button)

        subtypology_layout.addLayout(subtypology_buttons)

        lists_layout.addLayout(typology_layout)
        lists_layout.addLayout(subtypology_layout)

        layout.addLayout(lists_layout)

        # Close button
        footer = QHBoxLayout()
        footer.addStretch()

        close_button = QPushButton("Chiudi")
        close_button.clicked.connect(self.accept)
        footer.addWidget(close_button)

        layout.addLayout(footer)

        self.typology_list.currentItemChanged.connect(self.update_subtypology_list)

        self.refresh_typology_list()

    ### JSON ###
    def save_typologies(self, updated_typologies):
        try:
            with CONFIG_PATH.open("w", encoding="utf-8") as file:
                json.dump(
                    updated_typologies,
                    file,
                    ensure_ascii=False,
                    indent=4,
                )
        except (OSError, TypeError, ValueError) as error:
            AlertDialog(
                "Errore", f"Impossibile salvare le tipologie:\n{error}", parent=self
            ).exec()
            return False

        self.typologies = updated_typologies
        return True

    ### Updates ###
    def refresh_typology_list(self, selected=None):
        self.typology_list.clear()
        self.typology_list.addItems(self.typologies.keys())

        if selected:
            items = self.typology_list.findItems(
                selected,
                Qt.MatchFlag.MatchExactly,
            )
            if items:
                self.typology_list.setCurrentItem(items[0])

        self.update_subtypology_list()

    def update_subtypology_list(self, *args):
        self.subtypology_list.clear()

        item = self.typology_list.currentItem()
        if item is None:
            return

        self.subtypology_list.addItems(self.typologies.get(item.text(), []))

    ### Typologies ###
    def add_typology(self):
        dialog = InputDialog(
            title="Nuova tipologia",
            message="Inserisci il nome della tipologia:",
            parent=self,
        )

        if not dialog.exec():
            return

        name = dialog.text()
        if not name:
            return

        if name in self.typologies:
            AlertDialog(
                "Attenzione",
                "Questa tipologia esiste già.",
                parent=self,
            ).exec()
            return
        updated = dict(self.typologies)
        updated[name] = []

        if self.save_typologies(updated):
            self.refresh_typology_list(name)

    def edit_typology(self):
        item = self.typology_list.currentItem()
        if item is None:
            return

        old_name = item.text()

        dialog = InputDialog(
            title="Modifica tipologia",
            message="Inserisci il nome della tipologia:",
            text=old_name,
            parent=self,
        )

        if not dialog.exec():
            return

        new_name = dialog.text()
        if not new_name or new_name == old_name:
            return

        if new_name in self.typologies:
            AlertDialog(
                "Attenzione",
                "Questa tipologia esiste già.",
                parent=self,
            ).exec()
            return

        updated = {
            new_name if name == old_name else name: subtypologies
            for name, subtypologies in self.typologies.items()
        }

        if self.save_typologies(updated):
            self.refresh_typology_list(new_name)

    def delete_typology(self):
        item = self.typology_list.currentItem()
        if item is None:
            return

        name = item.text()

        dialog = ConfirmDialog(
            "Elimina tipologia",
            f"Vuoi eliminare '{name}' e tutte le sue sottotipologie?",
            "Elimina",
            parent=self,
        )

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        updated = dict(self.typologies)
        del updated[name]

        if self.save_typologies(updated):
            self.refresh_typology_list()

    ### Subtypologies ###
    def add_subtypology(self):
        item = self.typology_list.currentItem()
        if item is None:
            AlertDialog(
                "Attenzione",
                "Seleziona prima una tipologia.",
                parent=self,
            ).exec()
            return

        typology = item.text()

        dialog = InputDialog(
            title="Nuova sottotipologia",
            message="Inserisci il nome della sottotipologia:",
            parent=self,
        )

        if not dialog.exec():
            return

        name = dialog.text()
        if not name:
            return

        if name in self.typologies[typology]:
            AlertDialog(
                "Attenzione",
                "Questa sottotipologia esiste già.",
                parent=self,
            ).exec()
            return

        updated = {key: list(values) for key, values in self.typologies.items()}
        updated[typology].append(name)

        if self.save_typologies(updated):
            self.update_subtypology_list()

    def edit_subtypology(self):
        typology_item = self.typology_list.currentItem()
        subtypology_item = self.subtypology_list.currentItem()

        if typology_item is None or subtypology_item is None:
            return

        typology = typology_item.text()
        old_name = subtypology_item.text()

        dialog = InputDialog(
            title="Modifica sottotipologia",
            message="Inserisci il nome della sottotipologia:",
            text=old_name,
            parent=self,
        )

        if not dialog.exec():
            return

        new_name = dialog.text()
        if not new_name or new_name == old_name:
            return

        if new_name in self.typologies[typology]:
            AlertDialog(
                "Attenzione",
                "Questa sottotipologia esiste già.",
                parent=self,
            ).exec()
            return

        updated = {key: list(values) for key, values in self.typologies.items()}

        index = updated[typology].index(old_name)
        updated[typology][index] = new_name

        if self.save_typologies(updated):
            self.update_subtypology_list()

    def delete_subtypology(self):
        typology_item = self.typology_list.currentItem()
        subtypology_item = self.subtypology_list.currentItem()

        if typology_item is None or subtypology_item is None:
            return

        typology = typology_item.text()
        name = subtypology_item.text()

        dialog = ConfirmDialog(
            "Elimina sottotipologia",
            f"Vuoi eliminare '{name}'?",
            "Elimina",
            parent=self,
        )

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        updated = {key: list(values) for key, values in self.typologies.items()}
        updated[typology].remove(name)

        if self.save_typologies(updated):
            self.update_subtypology_list()
