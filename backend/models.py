"""SQLAlchemy ORM models for Project, Design, and GeneratedFile."""

import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from backend.database import Base


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    title = Column(String(255), nullable=False, default="Untitled Project")
    product_idea = Column(Text, nullable=False)
    design_json = Column(JSON, nullable=True)
    design_approved = Column(Integer, default=0)  # boolean: 0 or 1
    status = Column(String(50), default="idea_submitted")  # idea_submitted, design_generated, design_approved, generating, completed, failed
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    files = relationship("GeneratedFile", back_populates="project", cascade="all, delete-orphan")


class Design(Base):
    """Stores design versions for a project (keeps history)."""
    __tablename__ = "designs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    design_data = Column(JSON, nullable=False)
    version = Column(Integer, default=1)
    approved = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    project = relationship("Project", backref="designs")


class GeneratedFile(Base):
    __tablename__ = "generated_files"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    service_name = Column(String(100), nullable=False)
    file_path = Column(String(500), nullable=False)
    content = Column(Text, nullable=False)
    language = Column(String(50), default="")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    project = relationship("Project", back_populates="files")