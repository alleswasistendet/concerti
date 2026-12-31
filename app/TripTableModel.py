from typing import ClassVar

from PySide6.QtCore import QAbstractTableModel, QDate, Qt


class TripTableModel(QAbstractTableModel):
    HEADERS: ClassVar[list[str]] = [
        "Luogo",
        "Data inizio",
        "Data fine",
        "Prezzo totale",
    ]

    def __init__(self):
        super().__init__()
        self.trips = []

    def rowCount(self, parent=None):
        return len(self.trips)

    def columnCount(self, parent=None):
        return len(self.HEADERS)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if (
            role == Qt.ItemDataRole.DisplayRole
            and orientation == Qt.Orientation.Horizontal
        ):
            return self.HEADERS[section]

        return None

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None

        _, trip, total, complete = self.trips[index.row()]

        if role == Qt.ItemDataRole.DisplayRole:
            values = [
                trip.location,
                QDate.fromString(trip.start_date, "yyyy-MM-dd").toString("dd/MM/yyyy"),
                QDate.fromString(trip.end_date, "yyyy-MM-dd").toString("dd/MM/yyyy"),
                f"{total:,.2f} €" if complete else f"{total:,.2f} € (non completo)",
            ]
            return values[index.column()]

        return None

    def set_trips(self, trips):
        self.beginResetModel()
        self.trips = trips
        self.endResetModel()
