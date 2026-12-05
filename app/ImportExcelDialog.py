from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
)

from .ConfirmDialog import ConfirmDialog


class ImportExcelDialog(QDialog):
    def __init__(self, add_result, replace_result, parent=None):
        super().__init__(parent)

        self.add_result = add_result
        self.replace_result = replace_result
        self.import_mode = None

        self.setWindowTitle("Importa Excel")
        self.setMinimumSize(680, 500)
        self.setWindowFlags(Qt.WindowType.Window)
        self.setWindowModality(Qt.WindowModality.ApplicationModal)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 20)
        layout.setSpacing(16)

        heading = QLabel("Riepilogo import")
        heading.setObjectName("sectionHeading")
        layout.addWidget(heading)

        add_label = QLabel(
            f"Aggiungi all'archivio\n"
            f"{len(add_result.concerts)} concerti da importare, "
            f"{len(add_result.skipped)} duplicati ignorati, "
            f"{len(add_result.errors)} errori."
        )
        add_label.setWordWrap(True)
        layout.addWidget(add_label)

        replace_label = QLabel(
            f"Sostituisci archivio\n"
            f"{len(replace_result.concerts)} concerti da importare,"
            f"{len(replace_result.skipped)} duplicati nel file, "
            f"{len(replace_result.errors)} errori."
        )
        replace_label.setWordWrap(True)
        layout.addWidget(replace_label)

        details_label = QLabel("Dettaglio delle righe")
        details_label.setObjectName("sectionHeading")
        layout.addWidget(details_label)

        self.details = QPlainTextEdit()
        self.details.setReadOnly(True)
        self.details.setPlainText(self.format_details())
        layout.addWidget(self.details)

        button_layout = QHBoxLayout()
        button_layout.addStretch()

        self.add_button = QPushButton("Aggiungi")
        self.add_button.setObjectName("confirm_button")
        self.add_button.setEnabled(bool(add_result.concerts))
        self.add_button.clicked.connect(self.add_concerts)

        self.replace_button = QPushButton("Sostituisci")
        self.replace_button.setObjectName("confirm_button")
        self.replace_button.setEnabled(
            bool(replace_result.concerts) and not replace_result.errors
        )
        self.replace_button.clicked.connect(self.replace_concerts)

        cancel_button = QPushButton("Annulla")
        cancel_button.clicked.connect(self.reject)

        button_layout.addWidget(self.add_button)
        button_layout.addWidget(self.replace_button)
        button_layout.addWidget(cancel_button)

        layout.addLayout(button_layout)

    def format_details(self):
        sections = []

        for title, result in (
            ("AGGIUNTA", self.add_result),
            ("SOSTITUZIONE", self.replace_result),
        ):
            lines = [title]

            if result.errors:
                lines.append("\nRighe non valide:")

                for error in result.errors:
                    lines.append(
                        f"Riga {error.row_number}: {error.message}\n  {error.row_data}"
                    )

            if result.skipped:
                lines.append("\nDuplicati ignorati:")

                for skipped in result.skipped:
                    lines.append(
                        f"Riga {skipped.row_number}: {skipped.message}\n"
                        f"  {skipped.row_data}"
                    )

            if not result.errors and not result.skipped:
                lines.append("Nessuna anomalia.")

            sections.append("\n".join(lines))

        return "\n\n".join(sections)

    def add_concerts(self):
        dialog = ConfirmDialog(
            title="Conferma import",
            message=(
                f"Vuoi aggiungere {len(self.add_result.concerts)} concerti all'archivio?\n\n"
                "I concerti già presenti verranno ignorati."
            ),
            confirm_text="Aggiungi",
            cancel_text="Annulla",
            parent=self,
        )

        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.import_mode = "add"
            self.accept()

    def replace_concerts(self):
        dialog = ConfirmDialog(
            title="Sostituisci archivio",
            message=(
                "Attenzione: tutti i concerti attualmente presenti nell'archivio verranno eliminati\n"
                f"e sostituiti con {len(self.replace_result.concerts)} concerti dal file.\n\n"
                "Questa operazione non può essere annullata."
            ),
            confirm_text="Sostituisci",
            cancel_text="Annulla",
            parent=self,
        )

        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.import_mode = "replace"
            self.accept()
