from pathlib import Path

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QColor, QPainter, QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLayout,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class AboutDialog(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        self.setObjectName("aboutOverlay")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        parent.installEventFilter(self)
        self.setGeometry(parent.rect())

        # Dialog container
        dialog = QFrame()
        dialog.setObjectName("aboutDialog")
        dialog.setFixedWidth(420)
        dialog.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        dialog_layout = QVBoxLayout(dialog)
        dialog_layout.setContentsMargins(28, 28, 28, 24)
        dialog_layout.setSpacing(12)
        dialog_layout.setSizeConstraint(QLayout.SizeConstraint.SetFixedSize)

        # Application name
        title = QLabel("Concerti")
        title.setObjectName("pageHeading")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        dialog_layout.addWidget(title)

        # Application icon
        icon_label = QLabel()
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        icon_path = Path(__file__).resolve().parent / "icons" / "concerti.png"
        pixmap = QPixmap(str(icon_path))

        icon_label.setPixmap(
            pixmap.scaled(
                64,
                64,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )
        dialog_layout.addWidget(icon_label)

        # Version
        version = QLabel("Versione 1.2.0")
        version.setAlignment(Qt.AlignmentFlag.AlignCenter)
        dialog_layout.addWidget(version)

        # Description
        description = QLabel(
            "Un'applicazione per organizzare e tenere traccia\ndei concerti e delle trasferte, pensata per\nimpenitenti musicomani itineranti."
        )
        description.setWordWrap(True)
        description.setAlignment(Qt.AlignmentFlag.AlignCenter)
        dialog_layout.addWidget(description)

        dialog_layout.addSpacing(8)

        # License
        license_label = QLabel("Licenza GNU GPL-3.0-or-later")
        license_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        dialog_layout.addWidget(license_label)

        # GitHub
        github = QLabel(
            '<a href="https://github.com/alleswasistendet/concerti">'
            "GitHub repository</a>"
        )
        github.setOpenExternalLinks(True)
        github.setAlignment(Qt.AlignmentFlag.AlignCenter)
        dialog_layout.addWidget(github)

        dialog_layout.addSpacing(12)

        # Close button
        button_layout = QHBoxLayout()
        button_layout.addStretch()

        close_button = QPushButton("Chiudi")
        close_button.setMinimumWidth(100)
        close_button.clicked.connect(self.close_dialog)

        button_layout.addWidget(close_button)
        button_layout.addStretch()

        dialog_layout.addLayout(button_layout)

        # Overlay layout
        overlay_layout = QVBoxLayout(self)
        overlay_layout.setContentsMargins(0, 0, 0, 0)
        overlay_layout.addStretch()
        overlay_layout.addWidget(dialog, alignment=Qt.AlignmentFlag.AlignCenter)
        overlay_layout.addStretch()

        self.show()
        self.raise_()
        self.setFocus()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 130))

    def eventFilter(self, watched, event):
        if watched is self.parent() and event.type() == QEvent.Type.Resize:
            self.setGeometry(watched.rect())

        return super().eventFilter(watched, event)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.close_dialog()
        else:
            super().keyPressEvent(event)

    def close_dialog(self):
        self.parent().removeEventFilter(self)
        self.deleteLater()
