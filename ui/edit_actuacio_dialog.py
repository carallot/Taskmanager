# GestioTasques/ui/edit_actuacio_dialog.py
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QLineEdit, QLabel,
    QHBoxLayout, QPushButton, QMessageBox
)
from .rich_text_edit import RichTextEdit


class EditActuacioDialog(QDialog):
    def __init__(self, title: str, html_desc: str, parent=None, project_docs_dir: str | None = None):
        super().__init__(parent)
        self.setWindowTitle("Editar actuació")
        self.setMinimumWidth(460)

        self.result_title = title
        self.result_desc = html_desc

        v = QVBoxLayout(self)

        v.addWidget(QLabel("Títol"))
        self.txt_title = QLineEdit(title)
        v.addWidget(self.txt_title)

        v.addWidget(QLabel("Descripció"))
        self.txt_desc = RichTextEdit(attachments_dir=project_docs_dir)
        self.txt_desc.setMinimumHeight(200)
        if html_desc:
            self.txt_desc.setHtml(html_desc)
        v.addWidget(self.txt_desc)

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
        self.result_desc = self.txt_desc.toHtml()
        self.accept()
