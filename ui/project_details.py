from __future__ import annotations

import logging
from pathlib import Path
import shutil
from typing import Optional
from datetime import datetime
from PySide6.QtCore import QSettings, QDateTime, Qt, QTimer, QPoint
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QLineEdit, QTextEdit, QComboBox,
    QPushButton, QHBoxLayout, QListWidget, QListWidgetItem, QMessageBox,
    QFileDialog, QLabel, QWidget, QDateTimeEdit
)

from ..repositories.project_repository import ProjectRepository
from ..models import ClientProject
from .new_actuacio_dialog import NewActuacioDialog
from .edit_actuacio_dialog import EditActuacioDialog
from .new_alarm_dialog import NewAlarmDialog

logger = logging.getLogger(__name__)

APP_ORG = "GestioTasques"
APP_APP = "ClientApp"
SETTINGS_KEY_GEOMETRY = "project_details_geometry"
ROLE_ID = Qt.UserRole


class ProjectDetails(QDialog):
    def __init__(self, project_id: int, parent=None) -> None:
        super().__init__(parent)
        logger.info(f"Inicialitzant ProjectDetails per projecte {project_id}")
        
        self.setWindowTitle("Detall projecte")
        self.setMinimumWidth(980)
        self.setMinimumHeight(650)

        self.repo = ProjectRepository()
        self.project_id = project_id
        self.project: Optional[ClientProject] = None
        
        self._last_activity = datetime.now()
        self._activity_timer = QTimer(self)
        self._activity_timer.timeout.connect(self._check_activity)
        self._activity_timer.start(30000)

        self._build_ui()
        self._restore_geometry()
        
        try:
            self.load()
        except Exception as e:
            logger.error(f"Error carregant projecte {project_id}: {e}", exc_info=True)
            QMessageBox.critical(self, "Error", f"No s'ha pogut carregar el projecte: {e}")
            self.reject()

    def _build_ui(self) -> None:
        v = QVBoxLayout(self)
        form = QFormLayout()
        form.setHorizontalSpacing(10)
        form.setVerticalSpacing(4)

        self.nom = QLineEdit()
        self.pid = QLineEdit()
        self.cif = QLineEdit()
        self.tel = QLineEdit()
        self.mail = QLineEdit()
        self.pc = QLineEdit()
        self.desc = QTextEdit()
        self.estat = QComboBox()
        self.estat.addItems(["Per iniciar", "En curs", "Finalitzat"])

        self.next_call = QDateTimeEdit()
        self.next_call.setCalendarPopup(True)
        self.next_call.setDisplayFormat("dd/MM/yyyy HH:mm")

        self.docs_dir = QLineEdit()
        btn_browse = QPushButton("...")
        btn_browse.clicked.connect(self.browse_docs_dir)
        docs_row = QHBoxLayout()
        docs_row.addWidget(self.docs_dir)
        docs_row.addWidget(btn_browse)

        client_cif_widget = QWidget()
        client_cif_widget.setStyleSheet("QWidget { background: transparent; }")
        hcc = QHBoxLayout(client_cif_widget)
        hcc.setContentsMargins(0, 0, 0, 0)
        hcc.setSpacing(12)
        self.nom.setMinimumWidth(280)
        hcc.addWidget(self.nom, 2)
        lbl_cif = QLabel("CIF")
        hcc.addWidget(lbl_cif)
        self.cif.setMaximumWidth(180)
        hcc.addWidget(self.cif, 0)

        form.addRow("Nom client", client_cif_widget)
        form.addRow("Projecte Id", self.pid)
        form.addRow("Descripció", self.desc)
        form.addRow("Telèfon", self.tel)
        form.addRow("Mail", self.mail)
        form.addRow("Persona contacte", self.pc)
        form.addRow("Estat", self.estat)
        form.addRow("Pròxima trucada", self.next_call)
        form.addRow("Directori adjunts", docs_row)
        v.addLayout(form)

        sep = QWidget()
        sep.setFixedHeight(1)
        sep.setStyleSheet("background: rgba(148,163,184,0.25);")
        v.addSpacing(8)
        v.addWidget(sep)
        v.addSpacing(4)

        title_row = QHBoxLayout()
        lbl = QLabel("Actuacions")
        lbl.setStyleSheet("font-weight: 600;")
        title_row.addWidget(lbl)
        title_row.addStretch(1)
        btn_add_act = QPushButton("Afegir actuació")
        btn_add_act.clicked.connect(self.add_actuacio)
        title_row.addWidget(btn_add_act)
        v.addLayout(title_row)

        self.act_list = QListWidget()
        self.act_list.itemDoubleClicked.connect(self.edit_selected_actuacio)
        v.addWidget(self.act_list, 2)

        two_cols = QHBoxLayout()
        two_cols.setSpacing(10)

        left = QWidget()
        left_l = QVBoxLayout(left)
        left_l.setContentsMargins(0, 0, 0, 0)

        alarms_header = QHBoxLayout()
        lbl_a = QLabel("Alarmes")
        lbl_a.setStyleSheet("font-weight: 600;")
        alarms_header.addWidget(lbl_a)
        alarms_header.addStretch(1)
        btn_add_alarm = QPushButton("Afegir")
        btn_add_alarm.setProperty("secondary", True)
        btn_add_alarm.setFixedWidth(80)
        btn_add_alarm.clicked.connect(self.add_alarm)
        alarms_header.addWidget(btn_add_alarm)
        btn_del_alarm = QPushButton("Eliminar")
        btn_del_alarm.setProperty("secondary", True)
        btn_del_alarm.setFixedWidth(80)
        btn_del_alarm.clicked.connect(self.delete_selected_alarm)
        alarms_header.addWidget(btn_del_alarm)
        left_l.addLayout(alarms_header)

        self.alarm_list = QListWidget()
        self.alarm_list.itemDoubleClicked.connect(self.edit_alarm)
        self.alarm_list.setMinimumHeight(190)
        left_l.addWidget(self.alarm_list)

        right = QWidget()
        right_l = QVBoxLayout(right)
        right_l.setContentsMargins(0, 0, 0, 0)

        files_header = QHBoxLayout()
        lbl_f = QLabel("Fitxers adjunts")
        lbl_f.setStyleSheet("font-weight: 600;")
        files_header.addWidget(lbl_f)
        files_header.addStretch(1)
        btn_add_file = QPushButton("Afegir fitxer…")
        btn_add_file.setProperty("secondary", True)
        btn_add_file.setFixedWidth(120)
        btn_add_file.clicked.connect(self.add_project_file)
        files_header.addWidget(btn_add_file)
        right_l.addLayout(files_header)

        self.files_list = QListWidget()
        self.files_list.setMinimumHeight(190)
        right_l.addWidget(self.files_list)

        two_cols.addWidget(left, 1)
        two_cols.addWidget(right, 1)
        v.addLayout(two_cols, 2)

        footer = QHBoxLayout()
        btn_delete = QPushButton("Eliminar projecte")
        btn_delete.setProperty("destructive", True)
        btn_delete.clicked.connect(self.delete_project)
        btn_save = QPushButton("Desar")
        btn_save.clicked.connect(self.save)
        btn_close = QPushButton("Tancar")
        btn_close.clicked.connect(self.reject)
        footer.addWidget(btn_delete)
        footer.addStretch(1)
        footer.addWidget(btn_save)
        footer.addWidget(btn_close)
        v.addLayout(footer)

    def _check_activity(self) -> None:
        try:
            elapsed = (datetime.now() - self._last_activity).total_seconds()
            if elapsed > 300:
                logger.warning(f"Diàleg inactiu durant {elapsed:.0f}s")
        except Exception as e:
            logger.error(f"Error comprovant activitat: {e}")

    def _mark_activity(self) -> None:
        self._last_activity = datetime.now()

    def _restore_geometry(self) -> None:
        try:
            s = QSettings(APP_ORG, APP_APP)
            geo = s.value(SETTINGS_KEY_GEOMETRY, None)
            if geo is not None:
                self.restoreGeometry(geo)
        except Exception as e:
            logger.error(f"Error restaurant geometria: {e}")

    def closeEvent(self, event) -> None:
        try:
            if hasattr(self, '_activity_timer'):
                self._activity_timer.stop()
            QSettings(APP_ORG, APP_APP).setValue(SETTINGS_KEY_GEOMETRY, self.saveGeometry())
            logger.debug("Geometria del diàleg desada")
        except Exception as e:
            logger.error(f"Error en closeEvent: {e}")
        finally:
            super().closeEvent(event)

    def showEvent(self, event) -> None:
            super().showEvent(event)
            try:
                # 1. Calculem on VOLDRIEM posar la finestra (centrada al pare)
                target_x = self.x()
                target_y = self.y()
                
                my_geo = self.frameGeometry() 
                
                if self.parent():
                    parent_geo = self.parent().frameGeometry()
                    target_x = parent_geo.center().x() - (my_geo.width() // 2)
                    target_y = parent_geo.center().y() - (my_geo.height() // 2)

                # 2. Obtenim els límits reals de la pantalla
                # Creem un punt al centre teòric per saber a quina pantalla estem
                center_point = QPoint(
                    target_x + my_geo.width() // 2, 
                    target_y + my_geo.height() // 2
                )
                screen = QGuiApplication.screenAt(center_point)
                if not screen:
                    screen = QGuiApplication.primaryScreen()
                
                avail = screen.availableGeometry()

                # 3. CORREGIM si ens hem sortit dels marges
                
                # -- Vertical (Prioritat: que es vegi la barra de títol) --
                if target_y < avail.top():
                    target_y = avail.top()
                elif target_y + my_geo.height() > avail.bottom():
                    target_y = avail.bottom() - my_geo.height()
                    # Doble comprovació: si la finestra és més alta que la pantalla,
                    # prioritzem alinear a dalt.
                    if target_y < avail.top():
                        target_y = avail.top()

                # -- Horitzontal --
                if target_x < avail.left():
                    target_x = avail.left()
                elif target_x + my_geo.width() > avail.right():
                    target_x = avail.right() - my_geo.width()

                # 4. Movem i enfoquem
                self.move(target_x, target_y)
                self.raise_()
                self.activateWindow()
                
            except Exception as e:
                logger.error(f"Error en showEvent: {e}", exc_info=True)

    def load(self) -> None:
        try:
            self._mark_activity()
            logger.debug(f"Carregant projecte {self.project_id}")
            p = self.repo.get_by_id(self.project_id)
            if not p:
                raise ValueError("Projecte no trobat")
            self.project = p
            self.nom.setText(p.nom_client or "")
            self.pid.setText(p.projecte_id or "")
            self.cif.setText(p.cif or "")
            self.tel.setText(p.telefon or "")
            self.mail.setText(p.mail or "")
            self.pc.setText(p.persona_contacte or "")
            self.desc.setPlainText(p.projecte_descripcio or "")
            self.docs_dir.setText(p.docs_dir or "")
            try:
                self.estat.setCurrentIndex(int(p.estat))
            except Exception:
                self.estat.setCurrentIndex(0)
            if getattr(p, "next_call_at", None):
                qdt = QDateTime.fromSecsSinceEpoch(int(p.next_call_at.timestamp()))
                self.next_call.setDateTime(qdt)
            else:
                self.next_call.setDateTime(QDateTime.currentDateTime())
            self._reload_actuacions()
            self._reload_alarms()
            self.reload_files()
            logger.debug(f"Projecte {self.project_id} carregat correctament")
        except Exception as e:
            logger.error(f"Error carregant projecte: {e}", exc_info=True)
            raise

    def _reload_actuacions(self) -> None:
        try:
            self.act_list.clear()
            if not self.project:
                return
            acts = self.repo.get_actuacions(self.project.id)
            for a in acts:
                dt_str = a.created_at.strftime("%d/%m/%Y %H:%M") if a.created_at else ""
                item = QListWidgetItem(f"{a.titol} – {dt_str}")
                item.setData(ROLE_ID, a.id)
                self.act_list.addItem(item)
            logger.debug(f"Carregades {len(acts)} actuacions")
        except Exception as e:
            logger.error(f"Error recarregant actuacions: {e}", exc_info=True)

    def _reload_alarms(self) -> None:
        try:
            self.alarm_list.clear()
            if not self.project:
                return
            alarms = self.repo.get_alarms(self.project.id)
            for al in alarms:
                txt = f"{al.when.strftime('%d/%m/%Y %H:%M')} – {al.message}"
                if al.fired:
                    txt = "✓ " + txt
                item = QListWidgetItem(txt)
                item.setData(ROLE_ID, al.id)
                self.alarm_list.addItem(item)
            logger.debug(f"Carregades {len(alarms)} alarmes")
        except Exception as e:
            logger.error(f"Error recarregant alarmes: {e}", exc_info=True)

    def reload_files(self) -> None:
        try:
            self.files_list.clear()
            d = (self.docs_dir.text() or "").strip()
            if not d:
                return
            p = Path(d)
            if not (p.exists() and p.is_dir()):
                return
            for f in sorted(p.iterdir()):
                if f.is_file():
                    self.files_list.addItem(f.name)
        except Exception as e:
            logger.error(f"Error recarregant fitxers: {e}", exc_info=True)

    def save(self) -> None:
        try:
            self._mark_activity()
            if not self.project:
                return
            logger.info(f"Desant projecte {self.project.id}")
            p = self.project
            p.nom_client = self.nom.text().strip()
            p.projecte_id = self.pid.text().strip()
            p.cif = self.cif.text().strip()
            p.telefon = self.tel.text().strip()
            p.mail = self.mail.text().strip()
            p.persona_contacte = self.pc.text().strip()
            p.projecte_descripcio = self.desc.toPlainText().strip()
            p.estat = self.estat.currentIndex()
            p.docs_dir = self.docs_dir.text().strip()
            qdt = self.next_call.dateTime()
            if qdt.isValid():
                secs = qdt.toSecsSinceEpoch()
                p.next_call_at = datetime.fromtimestamp(secs)
            else:
                p.next_call_at = None
            self.repo.update_project(p)
            self.reload_files()
            logger.info(f"Projecte {self.project.id} desat correctament")
            self.accept()
        except Exception as ex:
            logger.error(f"Error desant projecte: {ex}", exc_info=True)
            QMessageBox.critical(self, "Error", f"No s'ha pogut desar: {ex}")

    def add_actuacio(self) -> None:
        try:
            self._mark_activity()
            if not self.project:
                return
            logger.debug("Afegint actuació")
            dlg = NewActuacioDialog(self, project_docs_dir=self.docs_dir.text().strip() or None)
            if dlg.exec() == QDialog.Accepted:
                self.repo.add_actuacio(self.project.id, dlg.result_title, dlg.result_desc)
                self.project = self.repo.get_by_id(self.project_id)
                self._reload_actuacions()
                logger.info("Actuació afegida correctament")
        except Exception as e:
            logger.error(f"Error afegint actuació: {e}", exc_info=True)
            QMessageBox.critical(self, "Error", f"No s'ha pogut afegir l'actuació: {e}")

    def edit_selected_actuacio(self, item: QListWidgetItem) -> None:
        try:
            self._mark_activity()
            aid = item.data(ROLE_ID)
            if aid is None or not self.project:
                return
            logger.debug(f"Editant actuació {aid}")
            acts = self.repo.get_actuacions(self.project.id)
            act = next((a for a in acts if a.id == aid), None)
            if not act:
                return
            dlg = EditActuacioDialog(act.titol, act.descripcio or "", self,
                                    project_docs_dir=self.docs_dir.text().strip() or None)
            if not dlg.exec():
                return
            act.titol = dlg.result_title
            act.descripcio = dlg.result_desc or None
            self.repo.update_actuacio(act)
            self.project = self.repo.get_by_id(self.project_id)
            self._reload_actuacions()
            logger.info(f"Actuació {aid} editada correctament")
        except Exception as e:
            logger.error(f"Error editant actuació: {e}", exc_info=True)
            QMessageBox.critical(self, "Error", f"No s'ha pogut editar l'actuació: {e}")

    def add_alarm(self) -> None:
        try:
            self._mark_activity()
            if not self.project:
                return
            logger.debug("Afegint alarma")
            dlg = NewAlarmDialog(self)
            if not dlg.exec():
                return
            self.repo.add_alarm(self.project.id, dlg.result_datetime, dlg.result_message)
            self.project = self.repo.get_by_id(self.project_id)
            self._reload_alarms()
            logger.info("Alarma afegida correctament")
        except Exception as e:
            logger.error(f"Error afegint alarma: {e}", exc_info=True)
            QMessageBox.critical(self, "Error", f"No s'ha pogut afegir l'alarma: {e}")

    def edit_alarm(self, item: QListWidgetItem) -> None:
        try:
            self._mark_activity()
            aid = item.data(ROLE_ID)
            if not (aid and self.project):
                return
            logger.debug(f"Editant alarma {aid}")
            alarms = self.repo.get_alarms(self.project.id)
            alarm = next((a for a in alarms if a.id == aid), None)
            if not alarm:
                return
            qdt = QDateTime.fromSecsSinceEpoch(int(alarm.when.timestamp()))
            dlg = NewAlarmDialog(self, dt=qdt, message=alarm.message or "")
            if not dlg.exec():
                return
            alarm.when = dlg.result_datetime
            alarm.message = dlg.result_message
            alarm.fired = False
            self.repo.update_alarm(alarm)
            self.project = self.repo.get_by_id(self.project_id)
            self._reload_alarms()
            logger.info(f"Alarma {aid} editada correctament")
        except Exception as e:
            logger.error(f"Error editant alarma: {e}", exc_info=True)
            QMessageBox.critical(self, "Error", f"No s'ha pogut editar l'alarma: {e}")

    def delete_selected_alarm(self) -> None:
        try:
            self._mark_activity()
            item = self.alarm_list.currentItem()
            if not item:
                return
            aid = item.data(ROLE_ID)
            if not aid:
                return
            if QMessageBox.question(self, "Eliminar", "Vols eliminar aquesta alarma?") != QMessageBox.Yes:
                return
            logger.debug(f"Eliminant alarma {aid}")
            self.repo.delete_alarm(int(aid))
            self.project = self.repo.get_by_id(self.project_id)
            self._reload_alarms()
            logger.info(f"Alarma {aid} eliminada correctament")
        except Exception as e:
            logger.error(f"Error eliminant alarma: {e}", exc_info=True)
            QMessageBox.critical(self, "Error", f"No s'ha pogut eliminar l'alarma: {e}")

    def delete_project(self) -> None:
        try:
            self._mark_activity()
            if not self.project:
                return
            if QMessageBox.question(self, "Eliminar", 
                                   "Vols eliminar TOT el projecte i les seves actuacions?") != QMessageBox.Yes:
                return
            logger.info(f"Eliminant projecte {self.project.id}")
            self.repo.delete_project(self.project.id)
            logger.info(f"Projecte {self.project.id} eliminat correctament")
            self.accept()
        except Exception as e:
            logger.error(f"Error eliminant projecte: {e}", exc_info=True)
            QMessageBox.critical(self, "Error", f"No s'ha pogut eliminar el projecte: {e}")

    def _validated_docs_dir(self) -> Optional[Path]:
        try:
            p = Path((self.docs_dir.text() or "").strip())
            if p and p.exists() and p.is_dir():
                return p
        except Exception as e:
            logger.debug(f"Directori d'adjunts no vàlid: {e}")
        return None

    def browse_docs_dir(self) -> None:
        try:
            self._mark_activity()
            d = QFileDialog.getExistingDirectory(self, "Tria directori d'adjunts")
            if d:
                self.docs_dir.setText(d)
                self.reload_files()
                logger.debug(f"Directori d'adjunts seleccionat: {d}")
        except Exception as e:
            logger.error(f"Error seleccionant directori: {e}", exc_info=True)

    def add_project_file(self) -> None:
        try:
            self._mark_activity()
            target_dir = self._validated_docs_dir()
            if target_dir is None:
                QMessageBox.warning(self, "Directori d'adjunts",
                    "El directori configurat no és vàlid.\nConfigura'n un a 'Directori adjunts' i torna-ho a provar.")
                return
            files, _ = QFileDialog.getOpenFileNames(self, "Selecciona fitxers per adjuntar",
                                                   str(target_dir), "Tots els fitxers (*.*)")
            if not files:
                return
            errors = []
            for f in files:
                try:
                    src = Path(f)
                    dest = target_dir / src.name
                    i = 1
                    while dest.exists():
                        dest = target_dir / f"{src.stem}_{i}{src.suffix}"
                        i += 1
                    shutil.copy2(src, dest)
                    logger.debug(f"Fitxer copiat: {src.name} -> {dest.name}")
                except Exception as ex:
                    errors.append(f"{src.name}: {ex}")
                    logger.error(f"Error copiant fitxer {src.name}: {ex}")
            self.reload_files()
            if errors:
                QMessageBox.warning(self, "Alguns fitxers no s'han pogut copiar", "\n".join(errors))
            else:
                logger.info(f"Afegits {len(files)} fitxers correctament")
        except Exception as e:
            logger.error(f"Error afegint fitxers: {e}", exc_info=True)
            QMessageBox.critical(self, "Error", f"No s'han pogut afegir els fitxers: {e}")