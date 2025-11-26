# alarm_popup.py
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel, QHBoxLayout, QPushButton, QFrame, QSpinBox
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QGuiApplication, QCursor
MARGIN = 16  # separació de les vores
class AlarmPopup(QDialog):
    """
    Popup d'alarma amb capçalera de projecte i accions:
    - Obrir projecte
    - Aturar
    - Posposar N minuts
    Retorna:
      self.chosen_action in {"open","dismiss","snooze"}
      self.snooze_minutes (int)
    """

    def __init__(self, project_title: str, message: str, parent=None):
        super().__init__(parent)

        # finestra flotant però opaca (sense transparències)
        self.setWindowFlags(Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground, False)
        self.setAutoFillBackground(True)

        self.chosen_action = None
        self.snooze_minutes = 5

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        # Títol gran
        title = QLabel("⏰ Alarma")
        title.setStyleSheet("font-weight: 600; font-size: 16px;")
        layout.addWidget(title)

        # Separador
        sep1 = QFrame()
        sep1.setFrameShape(QFrame.HLine)
        sep1.setFrameShadow(QFrame.Sunken)
        layout.addWidget(sep1)

        # 👇 Capçalera de projecte (ID + nom)
        proj = QLabel(project_title or "")
        proj.setStyleSheet("font-weight: 600;")
        proj.setWordWrap(True)
        layout.addWidget(proj)

        # Descripció de l'alarma
        msg = QLabel(message or "")
        msg.setWordWrap(True)
        layout.addWidget(msg)

        # Separador
        sep2 = QFrame()
        sep2.setFrameShape(QFrame.HLine)
        sep2.setFrameShadow(QFrame.Sunken)
        layout.addWidget(sep2)

        # Botons + “Posposar N min”
        row = QHBoxLayout()
        btn_open = QPushButton("Obrir projecte")
        btn_open.setProperty("primary", True)
        btn_open.clicked.connect(self._on_open)

        btn_stop = QPushButton("Aturar")
        btn_stop.setProperty("secondary", True)
        btn_stop.clicked.connect(self._on_dismiss)

        snooze_box = QSpinBox()
        snooze_box.setRange(1, 120)
        snooze_box.setValue(5)
        snooze_box.setSuffix(" min")
        snooze_box.setFixedWidth(90)
        snooze_box.valueChanged.connect(self._on_snooze_changed)

        btn_snooze = QPushButton("Posposar")
        btn_snooze.setProperty("secondary", True)
        btn_snooze.clicked.connect(self._on_snooze)

        row.addWidget(btn_open)
        row.addStretch(1)
        row.addWidget(btn_stop)
        row.addWidget(snooze_box)
        row.addWidget(btn_snooze)

        layout.addLayout(row)

        # mida mínima agradable
        self.setMinimumWidth(380)

    # Accions
    def _on_open(self):
        self.chosen_action = "open"
        self.accept()

    def _on_dismiss(self):
        self.chosen_action = "dismiss"
        self.accept()

    def _on_snooze_changed(self, v: int):
        self.snooze_minutes = v

    def _on_snooze(self):
        self.chosen_action = "snooze"
        self.accept()




MARGIN = 16  # separació de la vora

def showEvent(self, event):
    # IMPORTANT: que estigui dins de la classe AlarmPopup i amb E majúscula
    super().showEvent(event)
    # Ens assegurem que el layout ja ha calculat mides abans de moure
    QTimer.singleShot(0, self._reposition_bottom_right)

def _reposition_bottom_right(self):
    # 1) pantalla del pare si existeix
    screen = None
    try:
        if self.parent() and getattr(self.parent(), "windowHandle", None):
            wh = self.parent().windowHandle()
            if wh is not None:
                screen = wh.screen()
    except Exception:
        pass

    # 2) sinó, la del cursor
    if screen is None:
        screen = QGuiApplication.screenAt(QCursor.pos())

    # 3) sinó, la primària
    if screen is None:
        screen = QGuiApplication.primaryScreen()

    geo = screen.availableGeometry()   # respecta la barra de tasques
    self.adjustSize()                  # mida final del popup
    x = geo.right() - self.width() - MARGIN
    y = geo.bottom() - self.height() - MARGIN
    self.move(x, y)

    # opcional: no robar focus
    self.setWindowFlag(Qt.WindowDoesNotAcceptFocus, True)
