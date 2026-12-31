from PySide6.QtCore import QLocale
from PySide6.QtGui import QDoubleValidator
from PySide6.QtWidgets import (
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)

from database.Trip import TripExpense

from .AlertDialog import AlertDialog


class TripExpenseDialog(QDialog):
    def __init__(self, expense=None, parent=None):
        super().__init__(parent)

        self.expense = expense

        self.setWindowTitle("Modifica spesa" if expense else "Nuova spesa")
        self.resize(400, 180)

        # Main layout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)
        layout.addStretch()

        # Form
        form = QFormLayout()
        form.setSpacing(12)

        # Category
        self.category_edit = QLineEdit()

        # Price
        self.price_edit = QLineEdit()
        self.price_edit.setPlaceholderText("0.00")

        validator = QDoubleValidator(0.0, 99999.99, 2, self.price_edit)
        validator.setLocale(QLocale(QLocale.Language.C))
        validator.setNotation(QDoubleValidator.Notation.StandardNotation)

        self.price_edit.setValidator(validator)

        self.price_edit.editingFinished.connect(self.format_price)

        price_layout = QHBoxLayout()
        price_layout.setSpacing(6)
        price_layout.addWidget(self.price_edit)

        euro_label = QLabel("€")
        price_layout.addWidget(euro_label)

        form.addRow("Tipologia *", self.category_edit)
        form.addRow("Prezzo *", price_layout)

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

        if expense is not None:
            self.load_expense(expense)

    def format_price(self):
        text = self.price_edit.text().strip()

        if not text:
            return

        try:
            price = float(text)
            self.price_edit.setText(f"{price:,.2f}")
        except ValueError:
            return

    def load_expense(self, expense):
        self.category_edit.setText(expense.category)
        self.price_edit.setText(f"{expense.price:,.2f}")

    def get_expense(self):
        price_text = self.price_edit.text().strip().replace(",", "")

        return TripExpense(
            category=self.category_edit.text().strip(),
            price=float(price_text) if price_text else 0.0,
        )

    def validate_and_save(self):
        if not self.category_edit.text().strip():
            dialog = AlertDialog(
                title="Campo obbligatorio",
                message="Inserisci la tipologia della spesa.",
                parent=self,
            )
            dialog.exec()
            self.category_edit.setFocus()
            return

        self.accept()
