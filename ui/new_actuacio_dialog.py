# GestioTasques/ui/new_actuacio_dialog.py
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QLineEdit, QLabel,
    QHBoxLayout, QPushButton, QMessageBox
)
from .rich_text_edit import RichTextEdit


class NewActuacioDialog(QDialog):
    """
    Diàleg per crear una nova actuació amb:
    - títol
    - descripció rich text (accepta imatges del portapapers)
    """
    def __init__(self, parent=None, project_docs_dir: str | None = None):
        super().__init__(parent)
        self.setWindowTitle("Nova actuació")
        self.setMinimumWidth(460)

        self.project_docs_dir = project_docs_dir
        self.result_title: str = ""
        self.result_desc: str = ""   # HTML

        v = QVBoxLayout(self)

        # Títol
        v.addWidget(QLabel("Títol"))
        self.txt_title = QLineEdit()
        v.addWidget(self.txt_title)

        # Descripció rich text
        v.addWidget(QLabel("Descripció"))
        self.txt_desc = RichTextEdit(attachments_dir=project_docs_dir)
        self.txt_desc.setMinimumHeight(200)
        v.addWidget(self.txt_desc)

        # Peu
        foot = QHBoxLayout()
        btn_ok = QPushButton("Desar")
        btn_ok.clicked.connect(self.accept_dialog)
        btn_cancel = QPushButton("Cancel·lar")
        btn_cancel.clicked.connect(self.reject)
        foot.addStretch(1)
        foot.addWidget(btn_ok)
        foot.addWidget(btn_cancel)
        v.addLayout(foot)

    def accept_dialog(self):
        title = self.txt_title.text().strip()
        if not title:
            QMessageBox.warning(self, "Falta títol", "Cal indicar un títol.")
            return
        self.result_title = title
        self.result_desc = self.txt_desc.toHtml()  # guardem HTML
        self.accept()
