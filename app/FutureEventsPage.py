from PySide6.QtCore import QDate, QTimer, Signal
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from database.database import (
    delete_future_concert,
    get_future_concerts,
    get_overdue_future_concerts,
    move_future_concerts,
)

from .ConcertTableModel import ConcertTableModel
from .ConfirmDialog import ConfirmDialog
from .OverdueEventsDialog import OverdueEventsDialog


class FutureEventsPage(QWidget):
    edit_requested = Signal(int, object)

    def __init__(self):
        super().__init__()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 36, 40, 36)
        layout.setSpacing(16)

        heading = QLabel("Eventi futuri")
        heading.setObjectName("pageHeading")

        layout.addWidget(heading)

        ### Table layout ###

        self.table = QTableView()
        self.model = ConcertTableModel()
        self.table.setModel(self.model)

        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableView.SelectionMode.ExtendedSelection)
        self.table.setSortingEnabled(False)

        # Header
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setStretchLastSection(False)
        header.setMinimumSectionSize(50)

        self._columns_initialized = False

        # Double click to update a selected line
        self.table.doubleClicked.connect(self.edit_concert)

        ### Buttons ###

        actions_layout = QHBoxLayout()

        self.validate_button = QPushButton("Convalida eventi nel passato")
        self.validate_button.clicked.connect(self.open_overdue_dialog)

        self.move_button = QPushButton("Sposta nell'Archivio")
        self.move_button.clicked.connect(self.move_selected_concerts)
        self.move_button.setEnabled(False)
        self.table.selectionModel().selectionChanged.connect(self.update_buttons)

        self.delete_button = QPushButton("Elimina")
        self.delete_button.clicked.connect(self.delete_selected_concerts)
        self.delete_button.setEnabled(False)

        actions_layout.addWidget(self.validate_button)
        actions_layout.addStretch()
        actions_layout.addWidget(self.move_button)
        actions_layout.addWidget(self.delete_button)

        layout.addLayout(actions_layout)

        layout.addWidget(self.table)

        self.reload_concerts()

    def reload_concerts(self):
        self.model.set_concerts(get_future_concerts())

        today = QDate.currentDate().toString("yyyy-MM-dd")
        overdue = get_overdue_future_concerts(today)

        self.validate_button.setEnabled(bool(overdue))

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

    def update_buttons(self):
        has_selection = bool(self.table.selectionModel().selectedRows())
        self.move_button.setEnabled(has_selection)
        self.delete_button.setEnabled(has_selection)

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
            "Sposta nell'Archivio",
            message,
            "Sì",
            "No",
            self.window(),
        )

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        move_future_concerts(concert_ids)
        self.window().refresh_concerts()

    def edit_concert(self, index):
        concert_id, concert = self.model.concerts[index.row()]
        self.edit_requested.emit(concert_id, concert)

    def delete_selected_concerts(self):
        selected_rows = self.table.selectionModel().selectedRows()

        if not selected_rows:
            return

        concert_ids = [self.model.concerts[index.row()][0] for index in selected_rows]
        count = len(concert_ids)

        message = f"Eliminare {count} eventi?" if count > 1 else "Eliminare l'evento?"

        dialog = ConfirmDialog(
            "Elimina eventi",
            message,
            "Sì",
            "No",
            self.window(),
        )

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        for concert_id in concert_ids:
            delete_future_concert(concert_id)

        self.window().refresh_concerts()

    def open_overdue_dialog(self):
        dialog = OverdueEventsDialog(self.window())

        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.window().refresh_concerts()
