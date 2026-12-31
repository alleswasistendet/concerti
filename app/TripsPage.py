from PySide6.QtCore import QTimer, Signal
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

from database.database import delete_trip, get_trips

from .ConfirmDialog import ConfirmDialog
from .TripTableModel import TripTableModel


class TripsPage(QWidget):
    edit_requested = Signal(int, object)

    def __init__(self):
        super().__init__()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 36, 40, 36)
        layout.setSpacing(16)

        heading = QLabel("Trasferte")
        heading.setObjectName("pageHeading")
        layout.addWidget(heading)

        ### Table layout ###

        self.table = QTableView()
        self.model = TripTableModel()
        self.table.setModel(self.model)

        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableView.SelectionMode.ExtendedSelection)
        self.table.setSortingEnabled(False)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setStretchLastSection(False)
        header.setMinimumSectionSize(50)

        self._columns_initialized = False

        self.table.doubleClicked.connect(self.edit_trip)

        ### Buttons ###

        actions_layout = QHBoxLayout()

        self.add_button = QPushButton("Aggiungi")
        self.add_button.setToolTip("Ctrl+N")
        self.add_button.clicked.connect(self.add_trip)

        self.edit_button = QPushButton("Modifica")
        self.edit_button.clicked.connect(self.edit_selected_trip)
        self.edit_button.setEnabled(False)

        self.delete_button = QPushButton("Elimina")
        self.delete_button.clicked.connect(self.delete_selected_trips)
        self.delete_button.setEnabled(False)

        self.table.selectionModel().selectionChanged.connect(self.update_buttons)

        actions_layout.addWidget(self.add_button)
        actions_layout.addStretch()
        actions_layout.addWidget(self.edit_button)
        actions_layout.addWidget(self.delete_button)

        layout.addLayout(actions_layout)
        layout.addWidget(self.table)

        self.reload_trips()

    def reload_trips(self):
        self.model.set_trips(get_trips())

    def showEvent(self, event):
        super().showEvent(event)

        if not self._columns_initialized:
            QTimer.singleShot(0, self.adjust_column_width)
            self._columns_initialized = True

    def adjust_column_width(self):
        widths = [self.table.sizeHintForColumn(column) * 1.25 for column in range(4)]

        widths[0] *= 2
        widths[3] *= 3

        total_width = sum(widths)
        available_width = self.table.viewport().width()

        if total_width > available_width:
            scale = available_width / total_width
            widths = [int(width * scale) for width in widths]

        for column, width in enumerate(widths):
            self.table.setColumnWidth(column, width)

    def update_buttons(self):
        selected_rows = self.table.selectionModel().selectedRows()
        has_selection = bool(selected_rows)

        self.edit_button.setEnabled(len(selected_rows) == 1)
        self.delete_button.setEnabled(has_selection)

    def add_trip(self):
        self.edit_requested.emit(0, None)

    def edit_selected_trip(self):
        selected_rows = self.table.selectionModel().selectedRows()

        if not selected_rows:
            return

        self.edit_trip(selected_rows[0])

    def edit_trip(self, index):
        trip_id, trip, _, _ = self.model.trips[index.row()]
        self.edit_requested.emit(trip_id, trip)

    def delete_selected_trips(self):
        selected_rows = self.table.selectionModel().selectedRows()

        if not selected_rows:
            return

        trip_ids = [self.model.trips[index.row()][0] for index in selected_rows]

        count = len(trip_ids)
        message = (
            f"Eliminare {count} trasferte?" if count > 1 else "Eliminare la trasferta?"
        )

        dialog = ConfirmDialog(
            "Elimina trasferte",
            message,
            "Sì",
            "No",
            self.window(),
        )

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        for trip_id in trip_ids:
            delete_trip(trip_id)

        self.window().concert_changed.emit()
