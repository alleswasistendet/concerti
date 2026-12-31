import sqlite3
import sys
from pathlib import Path

from PySide6.QtCore import QDate, QSettings, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from database.database import (
    add_concert,
    add_future_concert,
    add_trip,
    get_overdue_future_concerts,
    initialize_database,
    update_concert,
    update_future_concert,
)

from .AlertDialog import AlertDialog
from .ArchivePage import ArchivePage
from .ConcertDialog import ConcertDialog
from .DashboardPage import DashboardPage
from .FutureEventsPage import FutureEventsPage
from .MultiSelectComboBox import MultiSelectComboBox
from .SettingsPage import SettingsPage
from .theme import apply_theme, get_dark_mode
from .TripDialog import TripDialog
from .TripExpensesDialog import TripExpensesDialog
from .TripsPage import TripsPage


class ConcertiApp(QMainWindow):
    concert_changed = Signal()

    def __init__(self):
        super().__init__()

        self.settings = QSettings("PythonConcerti", "Concerti")
        self.theme_mode = self.settings.value("appearance/theme", "system", type=str)
        self.dark_mode = get_dark_mode(self.theme_mode)

        geometry = self.settings.value("window/geometry")

        if geometry:
            self.restoreGeometry(geometry)
        else:
            self.resize(1600, 960)

        self.setWindowTitle("Concerti")

        # Principal widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Sidebar
        self.sidebar = QWidget()
        self.sidebar.setFixedWidth(64)
        self.sidebar.setObjectName("sidebar")

        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setContentsMargins(6, 24, 6, 16)

        sidebar_layout.addSpacing(30)

        # Navigation
        self.navigation = QButtonGroup(self)
        self.navigation.setExclusive(True)  # No multiple button selection admitted

        self.pages = QStackedWidget()

        self.dashboard_page = DashboardPage()
        self.concert_changed.connect(self.refresh_concerts)

        self.archive_page = ArchivePage()
        self.archive_page.edit_requested.connect(self.open_edit_concert_dialog)
        self.archive_page.concert_changed.connect(self.refresh_concerts)

        self.future_events_page = FutureEventsPage()
        self.future_events_page.edit_requested.connect(self.open_edit_concert_dialog)

        self.trips_page = TripsPage()
        self.trips_page.edit_requested.connect(self.open_trip_dialog)

        self.settings_page = SettingsPage(self.theme_mode)
        self.settings_page.theme_changed.connect(self.change_theme)
        self.settings_page.concerts_changed.connect(self.refresh_concerts)

        sections = [
            ("Dashboard\n(Ctrl+1)", self.dashboard_page, "layout-dashboard"),
            ("Archivio\n(Ctrl+2)", self.archive_page, "archive"),
            ("Eventi futuri\n(Ctrl+3)", self.future_events_page, "future-events"),
            ("Trasferte\n(Ctrl+4)", self.trips_page, "trips"),
        ]

        self.icon_path = Path(__file__).resolve().parent / "icons"
        self.sidebar_icon_buttons = {}

        icon_theme = "dark" if self.dark_mode else "light"

        for index, (name, page, icon_name) in enumerate(sections):
            button = QPushButton()
            button.setCheckable(True)
            button.setFixedSize(48, 48)
            button.setIcon(QIcon(str(self.icon_path / f"{icon_name}-{icon_theme}.svg")))
            button.setIconSize(QSize(24, 24))
            button.setToolTip(name)

            self.sidebar_icon_buttons[button] = icon_name

            self.navigation.addButton(button, index)
            sidebar_layout.addWidget(button, alignment=Qt.AlignmentFlag.AlignCenter)

            if index == 2:
                self.future_events_badge = QLabel(button)
                self.future_events_badge.setFixedSize(20, 20)
                self.future_events_badge.move(28, 0)
                self.future_events_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
                self.future_events_badge.setObjectName("futureEventsBadge")
                self.future_events_badge.hide()

            self.pages.addWidget(page)

        self.update_future_events_badge()

        # New event button
        self.new_concert_button = QPushButton()
        self.new_concert_button.setFixedSize(48, 48)
        self.new_concert_button.setIcon(
            QIcon(str(self.icon_path / f"plus-{icon_theme}.svg"))
        )
        self.new_concert_button.setIconSize(QSize(24, 24))
        self.new_concert_button.setToolTip("Nuovo evento\n(Ctrl+N)")
        self.new_concert_button.clicked.connect(self.open_new_concert_dialog)

        self.sidebar_icon_buttons[self.new_concert_button] = "plus"

        sidebar_layout.addWidget(
            self.new_concert_button, alignment=Qt.AlignmentFlag.AlignCenter
        )

        sidebar_layout.addStretch()

        # Settings button
        settings_button = QPushButton()
        settings_button.setCheckable(True)
        settings_button.setFixedSize(48, 48)
        settings_button.setIcon(
            QIcon(str(self.icon_path / f"settings-{icon_theme}.svg"))
        )
        settings_button.setIconSize(QSize(24, 24))
        settings_button.setToolTip("Impostazioni\n(Ctrl+,)")

        self.sidebar_icon_buttons[settings_button] = "settings"

        self.navigation.addButton(settings_button, 4)
        sidebar_layout.addWidget(
            settings_button, alignment=Qt.AlignmentFlag.AlignCenter
        )

        self.pages.addWidget(self.settings_page)

        # Link between navigation and pages
        self.navigation.idClicked.connect(self.change_page)

        self.navigation.button(0).setChecked(True)  # Set the default page

        # Window layout
        main_layout.addWidget(self.sidebar)
        main_layout.addWidget(self.pages)

        # Shortcut
        self.setup_shortcut()

    def create_page(self, title, description):
        page = QWidget()
        layout = QVBoxLayout(page)

        layout.setContentsMargins(40, 36, 40, 36)
        layout.setSpacing(16)

        heading = QLabel(title)
        heading.setObjectName("page_title")

        # subtitle = QLabel(description)

        layout.addWidget(heading)
        # layout.addWidget(subtitle)
        layout.addStretch()

        return page

    def change_page(self, index):
        self.pages.setCurrentIndex(index)
        self.navigation.button(index).setChecked(True)

        self.new_concert_button.setEnabled(index not in (3, 4))

        if index == 1:
            self.focus_archive_table(select_first=True)

        self.update_window_minimum_size()

    def open_new_concert_dialog(self):
        dialog = ConcertDialog(parent=self)

        if dialog.exec():
            concert = dialog.get_concert()

            try:
                if self.pages.currentWidget() == self.future_events_page:
                    add_future_concert(concert)
                else:
                    add_concert(concert)

                self.concert_changed.emit()

            except sqlite3.Error as error:
                dialog = AlertDialog(
                    title="Errore",
                    message=f"Impossibile salvare l'evento:\n{error}",
                    parent=self,
                )
                dialog.exec()

    def open_edit_concert_dialog(self, concert_id, concert):
        dialog = ConcertDialog(concert, parent=self)

        if dialog.exec():
            updated_concert = dialog.get_concert()

            try:
                if self.pages.currentWidget() == self.future_events_page:
                    update_future_concert(concert_id, updated_concert)
                else:
                    update_concert(concert_id, updated_concert)

                self.concert_changed.emit()

            except sqlite3.Error as error:
                dialog = AlertDialog(
                    title="Errore",
                    message=f"Impossibile aggiornare l'evento:\n{error}",
                    parent=self,
                )
                dialog.exec()

    def open_trip_dialog(self, trip_id, trip):
        if trip_id == 0:
            dialog = TripDialog(parent=self)

            if not dialog.exec():
                return

            try:
                add_trip(dialog.get_trip())
                self.concert_changed.emit()

            except sqlite3.Error as error:
                dialog = AlertDialog(
                    title="Errore",
                    message=f"Impossibile salvare la trasferta:\n{error}",
                    parent=self,
                )
                dialog.exec()

        else:
            dialog = TripExpensesDialog(trip_id, trip, self)
            dialog.exec()

            # Expenses are saved even if the dialog returns reject: the table needs to be updated anyway
            self.concert_changed.emit()

    def refresh_concerts(self):
        self.dashboard_page.refresh_data()
        self.archive_page.reload_concerts()
        self.future_events_page.reload_concerts()
        self.trips_page.reload_trips()
        self.update_future_events_badge()

    def update_sidebar_icons(self, dark: bool):
        icon_theme = "dark" if dark else "light"

        for button, icon_name in self.sidebar_icon_buttons.items():
            button.setIcon(QIcon(str(self.icon_path / f"{icon_name}-{icon_theme}.svg")))

    def update_future_events_badge(self):
        today = QDate.currentDate().toString("yyyy-MM-dd")
        overdue = get_overdue_future_concerts(today)

        count = len(overdue)

        self.future_events_badge.setText(str(count))
        self.future_events_badge.setVisible(count > 0)

    def change_theme(self, theme_mode: str):
        self.theme_mode = theme_mode

        self.settings.setValue("appearance/theme", theme_mode)

        app = QApplication.instance()
        apply_theme(app, theme_mode)

        self.dark_mode = get_dark_mode(theme_mode)

        self.update_sidebar_icons(self.dark_mode)

        for combo in self.findChildren(MultiSelectComboBox):
            combo.update_dropdown_icon(self.dark_mode)

    def update_window_minimum_size(self):
        current_page = self.pages.currentWidget()

        page_minimum = current_page.minimumSizeHint()

        # Minimum width
        central_layout = self.centralWidget().layout()
        central_minimum = central_layout.minimumSize()

        # Include the current page minimum
        minimum_width = max(
            central_minimum.width(),
            page_minimum.width() + self.sidebar.width(),
        )

        # Minimum height
        minimum_height = page_minimum.height()

        self.setMinimumSize(
            minimum_width,
            minimum_height,
        )

    def setup_shortcut(self):
        self.shortcuts = []

        # Navigation
        shortcuts = {
            "Ctrl+1": lambda: self.change_page(0),
            "Ctrl+2": lambda: self.change_page(1),
            "Ctrl+3": lambda: self.change_page(2),
            "Ctrl+4": lambda: self.change_page(3),
            "Ctrl+,": lambda: self.change_page(4),
            "Ctrl+N": self.open_new_concert_dialog,
            "Ctrl+F": self.focus_filters,
            "Ctrl+R": self.reset_current_filters,
        }

        for key, callback in shortcuts.items():
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut)
            shortcut.activated.connect(callback)
            self.shortcuts.append(shortcut)

        # Space: edit selected concert in Archive
        self.archive_space_shortcut = QShortcut(
            QKeySequence(Qt.Key.Key_Space),
            self.archive_page.table,
        )
        self.archive_space_shortcut.setContext(
            Qt.ShortcutContext.WidgetWithChildrenShortcut
        )
        self.archive_space_shortcut.activated.connect(
            self.edit_selected_concert_in_archive_page
        )

        # Space: edit selected concert in Future Events
        self.future_events_space_shortcut = QShortcut(
            QKeySequence(Qt.Key.Key_Space),
            self.future_events_page.table,
        )
        self.future_events_space_shortcut.setContext(
            Qt.ShortcutContext.WidgetWithChildrenShortcut
        )
        self.future_events_space_shortcut.activated.connect(
            self.edit_selected_concert_in_future_events_page
        )

        # Space: edit selected trip in Trips
        self.trips_space_shortcut = QShortcut(
            QKeySequence(Qt.Key.Key_Space),
            self.trips_page.table,
        )
        self.trips_space_shortcut.setContext(
            Qt.ShortcutContext.WidgetWithChildrenShortcut
        )
        self.trips_space_shortcut.activated.connect(
            self.edit_selected_trip_in_trips_page
        )

    def focus_filters(self):
        current_page = self.pages.currentWidget()

        if current_page is self.archive_page:
            # If filters are already open, close them
            if self.archive_page.filter_panel.maximumHeight() > 0:
                self.archive_page.year_filter.close_popup()
                self.archive_page.toggle_filters()
                self.focus_archive_table()
                return

            self.archive_page.toggle_filters()

            # Wait for the opening animation before showing the popup
            QTimer.singleShot(
                260,
                lambda: (
                    self.focus_filter_combo(self.archive_page.year_filter)
                    if self.pages.currentWidget() is self.archive_page
                    and self.archive_page.filter_panel.maximumHeight() > 0
                    else None
                ),
            )
        elif current_page is self.dashboard_page:
            self.focus_filter_combo(self.dashboard_page.year_filter)

    def focus_filter_combo(self, combo):
        if combo.popup.isVisible():
            combo.close_popup()
        else:
            combo.search_edit.setFocus()
            combo.show_popup()

    def focus_archive_table(self, select_first=False):
        table = self.archive_page.table
        proxy_model = self.archive_page.proxy_model

        if select_first:
            table.clearSelection()

            if proxy_model.rowCount() > 0:
                first_index = proxy_model.index(0, 0)
                table.selectRow(0)
                table.setCurrentIndex(first_index)

        table.setFocus()

    def reset_current_filters(self):
        current_page = self.pages.currentWidget()

        if current_page is self.archive_page:
            self.archive_page.reset_filters()
        elif current_page is self.dashboard_page:
            self.dashboard_page.reset_filters()

    def edit_selected_concert_in_archive_page(self):
        index = self.archive_page.table.currentIndex()

        if not index.isValid():
            return

        self.archive_page.edit_concert(index)

    def edit_selected_concert_in_future_events_page(self):
        index = self.future_events_page.table.currentIndex()

        if not index.isValid():
            return

        self.future_events_page.edit_concert(index)

    def edit_selected_trip_in_trips_page(self):
        index = self.trips_page.table.currentIndex()

        if not index.isValid():
            return

        self.trips_page.edit_trip(index)

    def closeEvent(self, event):
        self.settings.setValue("window/geometry", self.saveGeometry())
        event.accept()


def main():
    import os

    os.environ["QT_QPA_PLATFORMTHEME"] = "xdgdesktopportal"

    initialize_database()

    app = QApplication(sys.argv)

    app.setApplicationName("Concerti")
    app.setDesktopFileName("concerti")

    settings = QSettings("PythonConcerti", "Concerti")
    theme_mode = settings.value("appearance/theme", "system", type=str)

    apply_theme(app, theme_mode)

    window = ConcertiApp()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
