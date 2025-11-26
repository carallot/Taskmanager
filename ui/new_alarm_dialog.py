# GestioTasques/ui/new_alarm_dialog.py
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QLineEdit, QDialogButtonBox, QDateTimeEdit
)
from PySide6.QtCore import QDateTime


class NewAlarmDialog(QDialog):
    def __init__(self, parent=None, dt: QDateTime | None = None, message: str = ""):
        super().__init__(parent)
        self.setWindowTitle("Alarma")
        self.setMinimumWidth(420)

        v = QVBoxLayout(self)
        form = QFormLayout()

        self.dt = QDateTimeEdit()
        self.dt.setCalendarPopup(True)
        if dt is None:
            self.dt.setDateTime(QDateTime.currentDateTime().addSecs(300))
        else:
            self.dt.setDateTime(dt)

        self.msg = QLineEdit(message)

        form.addRow("Data i hora", self.dt)
        form.addRow("Missatge", self.msg)

        v.addLayout(form)

        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        v.addWidget(btns)

    @property
    def result_datetime(self):
        # retornem datetime naive (local)
        dt = self.dt.dateTime().toPython()
        if dt.tzinfo is not None:
            dt = dt.replace(tzinfo=None)
        return dt

    @property
    def result_message(self):
        return self.msg.text().strip()
