from PySide6.QtCore import QDate, QEasingCurve, QPropertyAnimation, Qt, QTimer, Signal
from PySide6.QtGui import QFontMetrics
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QCompleter,
    QDateEdit,
    QDialog,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from database.database import delete_concert, get_concerts
from database.statistics import compute_statistics

from .ConcertFilterProxyModel import ConcertFilterProxyModel
from .ConcertTableModel import ConcertTableModel
from .ConfirmDialog import ConfirmDialog
from .MultiSelectComboBox import MultiSelectComboBox
from .RangeSlider import RangeSlider


class ArchivePage(QWidget):
    concert_changed = Signal()
    edit_requested = Signal(int, object)

    def __init__(self):
        super().__init__()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 36, 40, 36)
        layout.setSpacing(16)

        heading = QLabel("Archivio")
        heading.setObjectName("pageHeading")

        ### Table layout ###

        self.table = QTableView()
        concerts = get_concerts()

        # Model
        self.model = ConcertTableModel(concerts)

        # Proxy model
        self.proxy_model = ConcertFilterProxyModel(self)
        self.proxy_model.setSourceModel(self.model)

        self.proxy_model.setSortRole(Qt.ItemDataRole.UserRole)

        # Assign proxy model to table
        self.table.setModel(self.proxy_model)

        self._date_sort_order = Qt.SortOrder.DescendingOrder
        self.proxy_model.sort(0, self._date_sort_order)

        # Header
        header = self.table.horizontalHeader()
        header.setSectionsClickable(True)
        header.sectionDoubleClicked.connect(self.sort_by_column)

        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setStretchLastSection(False)
        header.setMinimumSectionSize(50)

        self.table.setHorizontalScrollMode(QTableView.ScrollMode.ScrollPerPixel)
        self.table.setVerticalScrollMode(QTableView.ScrollMode.ScrollPerPixel)

        self.table.setMinimumHeight(
            header.sizeHint().height()
            + 2 * self.table.frameWidth()
            + 2 * self.table.verticalHeader().defaultSectionSize()
        )

        self._columns_initialized = False

        # Double click to update a selected line
        self.table.doubleClicked.connect(self.edit_concert)

        # Table
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)

        ### Filters ###

        # Month / year filter
        self.year_filter = MultiSelectComboBox()
        self.year_filter.search_edit.setPlaceholderText("Cerca anno...")

        self.month_filter = MultiSelectComboBox()
        self.month_filter.search_edit.setPlaceholderText("Cerca mese...")

        years = {concert.date[:4] for _, concert in self.model.concerts if concert.date}
        self.month_names = [
            "Gennaio",
            "Febbraio",
            "Marzo",
            "Aprile",
            "Maggio",
            "Giugno",
            "Luglio",
            "Agosto",
            "Settembre",
            "Ottobre",
            "Novembre",
            "Dicembre",
        ]

        self.year_filter.set_options(years, reverse=True)
        self.month_filter.set_options(self.month_names, sort=False)

        self.year_filter.selectionChanged.connect(
            lambda values: self.update_calendar_filter("year")
        )
        self.month_filter.selectionChanged.connect(
            lambda values: self.update_calendar_filter("month")
        )

        # Base date filter
        dates = [
            QDate.fromString(concert.date, Qt.DateFormat.ISODate)
            for _, concert in self.model.concerts
        ]
        self.min_date_in_table = min(dates) if dates else QDate.currentDate()
        self.max_date_in_table = max(dates) if dates else QDate.currentDate()

        self.date_from_check = QCheckBox("Data da")
        self.date_from_check.setChecked(False)
        self.date_from_edit = QDateEdit(self.min_date_in_table)
        self.date_from_edit.setCalendarPopup(True)
        self.date_from_edit.setDisplayFormat("dd/MM/yyyy")

        self.date_to_check = QCheckBox("a")
        self.date_to_check.setChecked(False)
        self.date_to_edit = QDateEdit(self.max_date_in_table)
        self.date_to_edit.setCalendarPopup(True)
        self.date_to_edit.setDisplayFormat("dd/MM/yyyy")

        self.date_from_check.toggled.connect(self.update_date_filter)
        self.date_to_check.toggled.connect(self.update_date_filter)
        self.date_from_edit.dateChanged.connect(self.update_date_filter)
        self.date_to_edit.dateChanged.connect(self.update_date_filter)

        self.date_from_edit.dateChanged.connect(
            lambda: self.date_from_check.setChecked(True)
        )
        self.date_to_edit.dateChanged.connect(
            lambda: self.date_to_check.setChecked(True)
        )

        # Price filter
        self.price_label = QLabel("Prezzo")

        self.price_slider = RangeSlider()

        self.price_min_label = QLabel("0.00 €")
        self.price_max_label = QLabel("0.00 €")

        self.price_slider.rangeChanged.connect(self.update_price_filter)

        self.update_price_slider_range()

        # Text filters
        self.text_filters = {}

        text_columns = {
            1: "Luogo",
            2: "Istituzione",
            3: "Titolo",
            5: "Tipologia",
            6: "Sottotipologia",
            7: "Programma",
            8: "Commento",
        }

        text_filter_layout = QFormLayout()
        text_filter_layout.setSpacing(8)

        for column, label in text_columns.items():
            if column in (1, 2, 5, 6):  # City, Institution, Typology, Subtypology
                value_combo = MultiSelectComboBox()
                value_combo.set_options(self.get_column_values(column))

                value_combo.selectionChanged.connect(
                    lambda values, col=column: self.update_multi_column_filter(
                        col, values
                    )
                )

                mode_combo = None
            else:
                value_combo = QComboBox()
                value_combo.setEditable(True)

                value_combo.setSizeAdjustPolicy(
                    QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
                )
                value_combo.setMinimumContentsLength(20)

                value_combo.addItem("")
                value_combo.addItems(self.get_column_values(column))
                value_combo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
                value_combo.setPlaceholderText(label)

                completer = value_combo.completer()
                completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
                completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)

                value_combo.currentTextChanged.connect(
                    lambda value, col=column: self.update_text_filter(col)
                )

                if column == 3:  # Title
                    mode_combo = QComboBox()
                    mode_combo.addItem("Contiene", "contains")
                    mode_combo.addItem("Uguale a", "exact")

                    mode_combo.currentIndexChanged.connect(
                        lambda value, col=column: self.update_text_filter(col)
                    )
                else:
                    mode_combo = None

            self.text_filters[column] = (value_combo, mode_combo)

            row_layout = QHBoxLayout()
            row_layout.addWidget(value_combo, 1)

            if mode_combo is not None:
                row_layout.addWidget(mode_combo)

            text_filter_layout.addRow(label, row_layout)

        # Filters layout
        # - First column: dates and price
        filters_grid = QGridLayout()
        filters_grid.setHorizontalSpacing(12)
        filters_grid.setVerticalSpacing(12)

        filters_grid.addWidget(self.year_filter, 0, 1)
        filters_grid.addWidget(self.month_filter, 0, 3)

        filters_grid.addWidget(self.date_from_check, 1, 0)
        filters_grid.addWidget(self.date_from_edit, 1, 1)
        filters_grid.addWidget(self.date_to_check, 1, 2)
        filters_grid.addWidget(self.date_to_edit, 1, 3)

        price_filter_layout = QGridLayout()
        price_filter_layout.setContentsMargins(0, 0, 0, 0)
        price_filter_layout.setVerticalSpacing(2)
        price_filter_layout.setColumnStretch(1, 1)

        price_filter_layout.addWidget(
            self.price_label, 0, 0, alignment=Qt.AlignmentFlag.AlignVCenter
        )

        price_filter_layout.addWidget(self.price_slider, 0, 1)

        price_values_layout = QHBoxLayout()
        price_values_layout.setContentsMargins(0, 0, 0, 0)

        price_values_layout.addWidget(self.price_min_label)
        price_values_layout.addStretch()
        price_values_layout.addWidget(self.price_max_label)

        price_filter_layout.addLayout(price_values_layout, 1, 1)

        filters_grid.addLayout(price_filter_layout, 2, 0, 1, 4)

        # - Actual filters layout
        filters_layout = QHBoxLayout()
        filters_layout.setSpacing(24)

        filters_layout.addLayout(filters_grid)
        filters_layout.addLayout(text_filter_layout, 1)

        filters_layout.setAlignment(filters_grid, Qt.AlignmentFlag.AlignCenter)
        filters_layout.setAlignment(text_filter_layout, Qt.AlignmentFlag.AlignTop)

        # Animated filters panel
        self.filter_panel = QWidget()
        self.filter_panel.setLayout(filters_layout)
        self.filter_panel.setMaximumHeight(0)
        self.filter_panel.setMinimumHeight(0)

        self.filters_animation = QPropertyAnimation(
            self.filter_panel, b"maximumHeight", self
        )
        self.filters_animation.setDuration(250)
        self.filters_animation.setEasingCurve(QEasingCurve.Type.InOutCubic)

        self.filters_animation.finished.connect(self.filter_panel.updateGeometry)
        self.filters_animation.finished.connect(self.updateGeometry)
        self.filters_animation.finished.connect(self.update_filter_panel_minimum_height)

        ### Statistics ###

        self.event_stat = QLabel("Eventi: 0")
        self.total_price_stat = QLabel("Totale: 0.00 €")
        self.average_price_stat = QLabel("Prezzo medio: —")

        statistics_layout = QHBoxLayout()
        statistics_layout.addWidget(self.total_price_stat)
        statistics_layout.addWidget(self.average_price_stat)
        statistics_layout.addStretch()
        statistics_layout.addWidget(self.event_stat)

        ### Buttons ###
        # Delete button
        self.delete_button = QPushButton("Elimina")
        self.delete_button.setObjectName("delete_button")
        self.delete_button.setEnabled(False)
        self.delete_button.clicked.connect(self.delete_selected_concerts)

        self.table.selectionModel().selectionChanged.connect(self.update_delete_button)

        delete_button_layout = QHBoxLayout()
        delete_button_layout.addStretch()
        delete_button_layout.addWidget(self.delete_button)

        # Toggle filters button
        self.toggle_filters_button = QPushButton("Filtri")
        self.toggle_filters_button.setToolTip("Ctrl+F")
        self.toggle_filters_button.setObjectName("toggle_filters_button")
        self.toggle_filters_button.clicked.connect(self.toggle_filters)

        # Reset filters button
        self.reset_filters_button = QPushButton("Reset")
        self.reset_filters_button.setToolTip("Ctrl+R")
        self.reset_filters_button.setObjectName("reset_filters_button")
        self.reset_filters_button.clicked.connect(self.reset_filters)

        ### Page layout ###
        header_layout = QGridLayout()
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setHorizontalSpacing(12)

        header_layout.addWidget(
            self.toggle_filters_button, 0, 0, alignment=Qt.AlignmentFlag.AlignRight
        )
        header_layout.addWidget(
            self.reset_filters_button, 0, 1, alignment=Qt.AlignmentFlag.AlignLeft
        )

        header_layout.setColumnStretch(0, 1)
        header_layout.setColumnStretch(1, 1)

        layout.addWidget(heading)
        layout.addLayout(header_layout)
        layout.addWidget(self.filter_panel)
        layout.addLayout(delete_button_layout)
        layout.addWidget(self.table)
        layout.addLayout(statistics_layout)

        # Assign statistics
        self.proxy_model.modelReset.connect(lambda *args: self.update_statistics())
        self.proxy_model.layoutChanged.connect(lambda *args: self.update_statistics())
        self.proxy_model.rowsInserted.connect(lambda *args: self.update_statistics())
        self.proxy_model.rowsRemoved.connect(lambda *args: self.update_statistics())
        self.update_statistics()

    ###############
    ### Methods ###
    ###############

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

    def sort_by_column(self, column):
        if column != 0:
            return

        if not hasattr(self, "_date_sort_order"):
            self._date_sort_order = Qt.SortOrder.DescendingOrder
        else:
            self._date_sort_order = (
                Qt.SortOrder.AscendingOrder
                if self._date_sort_order == Qt.SortOrder.DescendingOrder
                else Qt.SortOrder.DescendingOrder
            )

        self.proxy_model.sort(column, self._date_sort_order)

    def reload_concerts(self):
        self.model.beginResetModel()
        self.model.concerts = get_concerts()
        self.model.endResetModel()

        self.refresh_filter_values()

    def edit_concert(self, proxy_index):
        source_index = self.proxy_model.mapToSource(proxy_index)

        concert_id, concert = self.model.concerts[source_index.row()]

        self.edit_requested.emit(concert_id, concert)

    def get_column_values(self, column):
        values = set()

        for row in range(len(self.model.concerts)):
            if not self.proxy_model.row_matches_filters(row, excluded_column=column):
                continue

            index = self.model.index(row, column)
            value = self.model.data(index, Qt.ItemDataRole.DisplayRole)

            if value:
                values.add(str(value))

        unique_values = {value.casefold(): value for value in values}

        return sorted(unique_values.values(), key=str.casefold)

    def get_calendar_values(self, excluded_calendar):
        years = set()
        months = set()

        for row, (_, concert) in enumerate(self.model.concerts):
            if not self.proxy_model.row_matches_filters(
                row,
                excluded_calendar=excluded_calendar,
            ):
                continue

            if not concert.date:
                continue

            years.add(concert.date[:4])
            months.add(int(concert.date[5:7]))

        return years, months

    def delete_selected_concerts(self):
        selected_rows = self.table.selectionModel().selectedRows()

        if not selected_rows:
            return

        source_rows = [self.proxy_model.mapToSource(index) for index in selected_rows]
        concert_ids = [self.model.concerts[index.row()][0] for index in source_rows]
        count = len(concert_ids)

        message = f"Eliminare {count} eventi?" if count > 1 else "Eliminare l'evento?"

        dialog = ConfirmDialog(
            "Elimina",
            message,
            "Sì",
            "No",
            self.window(),
        )

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        for concert_id in concert_ids:
            delete_concert(concert_id)

        self.concert_changed.emit()

    def update_delete_button(self):
        selected_rows = self.table.selectionModel().selectedRows()
        self.delete_button.setEnabled(bool(selected_rows))

    def update_date_filter(self):
        date_from = (
            self.date_from_edit.date() if self.date_from_check.isChecked() else None
        )

        date_to = self.date_to_edit.date() if self.date_to_check.isChecked() else None

        self.proxy_model.set_date_range(date_from, date_to)
        self.refresh_filter_options()

    def update_calendar_filter(self, excluded_calendar=None):
        years = self.year_filter.selected_values()

        months = [
            self.month_names.index(month) + 1
            for month in self.month_filter.selected_values()
        ]

        self.proxy_model.set_calendar_filters(years=years, months=months)

        self.refresh_filter_options(excluded_calendar=excluded_calendar)

    def update_price_filter(self, min_price, max_price):
        self.price_min_label.setText(f"{min_price / 100:,.2f} €")
        self.price_max_label.setText(f"{max_price / 100:,.2f} €")
        self.proxy_model.set_price_range(min_price / 100, max_price / 100)
        self.refresh_filter_options()

    def update_price_slider_range(self):
        prices = [
            concert.price
            for _, concert in self.model.concerts
            if concert.price is not None
        ]

        min_price = round(min(prices) * 100) if prices else 0
        max_price = round(max(prices) * 100) if prices else 0

        self.price_slider.setRange(min_price, max_price)
        self.price_slider.setValues(min_price, max_price)

        self.price_min_label.setText(f"{min_price / 100:,.2f} €")
        self.price_max_label.setText(f"{max_price / 100:,.2f} €")

        self.proxy_model.set_price_range()

    def update_text_filter(self, column):
        value_combo, mode_combo = self.text_filters[column]

        value = value_combo.currentText().strip()

        if column in (1, 2, 5, 6):  # City, Institution, Typology, Subtypology
            mode = "exact"
        elif column in (7, 8):  # Program, Comment
            mode = "all_words"
        else:
            mode = mode_combo.currentData()  # Title

        self.proxy_model.set_column_filter(column, value, mode)
        self.refresh_filter_options(excluded_column=column)

    def update_multi_column_filter(self, column, values):
        self.proxy_model.set_column_filter(column, values, mode="any")
        self.refresh_filter_options(excluded_column=column)

    def refresh_filter_options(self, excluded_column=None, excluded_calendar=None):
        if not hasattr(self, "text_filters"):
            return

        # Update year
        if excluded_calendar != "year":
            years, _ = self.get_calendar_values("year")
            self.year_filter.set_options(years, reverse=True)

        # Update month
        if excluded_calendar != "month":
            _, months = self.get_calendar_values("month")
            self.month_filter.set_options(
                [self.month_names[month - 1] for month in sorted(months)], sort=False
            )

        # Update column filters
        if hasattr(self, "text_filters"):
            for column, (value_combo, _) in self.text_filters.items():
                if column == excluded_column:
                    continue

                new_options = self.get_column_values(column)

                if isinstance(value_combo, MultiSelectComboBox):
                    value_combo.set_options(new_options)
                else:
                    current_value = value_combo.currentText()

                    value_combo.blockSignals(True)
                    value_combo.clear()
                    value_combo.addItem("")
                    value_combo.addItems(new_options)
                    value_combo.setCurrentText(current_value)
                    value_combo.blockSignals(False)

    def refresh_filter_values(self):
        ### Refresh date filters ###
        years = {concert.date[:4] for _, concert in self.model.concerts if concert.date}

        months = {
            int(concert.date[5:7]) for _, concert in self.model.concerts if concert.date
        }

        self.year_filter.set_options(years, reverse=True)

        self.month_filter.set_options(
            [self.month_names[month - 1] for month in sorted(months)], sort=False
        )

        ### Refresh price filter ###
        # Current slider range
        old_min = self.price_slider.minimum
        old_max = self.price_slider.maximum

        # Current selected range
        current_min = self.price_slider.lower_value
        current_max = self.price_slider.upper_value

        # Check if the price filter has been modified
        price_filter_unchanged = current_min == old_min and current_max == old_max

        # New price range from source model
        prices = [
            concert.price
            for _, concert in self.model.concerts
            if concert.price is not None
        ]

        min_price = round(min(prices) * 100) if prices else 0
        max_price = round(max(prices) * 100) if prices else 0

        if price_filter_unchanged:
            # Extend filter to the new price range
            current_min = min_price
            current_max = max_price
        else:
            # Preserve the filtered price selection
            current_min = max(current_min, min_price)
            current_max = min(current_max, max_price)

        current_min = min(current_min, current_max)

        # Update slider
        self.price_slider.setRange(min_price, max_price)
        self.price_slider.setValues(current_min, current_max)

        # Update labels
        self.price_min_label.setText(f"{current_min / 100:,.2f} €")
        self.price_max_label.setText(f"{current_max / 100:,.2f} €")

        ### Refresh text filters ###
        for column, (value_combo, _) in self.text_filters.items():
            if isinstance(value_combo, MultiSelectComboBox):
                current_values = value_combo.selected_values()

                value_combo.blockSignals(True)
                value_combo.set_options(self.get_column_values(column))
                value_combo.set_selected_values(current_values)
                value_combo.blockSignals(False)
            else:
                current_value = value_combo.currentText()

                value_combo.blockSignals(True)
                value_combo.clear()
                value_combo.addItem("")
                value_combo.addItems(self.get_column_values(column))
                value_combo.setCurrentText(current_value)
                value_combo.blockSignals(False)

    def toggle_filters(self):
        self.filters_animation.stop()

        if self.filter_panel.maximumHeight() == 0:
            self.filters_animation.setStartValue(0)
            self.filters_animation.setEndValue(self.filter_panel.sizeHint().height())
            self.toggle_filters_button.setText("Nascondi filtri")
        else:
            self.filter_panel.setMinimumHeight(0)
            self.filters_animation.setStartValue(self.filter_panel.maximumHeight())
            self.filters_animation.setEndValue(0)
            self.toggle_filters_button.setText("Filtri")

        self.filters_animation.start()

    def reset_filters(self):
        # Year and month
        self.year_filter.set_selected_values([str(QDate.currentDate().year())])
        self.year_filter.clear_search()
        self.month_filter.clear()

        # Base date
        self.date_to_check.setChecked(False)
        self.date_from_edit.setDate(self.min_date_in_table)
        self.date_to_edit.setDate(self.max_date_in_table)
        self.date_from_check.setChecked(False)

        # Price
        self.price_slider.setValues(
            self.price_slider.minimum, self.price_slider.maximum
        )

        # Text
        for column, (value_combo, mode_combo) in self.text_filters.items():
            if isinstance(value_combo, MultiSelectComboBox):
                value_combo.clear()
            else:
                value_combo.setCurrentText("")

            if mode_combo is not None:
                mode_combo.setCurrentIndex(0)

        # Reset proxy filters
        self.proxy_model.set_date_range()
        self.proxy_model.set_calendar_filters()
        self.proxy_model.set_price_range()

        for column in self.text_filters:
            if column in (1, 2, 5, 6):
                self.proxy_model.set_column_filter(column, [], "any")
            self.proxy_model.set_column_filter(column, "")

    def update_filter_panel_minimum_height(self):
        if self.filter_panel.maximumHeight() == 0:
            self.filter_panel.setMinimumHeight(0)
        else:
            self.filter_panel.setMinimumHeight(self.filter_panel.sizeHint().height())

        self.updateGeometry()

        window = self.window()

        if window.pages.currentWidget() is self:
            window.update_window_minimum_size()

    def compute_statistics(self):
        concerts = [
            self.model.concerts[
                self.proxy_model.mapToSource(self.proxy_model.index(row, 0)).row()
            ][1]
            for row in range(self.proxy_model.rowCount())
        ]

        return compute_statistics(concerts)

    def update_statistics(self):
        statistics = self.compute_statistics()

        self.event_stat.setText(f"Eventi: {statistics['event_count']:,.0f}")
        self.total_price_stat.setText(f"Totale: {statistics['total_price']:,.2f} €")

        average_price = statistics["average_price"]
        self.average_price_stat.setText(
            f"Prezzo medio: {average_price:,.2f} €"
            if average_price is not None
            else "Prezzo medio: —"
        )

        metrics = QFontMetrics(self.total_price_stat.font())
        self.total_price_stat.setFixedWidth(
            metrics.horizontalAdvance("Totale: 99.999,99€")
        )
        self.average_price_stat.setFixedWidth(
            metrics.horizontalAdvance("Prezzo medio: 999,99€")
        )
