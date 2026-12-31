from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QComboBox,
    QCompleter,
    QDateEdit,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableView,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from database.database import (
    add_trip_expense,
    delete_trip_expense,
    get_trip_expenses,
    get_trip_locations,
    update_trip,
    update_trip_expense,
)
from database.Trip import Trip

from .AlertDialog import AlertDialog
from .ConfirmDialog import ConfirmDialog
from .TripExpenseDialog import TripExpenseDialog


class TripExpensesDialog(QDialog):
    def __init__(self, trip_id, trip, parent=None):
        super().__init__(parent)

        self.trip_id = trip_id
        self.trip = trip
        self.expenses = []

        self.setWindowTitle(f"Trasferta - {trip.location}")
        self.resize(650, 500)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        # Trip details
        form_layout = QHBoxLayout()

        self.location_edit = QComboBox()
        self.location_edit.setEditable(True)
        self.location_edit.addItems(get_trip_locations())
        self.location_edit.setCurrentIndex(-1)
        self.location_edit.clearEditText()
        self.location_edit.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)

        completer = self.location_edit.completer()
        completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)

        self.start_date_edit = QDateEdit()
        self.start_date_edit.setCalendarPopup(True)
        self.start_date_edit.setDisplayFormat("dd/MM/yyyy")

        self.end_date_edit = QDateEdit()
        self.end_date_edit.setCalendarPopup(True)
        self.end_date_edit.setDisplayFormat("dd/MM/yyyy")

        self.location_edit.setCurrentText(trip.location)

        self.start_date_edit.setDate(QDate.fromString(trip.start_date, "yyyy-MM-dd"))
        self.end_date_edit.setDate(QDate.fromString(trip.end_date, "yyyy-MM-dd"))

        self.start_date_edit.dateChanged.connect(self.end_date_edit.setMinimumDate)
        self.end_date_edit.setMinimumDate(self.start_date_edit.date())

        form_layout.addWidget(self.location_edit, 3)
        form_layout.addWidget(self.start_date_edit)
        form_layout.addWidget(self.end_date_edit)

        layout.addLayout(form_layout)

        # Expenses table
        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["Tipologia", "Prezzo"])
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        self.table.doubleClicked.connect(self.edit_selected_expense)

        layout.addWidget(self.table)

        # Expense buttons
        expense_buttons = QHBoxLayout()

        self.add_expense_button = QPushButton("Aggiungi spesa")
        self.add_expense_button.clicked.connect(self.add_expense)

        self.edit_expense_button = QPushButton("Modifica")
        self.edit_expense_button.clicked.connect(self.edit_selected_expense)
        self.edit_expense_button.setEnabled(False)

        self.delete_expense_button = QPushButton("Elimina")
        self.delete_expense_button.clicked.connect(self.delete_selected_expense)
        self.delete_expense_button.setEnabled(False)

        self.table.itemSelectionChanged.connect(self.update_expense_buttons)

        expense_buttons.addWidget(self.add_expense_button)
        expense_buttons.addStretch()
        expense_buttons.addWidget(self.edit_expense_button)
        expense_buttons.addWidget(self.delete_expense_button)

        layout.addLayout(expense_buttons)

        # Total
        self.total_label = QLabel()
        self.total_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        layout.addWidget(self.total_label)

        # Dialog buttons
        button_layout = QHBoxLayout()

        save_button = QPushButton("Salva")
        save_button.setObjectName("confirm_button")
        save_button.setDefault(True)
        save_button.clicked.connect(self.save_trip)

        cancel_button = QPushButton("Annulla")
        cancel_button.clicked.connect(self.reject)

        button_layout.addStretch()
        button_layout.addWidget(cancel_button)
        button_layout.addWidget(save_button)

        layout.addLayout(button_layout)

        self.reload_expenses()

    def reload_expenses(self):
        self.expenses = get_trip_expenses(self.trip_id)
        self.table.setRowCount(len(self.expenses))

        total = 0.0

        for row, (expense_id, expense) in enumerate(self.expenses):
            category_item = QTableWidgetItem(expense.category)
            price_item = QTableWidgetItem(f"{expense.price:,.2f} €")
            price_item.setTextAlignment(
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            )

            self.table.setItem(row, 0, category_item)
            self.table.setItem(row, 1, price_item)

            total += expense.price

        self.total_label.setText(f"Totale spese: {total:,.2f} €")

    def update_expense_buttons(self):
        has_selection = bool(self.table.selectionModel().selectedRows())
        self.edit_expense_button.setEnabled(has_selection)
        self.delete_expense_button.setEnabled(has_selection)

    def add_expense(self):
        dialog = TripExpenseDialog(parent=self)

        if not dialog.exec():
            return

        try:
            add_trip_expense(
                self.trip_id,
                dialog.get_expense(),
            )
            self.reload_expenses()

        except Exception as error:
            self.show_error(error)

    def edit_selected_expense(self):
        selected_rows = self.table.selectionModel().selectedRows()

        if not selected_rows:
            return

        row = selected_rows[0].row()
        expense_id, expense = self.expenses[row]

        dialog = TripExpenseDialog(expense, self)

        if not dialog.exec():
            return

        try:
            update_trip_expense(
                expense_id,
                dialog.get_expense(),
            )
            self.reload_expenses()

        except Exception as error:
            self.show_error(error)

    def delete_selected_expense(self):
        selected_rows = self.table.selectionModel().selectedRows()

        if not selected_rows:
            return

        row = selected_rows[0].row()
        expense_id = self.expenses[row][0]

        dialog = ConfirmDialog(
            "Elimina spesa", "Eliminare la spesa selezionata?", "Sì", "No", self
        )

        if not dialog.exec():
            return

        try:
            delete_trip_expense(expense_id)
            self.reload_expenses()

        except Exception as error:
            self.show_error(error)

    def save_trip(self):
        location = self.location_edit.currentText().strip()

        if not location:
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

        updated_trip = Trip(
            location=location,
            start_date=self.start_date_edit.date().toString("yyyy-MM-dd"),
            end_date=self.end_date_edit.date().toString("yyyy-MM-dd"),
        )

        try:
            update_trip(self.trip_id, updated_trip)
            self.accept()

        except Exception as error:
            self.show_error(error)

    def show_error(self, error):
        dialog = AlertDialog(
            title="Errore",
            message=f"Impossibile completare l'operazione:\n{error}",
            parent=self,
        )
        dialog.exec()
