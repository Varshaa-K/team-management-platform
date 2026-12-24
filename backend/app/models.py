import uuid
from datetime import datetime
from sqlalchemy import Column, Date, DateTime, Enum, ForeignKey, Integer, String, Table, Text
from sqlalchemy.orm import relationship
from .database import Base


project_developers = Table(
    "project_developers",
    Base.metadata,
    Column("project_id", String(36), ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True),
    Column("developer_id", String(36), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
)


class User(Base):
    __tablename__ = "users"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(120), nullable=False)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(Enum("admin", "project_manager", "developer", name="user_role"), nullable=False)
    is_active = Column(Integer, default=1, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    managed_projects = relationship("Project", back_populates="manager", foreign_keys="Project.manager_id")
    developer_projects = relationship("Project", secondary=project_developers, back_populates="developers")
    assigned_tasks = relationship("Task", back_populates="developer", foreign_keys="Task.assigned_developer_id")


class Project(Base):
    __tablename__ = "projects"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(180), nullable=False, index=True)
    description = Column(Text, default="")
    status = Column(Enum("planned", "active", "completed", "on_hold", name="project_status"), default="planned", nullable=False)
    start_date = Column(Date)
    end_date = Column(Date)
    manager_id = Column(String(36), ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    manager = relationship("User", back_populates="managed_projects", foreign_keys=[manager_id])
    developers = relationship("User", secondary=project_developers, back_populates="developer_projects")
    tasks = relationship("Task", back_populates="project", cascade="all, delete-orphan")


class Task(Base):
    __tablename__ = "tasks"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String(180), nullable=False, index=True)
    description = Column(Text, default="")
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    assigned_developer_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    priority = Column(Enum("low", "medium", "high", "critical", name="task_priority"), default="medium", nullable=False)
    status = Column(Enum("pending", "in_progress", "in_review", "completed", name="task_status"), default="pending", nullable=False, index=True)
    start_date = Column(Date)
    due_date = Column(Date, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    project = relationship("Project", back_populates="tasks")
    developer = relationship("User", back_populates="assigned_tasks", foreign_keys=[assigned_developer_id])
    comments = relationship("Comment", back_populates="task", cascade="all, delete-orphan")
    activities = relationship("Activity", back_populates="task", cascade="all, delete-orphan")


class Comment(Base):
    __tablename__ = "comments"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    task_id = Column(String(36), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True)
    author_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    task = relationship("Task", back_populates="comments")
    author = relationship("User")


class Activity(Base):
    __tablename__ = "activities"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    task_id = Column(String(36), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True)
    actor_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    action = Column(String(120), nullable=False)
    details = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    task = relationship("Task", back_populates="activities")
    actor = relationship("User")
