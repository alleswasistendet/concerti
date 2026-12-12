from PySide6.QtCore import QDate, Qt, QTimer
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QPushButton,
    QTableView,
    QVBoxLayout,
)

from database.database import get_overdue_future_concerts, move_future_concerts

from .ConcertTableModel import ConcertTableModel
from .ConfirmDialog import ConfirmDialog


class OverdueEventsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)

        self.setWindowTitle("Convalida eventi nel passato")
        self.resize(1100, 600)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        self.table = QTableView()
        self.model = ConcertTableModel()
        self.table.setModel(self.model)

        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableView.SelectionMode.ExtendedSelection)
        self.table.setSortingEnabled(False)

        self._columns_initialized = False

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setStretchLastSection(False)
        header.setMinimumSectionSize(50)

        layout.addWidget(self.table)

        buttons_layout = QHBoxLayout()

        self.select_all_button = QPushButton("Seleziona tutti")
        self.select_all_button.clicked.connect(self.table.selectAll)

        self.move_button = QPushButton("Sposta nell'Archivio")
        self.move_button.setEnabled(False)
        self.move_button.clicked.connect(self.move_selected_concerts)

        close_button = QPushButton("Chiudi")
        close_button.clicked.connect(self.reject)

        buttons_layout.addWidget(self.select_all_button)
        buttons_layout.addStretch()
        buttons_layout.addWidget(self.move_button)
        buttons_layout.addWidget(close_button)

        layout.addLayout(buttons_layout)

        self.table.selectionModel().selectionChanged.connect(self.update_move_button)

        shortcut = QShortcut(QKeySequence.StandardKey.SelectAll, self)
        shortcut.activated.connect(self.table.selectAll)

        today = QDate.currentDate().toString("yyyy-MM-dd")
        self.model.set_concerts(get_overdue_future_concerts(today))

        has_events = self.model.rowCount() > 0
        self.select_all_button.setEnabled(has_events)

    def showEvent(self, event):
        super().showEvent(event)

        if not self._columns_initialized:
            QTimer.singleShot(0, self.adjust_column_width)
            self._columns_initialized = True

    def adjust_column_width(self):
        # Width of the first seven columns based on their content
        for column in range(7):
            self.table.resizeColumnToContents(column)

        # Remaining space is equally shared by last two columns
        remaining_width = self.table.viewport().width() - sum(
            self.table.columnWidth(column) for column in range(7)
        )
        column_width = max(50, remaining_width // 2)

        self.table.setColumnWidth(7, column_width)
        self.table.setColumnWidth(8, column_width)

    def update_move_button(self):
        has_selection = bool(self.table.selectionModel().selectedRows())
        self.move_button.setEnabled(has_selection)

    def move_selected_concerts(self):
        selected_rows = self.table.selectionModel().selectedRows()

        if not selected_rows:
            return

        concert_ids = [self.model.concerts[index.row()][0] for index in selected_rows]
        count = len(concert_ids)

        message = (
            f"Spostare {count} eventi nell'Archivio?"
            if count > 1
            else "Spostare l'evento?"
        )

        dialog = ConfirmDialog(
            "Convalida eventi",
            message,
            "Sì",
            "No",
            self,
        )

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        move_future_concerts(concert_ids)
        self.accept()
