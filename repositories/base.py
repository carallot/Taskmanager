# GestioTasques/repositories/base.py
import logging
from contextlib import contextmanager
from sqlalchemy.exc import SQLAlchemyError
from ..database import SessionLocal

logger = logging.getLogger(__name__)


@contextmanager
def session_scope():
    """
    Context manager per gestionar sessions de BD:
      - Obre sessió
      - Fa COMMIT si tot va bé
      - Fa ROLLBACK si hi ha error
      - Tanca la sessió sempre
    """
    s = SessionLocal()
    try:
        yield s
        s.commit()
        logger.debug("Transacció completada amb èxit")
    except SQLAlchemyError as e:
        logger.error(f"Error en transacció, fent rollback: {e}", exc_info=True)
        s.rollback()
        raise
    except Exception as e:
        logger.error(f"Error inesperat en transacció: {e}", exc_info=True)
        s.rollback()
        raise
    finally:
        s.close()
        logger.debug("Sessió de BD tancada")