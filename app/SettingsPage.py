import sqlite3
import zipfile
from pathlib import Path

from openpyxl.utils.exceptions import InvalidFileException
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

from .AboutDialog import AboutDialog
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

        ### Heading ###
        heading = QLabel("Impostazioni")
        heading.setObjectName("pageHeading")
        layout.addWidget(heading)

        layout.addSpacing(90)

        ### Appearance section ###
        appearance_label = QLabel("Aspetto")
        appearance_label.setObjectName("sectionHeading")
        layout.addWidget(appearance_label)

        layout.addSpacing(16)

        theme_layout = QHBoxLayout()
        theme_layout.setSpacing(16)

        theme_label = QLabel("Scegli l'aspetto dell'applicazione")
        theme_label.setObjectName("settingTitle")

        self.theme_combo = QComboBox()
        self.theme_combo.addItem("Automatico", "system")
        self.theme_combo.addItem("Chiaro", "light")
        self.theme_combo.addItem("Scuro", "dark")

        index = self.theme_combo.findData(theme_mode)
        self.theme_combo.setCurrentIndex(max(index, 0))
        self.theme_combo.setFixedWidth(150)

        self.theme_combo.currentIndexChanged.connect(self.on_theme_changed)

        theme_layout.addWidget(theme_label)
        theme_layout.addStretch()
        theme_layout.addWidget(self.theme_combo)

        layout.addLayout(theme_layout)

        layout.addSpacing(90)

        ### Data section ###
        data_label = QLabel("Dati")
        data_label.setObjectName("sectionHeading")
        layout.addWidget(data_label)

        layout.addSpacing(16)

        # Typologies
        typologies_button = QPushButton("Gestisci")
        typologies_button.setMinimumWidth(150)
        typologies_button.clicked.connect(self.open_typologies_dialog)

        self.add_action_row(
            layout,
            "Gestisci tipologie e sottotipologie degli eventi",
            typologies_button,
        )

        self.add_divider(layout)

        # Import
        import_button = QPushButton("Importa")
        import_button.setMinimumWidth(150)
        import_button.clicked.connect(self.import_excel)

        self.add_action_row(
            layout,
            "Importa concerti da Excel (.xlsx)",
            import_button,
        )

        self.add_divider(layout)

        # Excel export
        export_button = QPushButton("Esporta")
        export_button.setMinimumWidth(150)
        export_button.clicked.connect(self.export_excel)

        self.add_action_row(
            layout,
            "Esporta concerti in Excel (.xlsx)",
            export_button,
        )

        layout.addSpacing(90)

        ### About section ###
        about_layout = QHBoxLayout()
        about_layout.setSpacing(16)

        about_label = QLabel("Informazioni su Concerti")
        about_label.setObjectName("sectionHeading")

        about_button = QPushButton("Apri")
        about_button.setMinimumWidth(150)
        about_button.clicked.connect(self.show_about_dialog)

        about_layout.addWidget(about_label)
        about_layout.addStretch()
        about_layout.addWidget(about_button)

        layout.addLayout(about_layout)

        layout.addStretch()

    def add_action_row(self, parent_layout, title, button):
        row = QHBoxLayout()
        row.setSpacing(16)
        row.setContentsMargins(0, 0, 0, 0)

        label = QLabel(title)
        label.setObjectName("settingTitle")

        row.addWidget(label)
        row.addStretch()
        row.addWidget(button)

        parent_layout.addLayout(row)
        # parent_layout.addSpacing(7)

    def add_divider(self, parent_layout):
        from PySide6.QtWidgets import QFrame

        divider = QFrame()
        divider.setObjectName("sectionDivider")
        divider.setFrameShape(QFrame.Shape.HLine)

        parent_layout.addWidget(divider)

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

        except (
            ExcelFileError,
            InvalidFileException,
            zipfile.BadZipFile,
            OSError,
            ValueError,
            TypeError,
            sqlite3.Error,
        ) as error:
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
        except sqlite3.Error as error:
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
        except (
            OSError,
            ValueError,
            TypeError,
            sqlite3.Error,
        ) as error:
            dialog = AlertDialog(
                "Errore durante l'esportazione",
                f"Non è stato possibile esportare i concerti.\n\n{error}",
                parent=self,
            )
            dialog.exec()
            return

        dialog = AlertDialog(
            "Export completato",
            f"Il file Excel è stato salvato correttamente:\n\n{file_path}",
            parent=self,
        )
        dialog.exec()

    def show_about_dialog(self):
        AboutDialog(self.window())
