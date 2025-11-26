from __future__ import annotations
from sqlalchemy import Integer, String, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime, timezone
from enum import IntEnum
from .database import Base

class ProjectStatus(IntEnum):
    PerIniciar = 0
    EnCurs = 1
    Finalitzat = 2

class ClientProject(Base):
    __tablename__ = "client_projects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nom_client: Mapped[str] = mapped_column(String(200), default="")
    projecte_id: Mapped[str] = mapped_column(String(100), default="")
    projecte_descripcio: Mapped[str] = mapped_column(String(500), default="")
    cif: Mapped[str] = mapped_column(String(20), default="")
    telefon: Mapped[str] = mapped_column(String(50), default="")
    mail: Mapped[str] = mapped_column(String(200), default="")
    persona_contacte: Mapped[str] = mapped_column(String(200), default="")
    estat: Mapped[int] = mapped_column(Integer, default=int(ProjectStatus.PerIniciar))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    docs_dir: Mapped[str] = mapped_column(String(500), default="")
    next_call_at: Mapped[datetime | None] = mapped_column(
            DateTime, nullable=True
        )

    actuacions: Mapped[list["Actuacio"]] = relationship(
        "Actuacio",
        back_populates="client_project",
        cascade="all, delete-orphan",
    )

    alarms: Mapped[list["ProjectAlarm"]] = relationship(
        "ProjectAlarm",
        back_populates="project",
        cascade="all, delete-orphan",
    )

class Actuacio(Base):
    __tablename__ = "actuacions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    client_project_id: Mapped[int] = mapped_column(ForeignKey("client_projects.id"))
    titol: Mapped[str] = mapped_column(String(200), default="")
    descripcio: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    client_project: Mapped[ClientProject] = relationship("ClientProject", back_populates="actuacions")

class ProjectAlarm(Base):
    __tablename__ = "project_alarms"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("client_projects.id"))
    when: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    message: Mapped[str] = mapped_column(String(500), default="")
    fired: Mapped[bool] = mapped_column(Boolean, default=False)

    project: Mapped[ClientProject] = relationship("ClientProject", back_populates="alarms")
