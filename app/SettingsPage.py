from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from database.database import add_concerts, get_concerts, replace_concerts
from database.excel_service import (
    ExcelFileError,
    export_concerts_to_excel,
    import_concerts_from_excel,
)

from .AlertDialog import AlertDialog
from .ImportExcelDialog import ImportExcelDialog
from .TypologiesDialog import TypologiesDialog


class SettingsPage(QWidget):
    theme_changed = Signal(str)
    concerts_changed = Signal()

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

        # Typologies edit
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

        layout.addStretch(1)

        # Excel import
        import_layout = QHBoxLayout()
        import_layout.setSpacing(16)

        import_text = QVBoxLayout()

        import_title = QLabel("Importa concerti")
        import_description = QLabel("Importa eventi da un file Excel nell'archivio.")
        import_description.setObjectName("secondaryText")

        import_text.addWidget(import_title)
        import_text.addWidget(import_description)

        import_button = QPushButton("Importa Excel")
        import_button.clicked.connect(self.import_excel)

        import_layout.addLayout(import_text)
        import_layout.addWidget(import_button)
        import_layout.addStretch()

        layout.addLayout(import_layout)

        layout.addStretch(1)

        # Excel export
        export_layout = QHBoxLayout()
        export_layout.setSpacing(16)

        export_text = QVBoxLayout()

        export_title = QLabel("Esporta concerti")
        export_description = QLabel(
            "Esporta tutti gli eventi dell'Archivio in un file Excel."
        )
        export_description.setObjectName("secondaryText")

        export_text.addWidget(export_title)
        export_text.addWidget(export_description)

        export_button = QPushButton("Esporta Excel")
        export_button.clicked.connect(self.export_excel)

        export_layout.addLayout(export_text)
        export_layout.addWidget(export_button)
        export_layout.addStretch()

        layout.addLayout(export_layout)

        layout.addStretch(4)

    def on_theme_changed(self):
        self.theme_changed.emit(self.theme_combo.currentData())

    def open_typologies_dialog(self):
        dialog = TypologiesDialog(self)
        dialog.exec()

    def import_excel(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Importa concerti", str(Path.home()), "File Excel (*.xlsx)"
        )

        if not file_path:
            return

        try:
            existing_concerts = [concert for _, concert in get_concerts()]

            add_result = import_concerts_from_excel(
                file_path, existing_concerts=existing_concerts
            )

            replace_result = import_concerts_from_excel(file_path, existing_concerts=[])

        except Exception as error:
            dialog = AlertDialog(
                "Errore durante l'import",
                f"Non è stato possibile leggere il file Excel.\n\n{error}",
                parent=self,
            )
            dialog.exec()
            return

        dialog = ImportExcelDialog(
            add_result,
            replace_result,
            self,
        )

        if dialog.exec() != dialog.DialogCode.Accepted:
            return

        try:
            if dialog.import_mode == "add":
                count = add_concerts(add_result.concerts)
            elif dialog.import_mode == "replace":
                count = replace_concerts(replace_result.concerts)
            else:
                return
        except Exception as error:
            alert = AlertDialog(
                "Errore durante l'import",
                f"Non è stato possibile salvare i concerti.\n\n{error}",
                parent=self,
            )
            alert.exec()
            return

        self.concerts_changed.emit()

        alert = AlertDialog(
            "Import completato",
            f"Sono stati importati {count} concerti.",
            parent=self,
        )
        alert.exec()

    def export_excel(self):
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Esporta concerti",
            str(Path.home() / "concerti.xlsx"),
            "File Excel (*.xlsx)",
        )

        if not file_path:
            return

        if not file_path.lower().endswith(".xlsx"):
            file_path += ".xlsx"

        try:
            concerts = [concert for _, concert in get_concerts()]
            export_concerts_to_excel(concerts, file_path)
        except Exception as error:
            dialog = AlertDialog(
                "Errore durante l'esportazione",
                f"Non è stato possibile esportare i concerti.\n\n{error}",
                parent=self,
            )
            dialog.exec()
            return

        dialog = AlertDialog(
            "Esportazione completata",
            f"Il file Excel è stato salvato correttamente:\n\n{file_path}",
            parent=self,
        )
        dialog.exec()
