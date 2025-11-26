from __future__ import annotations

import sys
import logging
from pathlib import Path
from datetime import datetime, timedelta

from PySide6.QtCore import Qt, QTimer, QUrl, QSettings, QModelIndex
from PySide6.QtGui import QIcon, QAction, QCursor, QColor
from PySide6.QtMultimedia import QSoundEffect
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLineEdit, QComboBox, QCheckBox, QPushButton,
    QTableWidget, QTableWidgetItem, QAbstractItemView,
    QSystemTrayIcon, QMenu, QStyle, QMessageBox,
    QLabel # Assegurat de tenir QLabel importat
)

from ..database import Base, engine, SessionLocal
from ..models import ProjectStatus, ProjectAlarm, ClientProject
from ..repositories.project_repository import ProjectRepository
from .project_dialog import ProjectDialog
from .project_details import ProjectDetails
from .actuacions_list_dialog import ActuacionsListDialog
from .alarm_popup import AlarmPopup

logger = logging.getLogger(__name__)

APP_ORG = "GestioTasques"
APP_APP = "ClientApp"

COL_CLIENT   = 0
COL_PROJ     = 1
COL_STATE    = 2
COL_CREATED  = 3
COL_ACTS     = 4
COL_NEXTCALL = 5
COL_ALARMS   = 6


class ProjectsTable(QTableWidget):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setMouseTracking(True)

    def mouseMoveEvent(self, event):
        idx = self.indexAt(event.pos())
        if idx.isValid() and idx.column() == COL_ACTS:
            item = self.item(idx.row(), COL_ACTS)
            txt = (item.text().strip() if item else "")
            if txt not in ("", "0"):
                self.setCursor(Qt.PointingHandCursor)
            else:
                self.setCursor(Qt.ArrowCursor)
        else:
            self.setCursor(Qt.ArrowCursor)
        super().mouseMoveEvent(event)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        logger.info("Inicialitzant MainWindow...")

        icon_path = Path(__file__).parent / "icon.ico"
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))
        self.setWindowTitle("Task Manager")
        
        # PEGAT 1: Mida mínima per evitar problemes al restaurar
        self.setMinimumSize(800, 500)

        self.repo = ProjectRepository()
        Base.metadata.create_all(bind=engine)

        self._quitting = False

        self._build_top_bar()
        self._build_table()

        btn_new = QPushButton("Nou registre")
        btn_new.clicked.connect(self.new_project)

        central = QWidget()
        root = QVBoxLayout(central)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(12)
        root.addWidget(self._topbar)

        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        btn_row.addWidget(btn_new)
        root.addLayout(btn_row)

        card = QWidget(objectName="MainCard")
        card_l = QVBoxLayout(card)
        card_l.setContentsMargins(6, 6, 6, 6)
        card_l.addWidget(self.table)
        root.addWidget(card)

        self.setCentralWidget(central)
        self.statusBar().showMessage("Llest")

        # Timers i safata
        self._start_alarm_timer()
        
        # PEGAT 2: NO carreguem el so aquí. Ho farem al moment.
        # self._prepare_alarm_sound() 
        
        self._start_keep_alive_timer()
        self._create_tray_icon()

        # Menú de configuració
        self._create_menu_bar()

        self._apply_saved_theme()

        if not self.restore_window_geometry():
            self.resize(1200, 750)
            try:
                ag = QApplication.primaryScreen().availableGeometry()
                self.move(
                    max(ag.left(), ag.center().x() - self.width() // 2),
                    max(ag.top(),  ag.center().y() - self.height() // 2),
                )
            except Exception as e:
                logger.error(f"Error posicionant finestra: {e}")

        # Protecció Windows
        self._prevent_windows_suspension()

        try:
            self.reload()
            logger.info("MainWindow inicialitzada correctament")
        except Exception as e:
            logger.error(f"Error carregant dades inicials: {e}", exc_info=True)

    def _create_menu_bar(self) -> None:
        """Crea la barra de menú amb opcions de configuració."""
        menubar = self.menuBar()
        
        # Menú Configuració
        config_menu = menubar.addMenu("Configuració")
        
        # Submenú Logging
        log_menu = config_menu.addMenu("Nivell de Logging")
        
        log_levels = [
            ("DEBUG - Tot (molt detallat)", logging.DEBUG),
            ("INFO - Normal (recomanat)", logging.INFO),
            ("WARNING - Només avisos", logging.WARNING),
            ("ERROR - Només errors", logging.ERROR),
            ("CRITICAL - Només errors greus", logging.CRITICAL),
        ]
        
        for label, level in log_levels:
            action = QAction(label, self)
            action.triggered.connect(lambda checked, lvl=level: self.change_log_level(lvl))
            log_menu.addAction(action)
        
        config_menu.addSeparator()
        
        # Obrir carpeta de logs
        action_open_log = QAction("Obrir carpeta de logs", self)
        action_open_log.triggered.connect(self.open_log_folder)
        config_menu.addAction(action_open_log)

    def change_log_level(self, level: int) -> None:
        """Canvia el nivell de logging."""
        try:
            # Obtenir directori de l'app
            if getattr(sys, 'frozen', False):
                app_dir = Path(sys.executable).parent
            else:
                app_dir = Path(__file__).parent.parent.parent
            
            config_file = app_dir / "gestiotasques_config.ini"
            level_name = logging.getLevelName(level)
            
            # Escriure configuració
            with open(config_file, 'w', encoding='utf-8') as f:
                f.write(f"LOG_LEVEL={level_name}\n")
            
            # Canviar nivell en calent
            logging.getLogger().setLevel(level)
            
            logger.info(f"Nivell de logging canviat a: {level_name}")
            
            QMessageBox.information(
                self,
                "Logging canviat",
                f"Nivell de logging canviat a: {level_name}\n\n"
                f"Fitxer de configuració actualitzat:\n{config_file}"
            )
            
        except Exception as e:
            logger.error(f"Error canviant nivell de log: {e}", exc_info=True)
            QMessageBox.critical(self, "Error", f"No s'ha pogut canviar el nivell: {e}")

    def open_log_folder(self) -> None:
        """Obre la carpeta on està el fitxer de log."""
        try:
            if getattr(sys, 'frozen', False):
                app_dir = Path(sys.executable).parent
            else:
                app_dir = Path(__file__).parent.parent.parent
            
            log_file = app_dir / "gestiotasques_debug.log"
            
            if sys.platform == 'win32':
                import os
                os.startfile(app_dir)
            elif sys.platform == 'darwin':
                import subprocess
                subprocess.run(['open', str(app_dir)])
            else:
                import subprocess
                subprocess.run(['xdg-open', str(app_dir)])
                
            logger.info(f"Carpeta de logs oberta: {app_dir}")
            
        except Exception as e:
            logger.error(f"Error obrint carpeta de logs: {e}", exc_info=True)
            QMessageBox.warning(self, "Error", f"No s'ha pogut obrir la carpeta: {e}")

    def _prevent_windows_suspension(self):
        """Evita que Windows suspengui l'aplicació."""
        try:
            if sys.platform == 'win32':
                import ctypes
                ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
                logger.info("Protecció contra suspensió de Windows activada")
        except Exception as e:
            logger.warning(f"No s'ha pogut activar protecció Windows: {e}")

    def _build_top_bar(self) -> None:
        self._topbar = QWidget(objectName="TopBar")
        h = QHBoxLayout(self._topbar)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(10)

        self.theme_selector = QComboBox()
        self.theme_selector.addItems(["Fosc", "Clar", "Sistema"])
        self.theme_selector.currentIndexChanged.connect(self.change_theme)
        h.addWidget(self.theme_selector, 0)

        self.search = QLineEdit(placeholderText="Cerca: client, projecte, descripció...")
        self.search.textChanged.connect(self.reload)
        h.addWidget(self.search, 2)

        self.status = QComboBox()
        self.status.addItem("(Tots)", None)
        self.status.addItem("Per iniciar",  ProjectStatus.PerIniciar)
        self.status.addItem("En curs",       ProjectStatus.EnCurs)
        self.status.addItem("Finalitzat",    ProjectStatus.Finalitzat)
        self.status.currentIndexChanged.connect(self.reload)
        h.addWidget(self.status, 0)

        self.chk_hide_done = QCheckBox("Amaga finalitzats")
        self.chk_hide_done.stateChanged.connect(self.reload)
        h.addWidget(self.chk_hide_done, 0)

    def _build_table(self) -> None:
        self.table = ProjectsTable(0, 7)
        self.table.setHorizontalHeaderLabels(
            ["Client", "Projecte", "Estat", "Creat",
             "Actuacions", "Pròxima trucada", "Alarmes"]
        )
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.doubleClicked.connect(self.on_table_double_clicked)
        self.table.verticalHeader().setVisible(False)
        self.table.setShowGrid(False)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().setDefaultAlignment(Qt.AlignCenter)

        self.table.setColumnWidth(COL_CLIENT,   210)
        self.table.setColumnWidth(COL_PROJ,     290)
        self.table.setColumnWidth(COL_STATE,    110)
        self.table.setColumnWidth(COL_CREATED,  150)
        self.table.setColumnWidth(COL_ACTS,      90)
        self.table.setColumnWidth(COL_NEXTCALL, 150)
        self.table.setColumnWidth(COL_ALARMS,    80)

        self.table.cellClicked.connect(self.on_cell_clicked)

    def _qss_base_dir(self) -> Path:
        if getattr(sys, "frozen", False):
            return Path(sys._MEIPASS) / "GestioTasques" / "ui"
        return Path(__file__).parent

    def _apply_saved_theme(self) -> None:
        settings = QSettings(APP_ORG, APP_APP)
        saved = settings.value("theme", "Fosc")
        self.theme_selector.setCurrentText(saved)
        self.change_theme()

    def change_theme(self) -> None:
        name = self.theme_selector.currentText()
        QSettings(APP_ORG, APP_APP).setValue("theme", name)

        base = self._qss_base_dir()
        try:
            if name == "Clar":
                qss = base / "style_light.qss"
                QApplication.instance().setStyleSheet(qss.read_text("utf-8") if qss.exists() else "")
            elif name == "Fosc":
                qss = base / "style_dark.qss"
                QApplication.instance().setStyleSheet(qss.read_text("utf-8") if qss.exists() else "")
            else:
                QApplication.instance().setStyleSheet("")
            logger.info(f"Tema canviat a: {name}")
        except Exception as e:
            logger.error(f"Error canviant tema: {e}", exc_info=True)

    def save_window_geometry(self) -> None:
        try:
            s = QSettings(APP_ORG, APP_APP)
            s.setValue("main_geometry", self.saveGeometry())
            s.setValue("main_state", self.saveState())
            s.sync()
            logger.debug("Geometria de finestra desada")
        except Exception as e:
            logger.error(f"Error desant geometria: {e}", exc_info=True)

    def restore_window_geometry(self) -> bool:
        try:
            s = QSettings(APP_ORG, APP_APP)
            geo = s.value("main_geometry")
            st  = s.value("main_state")
            restored = False
            
            if geo is not None:
                restored |= self.restoreGeometry(geo)
            if st is not None:
                self.restoreState(st)
                restored = True or restored
            
            # PEGAT 3: Evitar finestres massa petites
            if restored:
                if self.width() < 400 or self.height() < 300:
                    logger.warning("Geometria restaurada massa petita, ignorant.")
                    return False
                
                logger.debug("Geometria de finestra restaurada correctament")
            return restored
            
        except Exception as e:
            logger.error(f"Error restaurant geometria: {e}", exc_info=True)
            return False

    def _create_tray_icon(self) -> None:
        try:
            icon_path = Path(__file__).parent / "icon.png"
            icon = QIcon(str(icon_path)) if icon_path.exists() else self.style().standardIcon(QStyle.SP_ComputerIcon)
            self.tray = QSystemTrayIcon(icon, self)

            self.tray_menu = QMenu(self)
            act_show = QAction("Obrir", self, triggered=self.show_normal)
            act_quit = QAction("Sortir", self, triggered=self.close_app)
            self.tray_menu.addAction(act_show)
            self.tray_menu.addAction(act_quit)

            self.tray.setContextMenu(self.tray_menu)
            self.tray.setToolTip("Assistència telemàtica")
            self.tray.activated.connect(self._on_tray_activated)
            self.tray.show()
            logger.info("Icona de safata creada")
        except Exception as e:
            logger.error(f"Error creant icona de safata: {e}", exc_info=True)

    def _on_tray_activated(self, reason) -> None:
        try:
            if reason in (QSystemTrayIcon.DoubleClick, QSystemTrayIcon.Trigger):
                logger.debug("Clic a la safata - mostrant finestra")
                self.show_normal()
        except Exception as e:
            logger.error(f"Error en _on_tray_activated: {e}", exc_info=True)

    def _start_keep_alive_timer(self) -> None:
        self._keep_alive_timer = QTimer(self)
        self._keep_alive_timer.setTimerType(Qt.PreciseTimer)
        self._keep_alive_timer.timeout.connect(self._keep_alive_ping)
        self._keep_alive_timer.start(30000)
        logger.info("Timer keep-alive iniciat (30s, PreciseTimer)")

    def _keep_alive_ping(self) -> None:
        try:
            # PEGAT 4: ELIMINAR processEvents PER EVITAR BLOQUEIGS
            # QApplication.processEvents()
            
            if sys.platform == 'win32':
                try:
                    import ctypes
                    ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
                except:
                    pass
            
            logger.info(f"Keep-alive ping - visible: {self.isVisible()}")
            
        except Exception as e:
            logger.error(f"Error en keep-alive ping: {e}", exc_info=True)

    def show_normal(self) -> None:
        try:
            logger.info("Mostrant finestra principal")
            self.show()
            self.raise_()
            self.activateWindow()
        except Exception as e:
            logger.error(f"Error mostrant finestra: {e}", exc_info=True)

    def closeEvent(self, event) -> None:
        try:
            # PEGAT 5: Desar sempre
            self.save_window_geometry()
            
            if self._quitting:
                logger.info("Sortida real - acceptant event")
                event.accept()
                return
            
            logger.info("Només amagant finestra")
            self.hide()
            event.ignore()
            
        except Exception as e:
            logger.error(f"Error en closeEvent: {e}", exc_info=True)
            event.ignore()

    def close_app(self) -> None:
        try:
            logger.info("=== TANCANT APLICACIÓ ===")
            self._quitting = True
            
            if sys.platform == 'win32':
                try:
                    import ctypes
                    ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
                    logger.info("Estat d'execució de Windows restaurat")
                except:
                    pass
            
            if hasattr(self, 'alarm_timer'):
                self.alarm_timer.stop()
                logger.info("Timer d'alarmes aturat")
            if hasattr(self, '_keep_alive_timer'):
                self._keep_alive_timer.stop()
                logger.info("Timer keep-alive aturat")
            
            self.save_window_geometry()
            
            if hasattr(self, "tray"):
                self.tray.hide()
                logger.info("Icona de safata amagada")
            
            logger.info("Sortint de QApplication")
            QApplication.instance().quit()
            
        except Exception as e:
            logger.critical(f"Error tancant aplicació: {e}", exc_info=True)
            QApplication.instance().quit()

    def _start_alarm_timer(self) -> None:
        self.alarm_timer = QTimer(self)
        self.alarm_timer.setTimerType(Qt.PreciseTimer)
        self.alarm_timer.timeout.connect(self.check_alarms)
        self.alarm_timer.start(5000)
        logger.info("Timer d'alarmes iniciat (5s, PreciseTimer)")

    # ==============================================================
    # PEGAT 6: CHECK ALARMS BLINDAT (Anti Re-entry + So Segur + NullPool)
    # ==============================================================
    def check_alarms(self) -> None:
        # 1. ATUREM EL TIMER
        self.alarm_timer.stop()

        try:
            pending_alarms_data = []

            # --- FASE DE LECTURA ---
            try:
                now = datetime.now()
                with SessionLocal() as s:
                    pending = (
                        s.query(ProjectAlarm)
                        .filter(ProjectAlarm.fired == False)
                        .filter(ProjectAlarm.when <= now)
                        .order_by(ProjectAlarm.when.asc())
                        .all()
                    )

                    for alarm in pending:
                        project = s.get(ClientProject, alarm.project_id)
                        proj_title = (
                            f"[{project.projecte_id}] {project.nom_client}"
                            if project
                            else f"Projecte #{alarm.project_id}"
                        )
                        
                        pending_alarms_data.append({
                            "alarm_id": alarm.id,
                            "project_id": alarm.project_id,
                            "title": proj_title,
                            "message": alarm.message
                        })

            except Exception as e:
                logger.error(f"Error llegint alarmes: {e}", exc_info=True)
                return 

            # --- FASE D'INTERACCIÓ ---
            for data in pending_alarms_data:
                temp_sound = None
                try:
                    # Notificació
                    if self.isMinimized() or not self.isVisible():
                        if hasattr(self, 'tray') and self.tray.isVisible():
                            self.tray.showMessage("Alarma Activada", f"{data['title']}\n{data['message']}", QSystemTrayIcon.Information, 5000)

                    logger.info(f"Mostrant alarma: {data['title']}")

                    # So
                    try:
                        snd_path = Path(__file__).parent / "alarm.wav"
                        if snd_path.exists():
                            temp_sound = QSoundEffect()
                            temp_sound.setSource(QUrl.fromLocalFile(str(snd_path)))
                            temp_sound.setLoopCount(-2)
                            temp_sound.setVolume(0.9)
                            temp_sound.play()
                    except Exception as e:
                        logger.error(f"Error reproduint so: {e}")

                    # Popup
                    dlg = AlarmPopup(data['title'], data['message'] or "Alarma de projecte", None)
                    dlg.exec()

                    if temp_sound:
                        temp_sound.stop()
                        temp_sound = None

                    # Escriptura a BD
                    with SessionLocal() as s_update:
                        alarm_to_update = s_update.get(ProjectAlarm, data['alarm_id'])
                        if alarm_to_update:
                            now_update = datetime.now()
                            if dlg.chosen_action == "dismiss":
                                alarm_to_update.fired = True
                                logger.info(f"Alarma {data['alarm_id']} aturada")
                            elif dlg.chosen_action == "snooze":
                                mins = dlg.snooze_minutes if dlg.snooze_minutes else 5
                                alarm_to_update.when = now_update + timedelta(minutes=mins)
                                alarm_to_update.fired = False
                                logger.info(f"Alarma {data['alarm_id']} posposada")
                            elif dlg.chosen_action == "open":
                                alarm_to_update.fired = True
                                logger.info(f"Alarma {data['alarm_id']} marcada per obrir")
                            else: # Tancar amb X
                                alarm_to_update.when = now_update + timedelta(minutes=1)
                                alarm_to_update.fired = False
                            s_update.commit()

                    # --- ACCIÓ OBRIR (EL CANVI CLAU) ---
                    if dlg.chosen_action == "open":
                        self.show_normal()
                        self.activateWindow()
                        
                        # IMPORTANT: Usem un Timer per obrir el projecte "després"
                        # Això permet que aquest mètode (check_alarms) acabi netament abans
                        # de començar a obrir finestres pesades.
                        pid = data['project_id']
                        QTimer.singleShot(100, lambda: self.open_project(pid))

                except Exception as e:
                    logger.error(f"Error en acció d'alarma: {e}", exc_info=True)
                    if temp_sound: temp_sound.stop()

        finally:
            # Reactivar el timer de comprovació
            self.alarm_timer.start(5000)

    def current_status_filter(self):
        return self.status.currentData()

    def reload(self) -> None:
        try:
            from PySide6 import QtGui

            st = self.current_status_filter()
            search = (self.search.text() or "").strip() or None
            
            # Fem servir el codi original síncron (sense threads) perquè funcioni tot
            # Però ens assegurem que el repositori faci servir les sessions curtes
            projects = self.repo.get_all(status_filter=st, search=search)

            if self.chk_hide_done.isChecked():
                projects = [p for p in projects if p.estat != int(ProjectStatus.Finalitzat)]

            self.table.setRowCount(0)
            now = datetime.now()

            with SessionLocal() as s:
                for p in projects:
                    r = self.table.rowCount()
                    self.table.insertRow(r)
                    self.table.setRowHeight(r, 52)

                    it_client = QTableWidgetItem(p.nom_client)
                    it_client.setData(Qt.UserRole, p.id)
                    self.table.setItem(r, COL_CLIENT, it_client)

                    self.table.setItem(
                        r,
                        COL_PROJ,
                        QTableWidgetItem(f"{p.projecte_id}\n{p.projecte_descripcio}"),
                    )

                    it_state = QTableWidgetItem(self.status_text(p.estat))
                    if p.estat == int(ProjectStatus.PerIniciar):
                        it_state.setForeground(QtGui.QColor("#f97316"))
                    elif p.estat == int(ProjectStatus.EnCurs):
                        it_state.setForeground(QtGui.QColor("#22c55e"))
                    else:
                        it_state.setForeground(QtGui.QColor("#2563eb"))
                    it_state.setTextAlignment(Qt.AlignCenter)
                    self.table.setItem(r, COL_STATE, it_state)

                    it_created = QTableWidgetItem(
                        p.created_at.strftime("%d/%m/%Y %H:%M")
                    )
                    it_created.setTextAlignment(Qt.AlignCenter)
                    self.table.setItem(r, COL_CREATED, it_created)

                    n_acts = len(p.actuacions) if p.actuacions else 0
                    it_acts = QTableWidgetItem(str(n_acts))
                    it_acts.setTextAlignment(Qt.AlignCenter)
                    self.table.setItem(r, COL_ACTS, it_acts)

                    if getattr(p, "next_call_at", None):
                        it_next = QTableWidgetItem(
                            p.next_call_at.strftime("%d/%m/%Y %H:%M")
                        )
                    else:
                        it_next = QTableWidgetItem("")
                    it_next.setTextAlignment(Qt.AlignCenter)
                    self.table.setItem(r, COL_NEXTCALL, it_next)

                    n_active = (
                        s.query(ProjectAlarm)
                        .filter(ProjectAlarm.project_id == p.id)
                        .filter(ProjectAlarm.fired == False)
                        .filter(ProjectAlarm.when >= now)
                        .count()
                    )
                    it_alarm = QTableWidgetItem("✔" if n_active > 0 else "")
                    it_alarm.setTextAlignment(Qt.AlignCenter)
                    self.table.setItem(r, COL_ALARMS, it_alarm)
                    
        except Exception as e:
            logger.error(f"Error recarregant taula: {e}", exc_info=True)

    @staticmethod
    def status_text(code: int) -> str:
        mapping = {
            ProjectStatus.PerIniciar: "Per iniciar",
            ProjectStatus.EnCurs: "En curs",
            ProjectStatus.Finalitzat: "Finalitzat",
        }
        try:
            return mapping[ProjectStatus(code)]
        except Exception:
            return str(code)

    def on_table_double_clicked(self, index: QModelIndex) -> None:
        try:
            if not index.isValid():
                return
            row = index.row()
            it = self.table.item(row, COL_CLIENT)
            if it is None:
                return
            pid = it.data(Qt.UserRole)
            if pid is not None:
                self.open_project(int(pid))
        except Exception as e:
            logger.error(f"Error obrint projecte des de taula: {e}", exc_info=True)

    def on_cell_clicked(self, row: int, col: int) -> None:
        try:
            if col != COL_ACTS:
                return
            item = self.table.item(row, COL_ACTS)
            if not item or item.text().strip() in ("", "0"):
                return
            it_client = self.table.item(row, COL_CLIENT)
            if it_client is None:
                return
            pid = it_client.data(Qt.UserRole)
            if pid is not None:
                self.open_actuacions(int(pid))
        except Exception as e:
            logger.error(f"Error obrint llistat d'actuacions: {e}", exc_info=True)

    def open_project(self, pid: int) -> None:
        try:
            logger.info(f"Obrint projecte {pid}")
            dlg = ProjectDetails(pid, self)
            if dlg.exec():
                self.reload()
        except Exception as e:
            logger.error(f"Error obrint diàleg de projecte: {e}", exc_info=True)

    def open_actuacions(self, pid: int) -> None:
        try:
            logger.info(f"Obrint llistat d'actuacions del projecte {pid}")
            ActuacionsListDialog(pid, self).exec()
        except Exception as e:
            logger.error(f"Error obrint llistat d'actuacions: {e}", exc_info=True)

    def new_project(self) -> None:
        try:
            logger.info("Creant nou projecte")
            dlg = ProjectDialog(self)
            if dlg.exec():
                self.repo.add_project(dlg.result_project)
                self.reload()
                logger.info("Nou projecte creat")
        except Exception as e:
            logger.error(f"Error creant projecte: {e}", exc_info=True)