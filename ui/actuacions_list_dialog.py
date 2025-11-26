from PySide6.QtWidgets import QDialog, QVBoxLayout, QListWidget, QListWidgetItem, QPushButton, QHBoxLayout
from PySide6.QtCore import Qt
from ..repositories.project_repository import ProjectRepository

class ActuacionsListDialog(QDialog):
    def __init__(self, project_id: int, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Actuacions del projecte")
        self.resize(550, 420)
        self.repo = ProjectRepository()
        self.project_id = project_id

        v = QVBoxLayout(self)
        self.list = QListWidget()
        v.addWidget(self.list)

        btns = QHBoxLayout()
        close = QPushButton("Tancar")
        close.clicked.connect(self.accept)
        btns.addStretch(1)
        btns.addWidget(close)
        v.addLayout(btns)

        self.load()

    def load(self):
        self.list.clear()
        acts = self.repo.get_actuacions(self.project_id)
        for a in acts:
            item = QListWidgetItem(f"{a.titol} — {a.created_at.strftime('%d/%m/%Y %H:%M') if a.created_at else ''}")
            item.setData(Qt.UserRole, a.id)
            self.list.addItem(item)
