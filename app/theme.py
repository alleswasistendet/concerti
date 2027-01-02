import subprocess
from pathlib import Path

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

LIGHT_COLORS = {
    QPalette.ColorRole.Window: "#f6f5f4",
    QPalette.ColorRole.WindowText: "#242424",
    QPalette.ColorRole.Base: "#ffffff",
    QPalette.ColorRole.AlternateBase: "#f0efed",
    QPalette.ColorRole.Text: "#242424",
    QPalette.ColorRole.Button: "#e8e7e5",
    QPalette.ColorRole.ButtonText: "#242424",
    QPalette.ColorRole.Highlight: "#777f8c",
    QPalette.ColorRole.HighlightedText: "#ffffff",
}

DARK_COLORS = {
    QPalette.ColorRole.Window: "#222225",
    QPalette.ColorRole.WindowText: "#f5f5f5",
    QPalette.ColorRole.Base: "#1d1d20",
    QPalette.ColorRole.AlternateBase: "#2b2b30",
    QPalette.ColorRole.Text: "#f5f5f5",
    QPalette.ColorRole.Button: "#2b2b30",
    QPalette.ColorRole.ButtonText: "#f5f5f5",
    QPalette.ColorRole.Highlight: "#777f8c",
    QPalette.ColorRole.HighlightedText: "#ffffff",
}


def is_dark_mode() -> bool:
    """Check if GNOME is using dark mode."""

    try:
        result = subprocess.run(
            [
                "gsettings",
                "get",
                "org.gnome.desktop.interface",
                "color-scheme",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        return result.stdout.strip().strip("'") == "prefer-dark"
    except (subprocess.SubprocessError, FileNotFoundError):
        return False


def get_dark_mode(theme_mode: str = "system") -> bool:
    """Determine whether the application should use dark mode."""
    if theme_mode == "dark":
        return True
    if theme_mode == "light":
        return False

    return is_dark_mode()


def apply_theme(app: QApplication, theme_mode: str = "system") -> None:
    """Apply a palette in line with GNOME mode."""
    dark = get_dark_mode(theme_mode)
    colors = DARK_COLORS if dark else LIGHT_COLORS

    palette = QPalette()

    for role, color in colors.items():
        palette.setColor(role, QColor(color))

    app.setPalette(palette)
    app.setStyleSheet(get_stylesheet(dark))


def get_stylesheet(dark: bool) -> str:
    """Return the application stylesheet for the active theme."""

    colors = {
        "background": "#222225" if dark else "#f6f5f4",
        "surface": "#222225" if dark else "#ffffff",
        "alternate": "#2b2b30" if dark else "#f0efed",
        "text": "#f5f5f5" if dark else "#242424",
        "secondary_text": "#b8b8be" if dark else "#777777",
        "border": "#45454b" if dark else "#d5d4d2",
        "button": "#2b2b30" if dark else "#e8e7e5",
        "button_hover": "#35353b" if dark else "#deddda",
        "badge": "#d64545",
        "badge_text": "#ffffff",
        "sidebar": "#2b2b30" if dark else "#eeedeb",
        "sidebar_border": "#45454b" if dark else "#d5d4d2",
        "sidebar_text": "#e5e5e8" if dark else "#454545",
        "sidebar_hover": "#35353b" if dark else "#deddda",
        "sidebar_checked": "#414147" if dark else "#d5d4d2",
        "section_divider": "#505050" if dark else "#D0D0D0",
        "accent": "#777f8c",
        "accent_text": "#ffffff",
        "disabled": "#888888",
    }

    icon_name = "chevron-down-light.svg" if dark else "chevron-down-dark.svg"
    icon_path = Path(__file__).resolve().parent / "icons" / icon_name

    return f"""
        /* Page heading */
        QLabel#pageHeading {{
            font-size: 24px;
            font-weight: 600;
            color: {colors["text"]};
        }}

        /* Section heading */
        QLabel#sectionHeading {{
            font-size: 18px;
            font-weight: 600;
            color: {colors["text"]};
        }}

        QLabel#dashboardSectionHeading {{
            font-size: 15px;
            font-weight: 600;
            color: {colors["text"]};
            padding-bottom: 6px;
        }}

        /* Settings text */
        QLabel#settingTitle {{
            font-size: 14px;
            font-weight: normal;
        }}

        /* Section divider */
        QFrame#sectionDivider {{
            background-color: {colors["section_divider"]};
            border: none;
            max-height: 1px;
        }}

        /* General buttons */
        QPushButton {{
            background-color: {colors["button"]};
            color: {colors["text"]};
            border: 1px solid {colors["border"]};
            border-radius: 7px;
            padding: 6px 12px;
        }}

        QPushButton:hover {{
            background-color: {colors["button_hover"]};
        }}

        QPushButton:pressed {{
            background-color: {colors["accent"]};
            color: {colors["accent_text"]};
        }}

        QPushButton:disabled {{
            color: {colors["disabled"]};
            background-color: {colors["background"]};
        }}

        /* Sidebar */
        QWidget#sidebar {{
            background-color: {colors["sidebar"]};
            border-right: 1px solid {colors["sidebar_border"]};
        }}

        QWidget#sidebar QPushButton {{
            background-color: transparent;
            color: {colors["sidebar_text"]};
            border: none;
            border-radius: 9px;
            padding: 0px;
        }}

        QWidget#sidebar QPushButton:hover {{
            background-color: {colors["sidebar_hover"]};
        }}

        QWidget#sidebar QPushButton:checked {{
            background-color: {colors["sidebar_checked"]};
        }}

        /* Future events badge */
        QLabel#futureEventsBadge {{
            background-color: {colors["badge"]};
            color: {colors["badge_text"]};
            border-radius: 10px;
            font-size: 11px;
            font-weight: bold;
        }}

        /* Statistics cards */
        QFrame#statCard {{
            background-color: {colors["alternate"]};
            border: 1px solid {colors["border"]};
            border-radius: 8px;
        }}

        /* Statistics card title */
        QLabel#statTitle {{
            color: {colors["disabled"]};
            font-size: 14px;
            font-weight: 500;
        }}

        /* Statistics card value */
        QLabel#statValue {{
            color: {colors["text"]};
            font-size: 28px;
            font-weight: 600;
        }}

        /* Statistics card subtitle */
        QLabel#statSubtitle {{
            color: {colors["text"]};
            font-size: 13px;
        }}

        QFrame#chartCard {{
            background-color: {colors["alternate"]};
            border: 1px solid {colors["border"]};
            border-radius: 8px;
        }}

        QLabel#chartTitle {{
            color: {colors["text"]};
            font-size: 15px;
            font-weight: 600;
            background-color: transparent;
            border: none;
        }}

        /* Text input fields */
        QLineEdit,
        QTextEdit,
        QPlainTextEdit,
        QSpinBox,
        QDoubleSpinBox {{
            background-color: {colors["surface"]};
            color: {colors["text"]};
            border: 1px solid {colors["border"]};
            border-radius: 6px;
            padding: 5px 8px;
            selection-background-color: {colors["accent"]};
            selection-color: {colors["accent_text"]};
        }}

        QLineEdit:hover,
        QTextEdit:hover,
        QPlainTextEdit:hover,
        QSpinBox:hover,
        QDoubleSpinBox:hover {{
            border-color: {colors["secondary_text"]};
        }}

        QLineEdit:focus,
        QTextEdit:focus,
        QPlainTextEdit:focus,
        QSpinBox:focus,
        QDoubleSpinBox:focus {{
            border: 1px solid {colors["accent"]};
        }}

        QLineEdit:disabled,
        QTextEdit:disabled,
        QPlainTextEdit:disabled,
        QSpinBox:disabled,
        QDoubleSpinBox:disabled {{
            color: {colors["disabled"]};
        }}

        /* Context menus */
        QMenu {{
            background-color: {colors["sidebar"]};
            color: {colors["text"]};
            border: 1px solid {colors["border"]};
            border-radius: 8px;
            padding: 5px;
        }}

        QMenu::item {{
            padding: 7px 24px;
            border-radius: 5px;
        }}

        QMenu::item:selected {{
            background-color: {colors["sidebar_hover"]};
            color: {colors["text"]};
        }}

        QMenu::separator {{
            height: 1px;
            background-color: {colors["border"]};
            margin: 5px 8px;
        }}

        /* Date fields */
        QDateEdit {{
            background-color: {colors["button"]};
            color: {colors["text"]};
            border: 1px solid {colors["border"]};
            border-radius: 5px;
            padding: 2px 8px;
        }}

        QDateEdit:hover {{
            background-color: {colors["button_hover"]};
        }}

        QDateEdit:focus {{
            border: 1px solid {colors["accent"]};
        }}

        QDateEdit:disabled {{
            color: {colors["disabled"]};
        }}

        QDateEdit::drop-down {{
            subcontrol-origin: padding;
            subcontrol-position: top right;
            width: 20px;
            border: none;
            border-left: 1px solid {colors["border"]};
        }}

        QDateEdit::down-arrow {{
            image: url("{icon_path.as_posix()}");
            width: 10px;
            height: 10px;
        }}

        /* Calendar popup */
        QCalendarWidget {{
            background-color: {colors["surface"]};
            color: {colors["text"]};
        }}

        QCalendarWidget QWidget {{
            background-color: {colors["surface"]};
            color: {colors["text"]};
        }}

        QCalendarWidget QToolButton {{
            background-color: {colors["button"]};
            color: {colors["text"]};
            border: 1px solid {colors["border"]};
            border-radius: 5px;
            padding: 4px 8px;
            min-height: 22px;
        }}

        QCalendarWidget QToolButton:hover {{
            background-color: {colors["button_hover"]};
        }}

        QCalendarWidget QToolButton:pressed {{
            background-color: {colors["accent"]};
            color: {colors["accent_text"]};
        }}

        QCalendarWidget QAbstractItemView {{
            background-color: {colors["surface"]};
            alternate-background-color: {colors["alternate"]};
            color: {colors["text"]};
            border: 1px solid {colors["border"]};
            border-radius: 5px;
            selection-background-color: {colors["accent"]};
            selection-color: {colors["accent_text"]};
            outline: none;
            gridline-color: {colors["border"]};
        }}

        /* Archive table */
        QTableView {{
            background-color: {colors["surface"]};
            alternate-background-color: {colors["alternate"]};
            color: {colors["text"]};
            selection-background-color: {colors["accent"]};
            selection-color: {colors["accent_text"]};
            gridline-color: {colors["border"]};
            border: 1px solid {colors["border"]};
            border-radius: 6px;
        }}

        QTableView::item {{
            padding: 5px;
        }}

        QHeaderView::section {{
            background-color: {colors["alternate"]};
            color: {colors["text"]};
            border: none;
            border-bottom: 1px solid {colors["border"]};
            padding: 5px;
        }}

        /* Multi-select list */
        QListWidget {{
            background-color: {colors["surface"]};
            color: {colors["text"]};
            border: 1px solid {colors["border"]};
            border-radius: 5px;
            outline: none;
        }}

        QListWidget::item {{
            padding: 4px;
        }}

        QListWidget::item:selected {{
            background-color: {colors["alternate"]};
            color: {colors["text"]};
        }}

        QListWidget::indicator:unchecked {{
            width: 14px;
            height: 14px;
            border: 1px solid {colors["disabled"]};
            border-radius: 3px;
            background-color: {colors["surface"]};
        }}

        QListWidget::indicator:checked {{
            width: 14px;
            height: 14px;
            border: 1px solid {colors["accent"]};
            border-radius: 3px;
            background-color: {colors["accent"]};
        }}

        /* Dropdown menus */
        QComboBox {{
            background-color: {colors["button"]};
            color: {colors["text"]};
            border: 1px solid {colors["border"]};
            border-radius: 7px;
            padding: 6px 12px;
        }}

        QComboBox:hover {{
            background-color: {colors["button_hover"]};
        }}

        QComboBox:focus {{
            border: 1px solid {colors["accent"]};
        }}

        QComboBox:disabled {{
            color: {colors["disabled"]};
        }}

        QComboBox::drop-down {{
            subcontrol-origin: padding;
            subcontrol-position: top right;
            width: 20px;
            border: none;
            border-left: 1px solid {colors["border"]};
        }}

        QComboBox::down-arrow {{
            image: url("{icon_path.as_posix()}");
            width: 10px;
            height: 10px;
        }}

        QComboBox QAbstractItemView {{
            background-color: {colors["surface"]};
            color: {colors["text"]};
            border: 1px solid {colors["border"]};
            selection-background-color: {colors["accent"]};
            selection-color: {colors["accent_text"]};
            outline: none;
            padding: 2px;
        }}

        /* Editable combo box text field */
        QComboBox QLineEdit {{
            background-color: transparent;
            color: {colors["text"]};
            border: none;
            padding: 0px;
        }}

        /* Multi-select filter */
        QWidget#multiSelectComboBox {{
            background-color: {colors["button"]};
            border: 1px solid {colors["border"]};
            border-radius: 7px;
        }}

        QWidget#multiSelectComboBox QLineEdit {{
            background-color: transparent;
            color: {colors["text"]};
            border: none;
            padding: 6px 12px;
        }}

        QWidget#multiSelectComboBox QLineEdit:focus {{
            border: none;
        }}

        QWidget#multiSelectComboBox QToolButton {{
            background-color: transparent;
            color: {colors["text"]};
            border: none;
            border-left: 1px solid {colors["border"]};
            border-radius: 0px;
            padding: 2px 6px;
        }}

        QWidget#multiSelectComboBox QToolButton:hover {{
            background-color: {colors["button_hover"]};
        }}

        /* About overlay */
        QWidget#aboutOverlay {{
            background-color: transparent;
        }}

        QFrame#aboutDialog {{
            background-color: {colors["surface"]};
            color: {colors["text"]};
            border: 1px solid {colors["border"]};
            border-radius: 12px;
        }}
    """
