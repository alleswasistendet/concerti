import sqlite3

from PySide6.QtCore import QDate, Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QComboBox,
    QCompleter,
    QDateEdit,
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from database.database import (
    get_trip_expenses,
    get_trip_locations,
)
from database.database import save_trip as save_trip_to_database
from database.Trip import Trip

from .AlertDialog import AlertDialog
from .ConfirmDialog import ConfirmDialog
from .TripExpenseDialog import TripExpenseDialog


class TripDialog(QDialog):
    def __init__(self, trip_id, trip, parent=None):
        super().__init__(parent)

        self.trip_id = trip_id
        self.expenses = []

        self.setWindowTitle(
            f"Trasferta:  {trip.location}" if trip else "Nuova trasferta"
        )
        self.resize(650, 500)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        # Trip details
        form_layout = QGridLayout()
        form_layout.setHorizontalSpacing(8)
        form_layout.setVerticalSpacing(4)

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

        self.start_date_edit.setDate(QDate.currentDate())
        self.end_date_edit.setDate(QDate.currentDate())

        self.start_date_edit.dateChanged.connect(self.end_date_edit.setMinimumDate)
        self.end_date_edit.setMinimumDate(self.start_date_edit.date())

        form_layout.addWidget(QLabel("Luogo"), 0, 0)
        form_layout.addWidget(QLabel("Data inizio"), 0, 1)
        form_layout.addWidget(QLabel("Data fine"), 0, 2)

        form_layout.addWidget(self.location_edit, 1, 0)
        form_layout.addWidget(self.start_date_edit, 1, 1)
        form_layout.addWidget(self.end_date_edit, 1, 2)

        form_layout.setColumnStretch(0, 3)  # Luogo
        form_layout.setColumnStretch(1, 1)  # Data inizio
        form_layout.setColumnStretch(2, 1)  # Data fine

        layout.addLayout(form_layout)

        # Load existing trip
        if trip is not None:
            self.location_edit.setCurrentText(trip.location)

            self.start_date_edit.setDate(
                QDate.fromString(trip.start_date, "yyyy-MM-dd")
            )
            self.end_date_edit.setDate(QDate.fromString(trip.end_date, "yyyy-MM-dd"))

            self.expenses = [expense for _, expense in get_trip_expenses(self.trip_id)]

        self.end_date_edit.setMinimumDate(self.start_date_edit.date())

        # Expenses table
        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["Tipologia", "Prezzo"])
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        self.table.doubleClicked.connect(self.edit_selected_expense)

        self.table.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        # Shortcut in the table
        self.edit_shortcut = QShortcut(
            QKeySequence(Qt.Key.Key_Space),
            self.table,
        )
        self.edit_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self.edit_shortcut.activated.connect(self.edit_selected_expense)

        self.add_shortcut = QShortcut(
            QKeySequence("Ctrl+N"),
            self,
        )
        self.add_shortcut.setContext(Qt.ShortcutContext.WindowShortcut)
        self.add_shortcut.activated.connect(self.add_expense)

        layout.addWidget(self.table)

        # Expense buttons and total expense
        expense_buttons = QHBoxLayout()

        self.add_expense_button = QPushButton("Aggiungi")
        self.add_expense_button.clicked.connect(self.add_expense)

        self.edit_expense_button = QPushButton("Modifica")
        self.edit_expense_button.clicked.connect(self.edit_selected_expense)
        self.edit_expense_button.setEnabled(False)

        self.delete_expense_button = QPushButton("Elimina")
        self.delete_expense_button.clicked.connect(self.delete_selected_expense)
        self.delete_expense_button.setEnabled(False)

        self.table.itemSelectionChanged.connect(self.update_expense_buttons)

        self.total_label = QLabel()
        self.total_label.setAlignment(Qt.AlignmentFlag.AlignRight)

        expense_buttons.addWidget(self.add_expense_button)
        expense_buttons.addWidget(self.edit_expense_button)
        expense_buttons.addWidget(self.delete_expense_button)
        expense_buttons.addStretch()
        expense_buttons.addWidget(self.total_label)

        layout.addLayout(expense_buttons)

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
        self.table.setRowCount(len(self.expenses))

        total = 0.0

        for row, expense in enumerate(self.expenses):
            category_item = QTableWidgetItem(expense.category)

            price_item = QTableWidgetItem(f"{expense.price:,.2f} €")
            price_item.setTextAlignment(
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            )

            self.table.setItem(row, 0, category_item)
            self.table.setItem(row, 1, price_item)

            total += expense.price

        self.total_label.setText(f"Totale: {total:,.2f} €")

    def update_expense_buttons(self):
        has_selection = bool(self.table.selectionModel().selectedRows())
        self.edit_expense_button.setEnabled(has_selection)
        self.delete_expense_button.setEnabled(has_selection)

    def add_expense(self):
        dialog = TripExpenseDialog(parent=self)

        if not dialog.exec():
            return

        self.expenses.append(dialog.get_expense())
        self.reload_expenses()

    def edit_selected_expense(self):
        selected_rows = self.table.selectionModel().selectedRows()

        if not selected_rows:
            return

        row = selected_rows[0].row()
        expense = self.expenses[row]

        dialog = TripExpenseDialog(expense, self)

        if not dialog.exec():
            return

        self.expenses[row] = dialog.get_expense()
        self.reload_expenses()

    def delete_selected_expense(self):
        selected_rows = self.table.selectionModel().selectedRows()

        if not selected_rows:
            return

        row = selected_rows[0].row()

        dialog = ConfirmDialog(
            "Elimina spesa", "Eliminare la spesa selezionata?", "Sì", "No", self
        )

        if not dialog.exec():
            return

        self.expenses.pop(row)
        self.reload_expenses()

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

        current_trip = Trip(
            location=location,
            start_date=self.start_date_edit.date().toString("yyyy-MM-dd"),
            end_date=self.end_date_edit.date().toString("yyyy-MM-dd"),
        )

        try:
            self.trip_id = save_trip_to_database(
                self.trip_id,
                current_trip,
                self.expenses,
            )
            self.accept()

        except sqlite3.Error as error:
            dialog = AlertDialog(
                title="Errore",
                message=f"Impossibile salvare la trasferta:\n{error}",
                parent=self,
            )
            dialog.exec()
