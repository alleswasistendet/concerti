from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)


class InputDialog(QDialog):
    def __init__(
        self,
        title: str,
        message: str,
        text: str = "",
        confirm_text: str = "Conferma",
        cancel_text: str = "Annulla",
        parent=None,
    ):
        super().__init__(parent)

        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumWidth(360)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 20)
        layout.setSpacing(16)

        label = QLabel(message)
        layout.addWidget(label)

        self.input = QLineEdit()
        self.input.setText(text)
        layout.addWidget(self.input)

        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch()

        cancel_button = QPushButton(cancel_text)
        cancel_button.clicked.connect(self.reject)

        confirm_button = QPushButton(confirm_text)
        confirm_button.setDefault(True)
        confirm_button.clicked.connect(self.accept)

        buttons_layout.addWidget(cancel_button)
        buttons_layout.addWidget(confirm_button)

        layout.addLayout(buttons_layout)

    def text(self) -> str:
        return self.input.text().strip()
