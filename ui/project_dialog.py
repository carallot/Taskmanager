from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QLineEdit, QTextEdit, QDialogButtonBox
)
from ..models import ClientProject

class ProjectDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Nou projecte")
        self.setMinimumWidth(520)
        self.result_project = None

        v = QVBoxLayout(self)
        form = QFormLayout()

        self.nom = QLineEdit()
        self.pid = QLineEdit()
        self.cif = QLineEdit()
        self.desc = QTextEdit()
        self.tel = QLineEdit()
        self.mail = QLineEdit()
        self.pc = QLineEdit()

        form.addRow("Nom client", self.nom)
        form.addRow("Projecte Id", self.pid)
        form.addRow("CIF", self.cif)
        form.addRow("Descripció", self.desc)
        form.addRow("Telèfon", self.tel)
        form.addRow("Mail", self.mail)
        form.addRow("Persona contacte", self.pc)

        v.addLayout(form)

        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(self.accepted_)
        btns.rejected.connect(self.reject)
        v.addWidget(btns)

    def accepted_(self):
        p = ClientProject(
            nom_client=self.nom.text().strip(),
            projecte_id=self.pid.text().strip(),
            projecte_descripcio=self.desc.toPlainText().strip(),
            cif=self.cif.text().strip(),
            telefon=self.tel.text().strip(),
            mail=self.mail.text().strip(),
            persona_contacte=self.pc.text().strip(),
        )
        self.result_project = p
        self.accept()
