# GestioTasques/repositories/project_repository.py
import logging
from typing import List, Optional
from datetime import datetime

from sqlalchemy import select, or_
from sqlalchemy.orm import selectinload
from sqlalchemy.exc import SQLAlchemyError

from ..models import ClientProject, Actuacio, ProjectStatus, ProjectAlarm
from .base import session_scope

logger = logging.getLogger(__name__)


class ProjectRepository:
    """Repositori per gestionar projectes, actuacions i alarmes."""
    
    # ---------- PROJECTES ----------

    def get_all(
        self,
        status_filter: Optional[ProjectStatus] = None,
        search: Optional[str] = None,
    ) -> List[ClientProject]:
        """Obté tots els projectes amb filtres opcionals."""
        try:
            with session_scope() as s:
                stmt = select(ClientProject).options(
                    selectinload(ClientProject.actuacions),
                    selectinload(ClientProject.alarms),
                )

                if status_filter is not None:
                    stmt = stmt.where(ClientProject.estat == int(status_filter))

                if search:
                    like = f"%{search.lower()}%"
                    stmt = stmt.where(
                        or_(
                            ClientProject.nom_client.ilike(like),
                            ClientProject.projecte_id.ilike(like),
                            ClientProject.projecte_descripcio.ilike(like),
                        )
                    )

                stmt = stmt.order_by(ClientProject.created_at.desc())
                result = list(s.scalars(stmt).all())
                
                logger.debug(f"Carregats {len(result)} projectes (filter={status_filter}, search={search})")
                return result
                
        except SQLAlchemyError as e:
            logger.error(f"Error carregant projectes: {e}", exc_info=True)
            return []

    def get_by_id(self, project_id: int) -> Optional[ClientProject]:
        """Obté un projecte per ID amb totes les seves relacions."""
        try:
            with session_scope() as s:
                stmt = (
                    select(ClientProject)
                    .options(selectinload(ClientProject.actuacions))
                    .options(selectinload(ClientProject.alarms))
                    .where(ClientProject.id == project_id)
                )
                result = s.scalars(stmt).first()
                
                if result:
                    logger.debug(f"Projecte {project_id} carregat")
                else:
                    logger.warning(f"Projecte {project_id} no trobat")
                    
                return result
                
        except SQLAlchemyError as e:
            logger.error(f"Error carregant projecte {project_id}: {e}", exc_info=True)
            return None

    def add_project(self, project: ClientProject) -> ClientProject:
        """Afegeix un nou projecte."""
        try:
            with session_scope() as s:
                s.add(project)
                s.flush()
                s.refresh(project)
                logger.info(f"Projecte creat amb ID {project.id}")
                return project
                
        except SQLAlchemyError as e:
            logger.error(f"Error creant projecte: {e}", exc_info=True)
            raise

    def update_project(self, project: ClientProject) -> None:
        """Actualitza un projecte existent."""
        try:
            with session_scope() as s:
                s.merge(project)
                logger.info(f"Projecte {project.id} actualitzat")
                
        except SQLAlchemyError as e:
            logger.error(f"Error actualitzant projecte {project.id}: {e}", exc_info=True)
            raise

    def delete_project(self, project_id: int) -> None:
        """Elimina un projecte i totes les seves relacions."""
        try:
            with session_scope() as s:
                obj = s.get(ClientProject, project_id)
                if obj:
                    s.delete(obj)
                    logger.info(f"Projecte {project_id} eliminat")
                else:
                    logger.warning(f"Intent d'eliminar projecte {project_id} que no existeix")
                    
        except SQLAlchemyError as e:
            logger.error(f"Error eliminant projecte {project_id}: {e}", exc_info=True)
            raise

    # ---------- ACTUACIONS ----------

    def add_actuacio(
        self, project_id: int, titol: str, descripcio: Optional[str]
    ) -> Actuacio:
        """Afegeix una nova actuació a un projecte."""
        try:
            actuacio = Actuacio(
                client_project_id=project_id,
                titol=" ".join(titol.strip().split()),
                descripcio=(descripcio or "").strip() or None,
                created_at=datetime.now(),
            )
            with session_scope() as s:
                s.add(actuacio)
                s.flush()
                s.refresh(actuacio)
                logger.info(f"Actuació {actuacio.id} creada per projecte {project_id}")
                return actuacio
                
        except SQLAlchemyError as e:
            logger.error(f"Error creant actuació: {e}", exc_info=True)
            raise

    def get_actuacions(self, project_id: int) -> List[Actuacio]:
        """Obté totes les actuacions d'un projecte."""
        try:
            with session_scope() as s:
                stmt = (
                    select(Actuacio)
                    .where(Actuacio.client_project_id == project_id)
                    .order_by(Actuacio.created_at.desc())
                )
                result = list(s.scalars(stmt).all())
                logger.debug(f"Carregades {len(result)} actuacions del projecte {project_id}")
                return result
                
        except SQLAlchemyError as e:
            logger.error(f"Error carregant actuacions del projecte {project_id}: {e}", exc_info=True)
            return []

    def delete_actuacio(self, actuacio_id: int) -> None:
        """Elimina una actuació."""
        try:
            with session_scope() as s:
                obj = s.get(Actuacio, actuacio_id)
                if obj:
                    s.delete(obj)
                    logger.info(f"Actuació {actuacio_id} eliminada")
                else:
                    logger.warning(f"Intent d'eliminar actuació {actuacio_id} que no existeix")
                    
        except SQLAlchemyError as e:
            logger.error(f"Error eliminant actuació {actuacio_id}: {e}", exc_info=True)
            raise

    def update_actuacio(self, actuacio: Actuacio) -> None:
        """Actualitza una actuació existent."""
        try:
            with session_scope() as s:
                s.merge(actuacio)
                logger.info(f"Actuació {actuacio.id} actualitzada")
                
        except SQLAlchemyError as e:
            logger.error(f"Error actualitzant actuació {actuacio.id}: {e}", exc_info=True)
            raise

    # ---------- ALARMES ----------

    def add_alarm(self, project_id: int, when: datetime, message: str) -> ProjectAlarm:
        """Afegeix una nova alarma a un projecte."""
        try:
            if when.tzinfo is not None:
                when = when.replace(tzinfo=None)

            alarm = ProjectAlarm(
                project_id=project_id,
                when=when,
                message=message,
                fired=False,
            )

            with session_scope() as s:
                s.add(alarm)
                s.flush()
                s.refresh(alarm)
                logger.info(f"Alarma {alarm.id} creada per projecte {project_id}")
                return alarm
                
        except SQLAlchemyError as e:
            logger.error(f"Error creant alarma: {e}", exc_info=True)
            raise

    def get_alarms(self, project_id: int) -> List[ProjectAlarm]:
        """Obté totes les alarmes d'un projecte."""
        try:
            with session_scope() as s:
                stmt = (
                    select(ProjectAlarm)
                    .where(ProjectAlarm.project_id == project_id)
                    .order_by(ProjectAlarm.when.asc())
                )
                result = list(s.scalars(stmt).all())
                logger.debug(f"Carregades {len(result)} alarmes del projecte {project_id}")
                return result
                
        except SQLAlchemyError as e:
            logger.error(f"Error carregant alarmes del projecte {project_id}: {e}", exc_info=True)
            return []

    def update_alarm(self, alarm: ProjectAlarm) -> None:
        """Actualitza una alarma existent."""
        try:
            with session_scope() as s:
                if alarm.when.tzinfo is not None:
                    alarm.when = alarm.when.replace(tzinfo=None)
                s.merge(alarm)
                logger.info(f"Alarma {alarm.id} actualitzada")
                
        except SQLAlchemyError as e:
            logger.error(f"Error actualitzant alarma {alarm.id}: {e}", exc_info=True)
            raise

    def delete_alarm(self, alarm_id: int) -> None:
        """Elimina una alarma."""
        try:
            with session_scope() as s:
                obj = s.get(ProjectAlarm, alarm_id)
                if obj:
                    s.delete(obj)
                    logger.info(f"Alarma {alarm_id} eliminada")
                else:
                    logger.warning(f"Intent d'eliminar alarma {alarm_id} que no existeix")
                    
        except SQLAlchemyError as e:
            logger.error(f"Error eliminant alarma {alarm_id}: {e}", exc_info=True)
            raise