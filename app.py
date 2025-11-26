# app.py
import sys
import socket
import logging
from pathlib import Path
from datetime import datetime

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon

from GestioTasques.database import Base, engine
from GestioTasques.ui.main_window import MainWindow

# ============================================
# CONFIGURACIÓ DE LOGGING DINÀMICA
# ============================================
# Directori de l'aplicació
if getattr(sys, 'frozen', False):
    # Si està compilada
    APP_DIR = Path(sys.executable).parent
else:
    # Si està en desenvolupament
    APP_DIR = Path(__file__).parent

LOG_FILE = APP_DIR / "gestiotasques_debug.log"
CONFIG_FILE = APP_DIR / "gestiotasques_config.ini"

def get_log_level():
    """Llegeix el nivell de log des del fitxer de configuració."""
    try:
        if CONFIG_FILE.exists():
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line.startswith('LOG_LEVEL='):
                        level = line.split('=', 1)[1].strip().upper()
                        # Validar que sigui un nivell vàlid
                        if hasattr(logging, level):
                            return getattr(logging, level)
    except Exception as e:
        print(f"Error llegint configuració: {e}")
    return logging.INFO  # Per defecte

# Configurar logging amb nivell dinàmic
current_level = get_log_level()
logging.basicConfig(
    level=current_level,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE, mode='a', encoding='utf-8'),
    ]
)
logger = logging.getLogger(__name__)

# Informar configuració
logger.info("="*60)
logger.info(f"Directori de l'aplicació: {APP_DIR}")
logger.info(f"Fitxer de configuració: {CONFIG_FILE}")
logger.info(f"Nivell de logging: {logging.getLevelName(current_level)}")

# Redirigir stdout i stderr al log (només si INFO o DEBUG)
if current_level <= logging.INFO:
    class LoggerWriter:
        def __init__(self, level):
            self.level = level

        def write(self, message):
            if message.strip():
                self.level(message.strip())

        def flush(self):
            pass

    sys.stdout = LoggerWriter(logger.info)
    sys.stderr = LoggerWriter(logger.error)

# ============================================
# SINGLETON SOCKET
# ============================================
_singleton_socket = None

def already_running() -> bool:
    """Retorna True si ja hi ha una instància en marxa."""
    global _singleton_socket
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", 52789))
    except OSError:
        logger.warning("Ja hi ha una instància de l'aplicació en marxa")
        return True

    s.listen(1)
    _singleton_socket = s
    logger.info("Instància única confirmada")
    return False


def main():
    logger.info("="*60)
    logger.info(f"Iniciant GestioTasques v1.0 - {datetime.now()}")
    logger.info("="*60)
    
    if already_running():
        logger.info("Sortint per instància duplicada")
        return

    try:
        logger.info("Creant taules de base de dades...")
        Base.metadata.create_all(bind=engine)
        logger.info("Base de dades inicialitzada correctament")
    except Exception as e:
        logger.error(f"Error creant base de dades: {e}", exc_info=True)
        return

    try:
        logger.info("Iniciant QApplication...")
        app = QApplication(sys.argv)
        app.setQuitOnLastWindowClosed(False)

        # Icona global
        icon_path = Path(__file__).parent / "ui" / "icon.ico"
        if icon_path.exists():
            app.setWindowIcon(QIcon(str(icon_path)))
            logger.info(f"Icona carregada: {icon_path}")

        logger.info("Creant finestra principal...")
        w = MainWindow()
        w.show()
        
        logger.info("Aplicació iniciada correctament. Entrant al event loop.")
        exit_code = app.exec()
        
        logger.info(f"Aplicació tancada amb codi: {exit_code}")
        sys.exit(exit_code)
        
    except Exception as e:
        logger.critical(f"Error crític a l'aplicació: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()