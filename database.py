# GestioTasques/database.py
import logging
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from sqlalchemy.pool import NullPool # <-- CANVIAT DE StaticPool A NullPool
from pathlib import Path

logger = logging.getLogger(__name__)

DB_PATH = (Path(__file__).parent / "app.db").absolute()
DATABASE_URL = f"sqlite:///{DB_PATH.as_posix()}"

logger.info(f"Usant base de dades: {DB_PATH}")

class Base(DeclarativeBase):
    pass

# Configuració millorada del motor SQLite
engine = create_engine(
    DATABASE_URL,
    echo=False,
    future=True,
    # Configuració específica per SQLite
    connect_args={
        "check_same_thread": False,  # Permet múltiples threads
        "timeout": 30.0,  # Timeout de 30 segons per bloquejos
    },
    # Pool de connexions per aplicacions amb múltiples threads
    poolclass=NullPool, # <-- CLAU: Garanteix una nova connexió per a cada fil/sessió
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
    future=True,
)

logger.debug("Motor de base de dades configurat correctament")