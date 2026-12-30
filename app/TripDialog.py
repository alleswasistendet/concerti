from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QComboBox,
    QCompleter,
    QDateEdit,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QPushButton,
    QVBoxLayout,
)

from database.database import get_trip_locations
from database.Trip import Trip

from .AlertDialog import AlertDialog


class TripDialog(QDialog):
    def __init__(self, trip=None, parent=None):
        super().__init__(parent)

        self.trip = trip

        self.setWindowTitle("Modifica trasferta" if trip else "Nuova trasferta")
        self.resize(500, 250)

        # Main layout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)
        layout.addStretch()

        # Form
        form = QFormLayout()
        form.setSpacing(12)

        # Location
        self.location_edit = QComboBox()
        self.location_edit.setEditable(True)
        self.location_edit.addItems(get_trip_locations())
        self.location_edit.setCurrentIndex(-1)
        self.location_edit.clearEditText()
        self.location_edit.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)

        completer = self.location_edit.completer()
        completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)

        # Start date
        self.start_date_edit = QDateEdit()
        self.start_date_edit.setCalendarPopup(True)
        self.start_date_edit.setDisplayFormat("dd/MM/yyyy")
        self.start_date_edit.setDate(QDate.currentDate())

        # End date
        self.end_date_edit = QDateEdit()
        self.end_date_edit.setCalendarPopup(True)
        self.end_date_edit.setDisplayFormat("dd/MM/yyyy")
        self.end_date_edit.setDate(QDate.currentDate())

        # Keep end date consistent with start date
        self.start_date_edit.dateChanged.connect(self.update_end_date_minimum)

        form.addRow("Luogo *", self.location_edit)
        form.addRow("Data inizio *", self.start_date_edit)
        form.addRow("Data fine *", self.end_date_edit)

        layout.addLayout(form)

        layout.addStretch()

        # Dialog buttons
        button_layout = QHBoxLayout()

        save_button = QPushButton("Salva")
        save_button.setObjectName("confirm_button")
        save_button.setDefault(True)
        save_button.clicked.connect(self.validate_and_save)

        cancel_button = QPushButton("Annulla")
        cancel_button.clicked.connect(self.reject)

        button_layout.addStretch()
        button_layout.addWidget(cancel_button)
        button_layout.addWidget(save_button)

        layout.addLayout(button_layout)

        if trip is not None:
            self.load_trip(trip)

    def load_trip(self, trip):
        location = trip.location
        if self.location_edit.findText(location) == -1:
            self.location_edit.addItem(location)

        self.location_edit.setCurrentText(location)
        self.start_date_edit.setDate(QDate.fromString(trip.start_date, "yyy-MM-dd"))
        self.end_date_edit.setDate(QDate.fromString(trip.end_date, "yyyy-MM-dd"))

    def update_end_date_minimum(self, date):
        self.end_date_edit.setMinimumDate(date)

    def get_trip(self):
        return Trip(
            location=self.location_edit.currentText().strip(),
            start_date=self.start_date_edit.date().toString("yyyy-MM-dd"),
            end_date=self.end_date_edit.date().toString("yyyy-MM-dd"),
        )

    def validate_and_save(self):
        if not self.location_edit.currentText().strip():
            dialog = AlertDialog(
                title="Campo obbligatorio",
                message="Inserisci il luogo della trasferta.",
                parent=self,
            )
            dialog.exec()
            self.location_edit.setFocus()
            return

        if self.end_date_edit.date() < self.start_date_edit.date():
            dialog.AlertDialog(
                title="Date non valide",
                message="La data di fine non può precedere quella di inizio.",
                parent=self,
            )
            dialog.exec()
            return

        self.accept()
