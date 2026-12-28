import os
from datetime import date, datetime
from typing import Optional, Literal
from fastapi import Depends, FastAPI, HTTPException, Query, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import or_, text
from sqlalchemy.orm import Session

from .database import Base, engine, get_db
from .models import Activity, Comment, Project, Task, User
from .auth import create_access_token, get_current_user, hash_password, require_roles, verify_password

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Team Management Platform API",
    description="Project, task, collaboration, and analytics API",
    version="1.0.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("FRONTEND_URL", "http://localhost:3000")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def centralized_exception(request: Request, exc: Exception):
    if isinstance(exc, HTTPException):
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
    return JSONResponse(status_code=500, content={"detail": "An unexpected server error occurred"})


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: Literal["project_manager", "developer"] = "developer"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    role: Optional[Literal["admin", "project_manager", "developer"]] = None
    is_active: Optional[bool] = None


class ProjectRequest(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    description: str = ""
    status: Literal["planned", "active", "completed", "on_hold"] = "planned"
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    manager_id: Optional[str] = None
    developer_ids: list[str] = []


class TaskRequest(BaseModel):
    title: str = Field(min_length=2, max_length=180)
    description: str = ""
    project_id: str
    assigned_developer_id: str
    priority: Literal["low", "medium", "high", "critical"] = "medium"
    status: Literal["pending", "in_progress", "in_review", "completed"] = "pending"
    start_date: Optional[date] = None
    due_date: Optional[date] = None


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=180)
    description: Optional[str] = None
    assigned_developer_id: Optional[str] = None
    priority: Optional[Literal["low", "medium", "high", "critical"]] = None
    status: Optional[Literal["pending", "in_progress", "in_review", "completed"]] = None
    start_date: Optional[date] = None
    due_date: Optional[date] = None


class CommentRequest(BaseModel):
    content: str = Field(min_length=1, max_length=2000)


def serialize_user(user: User):
    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role, "is_active": bool(user.is_active), "created_at": user.created_at}


def serialize_project(project: Project):
    return {
        "id": project.id, "name": project.name, "description": project.description, "status": project.status,
        "start_date": project.start_date, "end_date": project.end_date, "manager_id": project.manager_id,
        "manager": serialize_user(project.manager) if project.manager else None,
        "developers": [serialize_user(user) for user in project.developers],
        "task_count": len(project.tasks), "created_at": project.created_at, "updated_at": project.updated_at,
    }


def serialize_task(task: Task):
    return {
        "id": task.id, "title": task.title, "description": task.description, "project_id": task.project_id,
        "project_name": task.project.name if task.project else None,
        "assigned_developer_id": task.assigned_developer_id,
        "developer": serialize_user(task.developer) if task.developer else None,
        "priority": task.priority, "status": task.status, "start_date": task.start_date, "due_date": task.due_date,
        "created_at": task.created_at, "updated_at": task.updated_at,
        "overdue": bool(task.due_date and task.due_date < date.today() and task.status != "completed"),
    }


def paginated(items, total, page, size):
    return {"items": items, "total": total, "page": page, "size": size, "pages": max(1, (total + size - 1) // size)}


def can_access_project(db: Session, user: User, project: Project):
    if user.role == "admin":
        return True
    if user.role == "project_manager" and project.manager_id == user.id:
        return True
    if user.role == "developer" and any(developer.id == user.id for developer in project.developers):
        return True
    return False


def can_access_task(db: Session, user: User, task: Task):
    if user.role == "admin":
        return True
    if user.role == "project_manager" and task.project.manager_id == user.id:
        return True
    if user.role == "developer" and task.assigned_developer_id == user.id:
        return True
    return False


@app.post("/api/auth/register", status_code=201)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == str(payload.email).lower()).first():
        raise HTTPException(409, "Email already registered")
    user_count = db.query(User).count()
    role = "admin" if user_count == 0 else payload.role
    user = User(name=payload.name.strip(), email=str(payload.email).lower(), password_hash=hash_password(payload.password), role=role)
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"token": create_access_token(user), "user": serialize_user(user)}


@app.post("/api/auth/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == str(payload.email).lower()).first()
    if not user or not verify_password(payload.password, user.password_hash) or not user.is_active:
        raise HTTPException(401, "Invalid email or password")
    return {"token": create_access_token(user), "user": serialize_user(user)}


@app.get("/api/auth/me")
def me(user: User = Depends(get_current_user)):
    return serialize_user(user)


@app.get("/api/users")
def list_users(page: int = Query(1, ge=1), size: int = Query(20, ge=1, le=100), role: Optional[str] = None,
               search: str = "", db: Session = Depends(get_db), _: User = Depends(require_roles("admin"))):
    query = db.query(User)
    if role:
        query = query.filter(User.role == role)
    if search:
        query = query.filter(or_(User.name.ilike(f"%{search}%"), User.email.ilike(f"%{search}%")))
    total = query.count()
    users = query.offset((page - 1) * size).limit(size).all()
    return paginated([serialize_user(user) for user in users], total, page, size)


@app.patch("/api/users/{user_id}")
def update_user(user_id: str, payload: UserUpdate, db: Session = Depends(get_db), _: User = Depends(require_roles("admin"))):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(404, "User not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        if field == "is_active":
            value = 1 if value else 0
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return serialize_user(user)


@app.get("/api/projects")
def list_projects(page: int = Query(1, ge=1), size: int = Query(20, ge=1, le=100), search: str = "",
                  status_filter: Optional[str] = Query(None, alias="status"), db: Session = Depends(get_db),
                  user: User = Depends(get_current_user)):
    query = db.query(Project)
    if user.role == "project_manager":
        query = query.filter(Project.manager_id == user.id)
    elif user.role == "developer":
        query = query.join(Project.developers).filter(User.id == user.id)
    if search:
        query = query.filter(or_(Project.name.ilike(f"%{search}%"), Project.description.ilike(f"%{search}%")))
    if status_filter:
        query = query.filter(Project.status == status_filter)
    total = query.count()
    projects = query.offset((page - 1) * size).limit(size).all()
    return paginated([serialize_project(project) for project in projects], total, page, size)


@app.post("/api/projects", status_code=201)
def create_project(payload: ProjectRequest, db: Session = Depends(get_db), _: User = Depends(require_roles("admin"))):
    if payload.manager_id:
        manager = db.query(User).filter(User.id == payload.manager_id, User.role == "project_manager").first()
        if not manager:
            raise HTTPException(400, "Valid project manager is required")
    developers = db.query(User).filter(User.id.in_(payload.developer_ids), User.role == "developer").all() if payload.developer_ids else []
    project = Project(name=payload.name.strip(), description=payload.description, status=payload.status,
                      start_date=payload.start_date, end_date=payload.end_date, manager_id=payload.manager_id,
                      developers=developers)
    db.add(project)
    db.commit()
    db.refresh(project)
    return serialize_project(project)


@app.get("/api/projects/{project_id}")
def get_project(project_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(404, "Project not found")
    if not can_access_project(db, user, project):
        raise HTTPException(403, "You cannot access this project")
    return serialize_project(project)


@app.patch("/api/projects/{project_id}")
def update_project(project_id: str, payload: ProjectRequest, db: Session = Depends(get_db),
                   user: User = Depends(require_roles("admin"))):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(404, "Project not found")
    if payload.manager_id:
        manager = db.query(User).filter(User.id == payload.manager_id, User.role == "project_manager").first()
        if not manager:
            raise HTTPException(400, "Valid project manager is required")
    for field in ("name", "description", "status", "start_date", "end_date", "manager_id"):
        value = getattr(payload, field)
        setattr(project, field, value)
    project.developers = db.query(User).filter(User.id.in_(payload.developer_ids), User.role == "developer").all()
    db.commit()
    db.refresh(project)
    return serialize_project(project)


@app.delete("/api/projects/{project_id}", status_code=204)
def delete_project(project_id: str, db: Session = Depends(get_db), _: User = Depends(require_roles("admin"))):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(404, "Project not found")
    db.delete(project)
    db.commit()
    return None


@app.get("/api/tasks")
def list_tasks(page: int = Query(1, ge=1), size: int = Query(20, ge=1, le=100), status_filter: Optional[str] = Query(None, alias="status"),
               priority: Optional[str] = None, search: str = "", project_id: Optional[str] = None,
               sort: str = "due_date", db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    query = db.query(Task)
    if user.role == "developer":
        query = query.filter(Task.assigned_developer_id == user.id)
    elif user.role == "project_manager":
        query = query.join(Project).filter(Project.manager_id == user.id)
    if status_filter:
        query = query.filter(Task.status == status_filter)
    if priority:
        query = query.filter(Task.priority == priority)
    if project_id:
        query = query.filter(Task.project_id == project_id)
    if search:
        query = query.filter(or_(Task.title.ilike(f"%{search}%"), Task.description.ilike(f"%{search}%")))
    query = query.order_by(Task.due_date.asc().nullsfirst() if sort != "-due_date" else Task.due_date.desc())
    total = query.count()
    tasks = query.offset((page - 1) * size).limit(size).all()
    return paginated([serialize_task(task) for task in tasks], total, page, size)


@app.post("/api/tasks", status_code=201)
def create_task(payload: TaskRequest, db: Session = Depends(get_db), user: User = Depends(require_roles("admin", "project_manager"))):
    project = db.query(Project).filter(Project.id == payload.project_id).first()
    if not project:
        raise HTTPException(404, "Project not found")
    if user.role == "project_manager" and project.manager_id != user.id:
        raise HTTPException(403, "You cannot add tasks to this project")
    developer = db.query(User).filter(User.id == payload.assigned_developer_id, User.role == "developer").first()
    if not developer or developer not in project.developers:
        raise HTTPException(400, "Developer must belong to the project")
    task = Task(**payload.model_dump())
    db.add(task)
    db.flush()
    db.add(Activity(task_id=task.id, actor_id=user.id, action="Task created", details=f"Assigned to {developer.name}"))
    db.commit()
    db.refresh(task)
    return serialize_task(task)


@app.get("/api/tasks/{task_id}")
def get_task(task_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(404, "Task not found")
    if not can_access_task(db, user, task):
        raise HTTPException(403, "You cannot access this task")
    return serialize_task(task)


@app.patch("/api/tasks/{task_id}")
def update_task(task_id: str, payload: TaskUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(404, "Task not found")
    if not can_access_task(db, user, task):
        raise HTTPException(403, "You cannot modify this task")
    if user.role == "developer" and any(field not in ("status", "description") for field in payload.model_dump(exclude_unset=True)):
        raise HTTPException(403, "Developers can only update status and description")
    old_status, old_developer = task.status, task.assigned_developer_id
    changes = payload.model_dump(exclude_unset=True)
    if "assigned_developer_id" in changes:
        developer = db.query(User).filter(User.id == changes["assigned_developer_id"], User.role == "developer").first()
        if not developer or developer not in task.project.developers:
            raise HTTPException(400, "Developer must belong to the project")
    for field, value in changes.items():
        setattr(task, field, value)
    task.updated_at = datetime.utcnow()
    if task.status != old_status:
        db.add(Activity(task_id=task.id, actor_id=user.id, action="Status changed",
                        details=f"{old_status} to {task.status}"))
    if task.assigned_developer_id != old_developer:
        developer = db.query(User).filter(User.id == task.assigned_developer_id).first()
        db.add(Activity(task_id=task.id, actor_id=user.id, action="Assignment changed",
                        details=f"Assigned to {developer.name if developer else 'unknown'}"))
    db.commit()
    db.refresh(task)
    return serialize_task(task)


@app.delete("/api/tasks/{task_id}", status_code=204)
def delete_task(task_id: str, db: Session = Depends(get_db), user: User = Depends(require_roles("admin", "project_manager"))):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(404, "Task not found")
    if user.role == "project_manager" and task.project.manager_id != user.id:
        raise HTTPException(403, "You cannot delete this task")
    db.delete(task)
    db.commit()
    return None


@app.get("/api/tasks/{task_id}/comments")
def get_comments(task_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task or not can_access_task(db, user, task):
        raise HTTPException(404, "Task not found")
    comments = db.query(Comment).filter(Comment.task_id == task_id).order_by(Comment.created_at.asc()).all()
    return [{"id": c.id, "content": c.content, "created_at": c.created_at, "author": serialize_user(c.author)} for c in comments]


@app.post("/api/tasks/{task_id}/comments", status_code=201)
def add_comment(task_id: str, payload: CommentRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task or not can_access_task(db, user, task):
        raise HTTPException(403, "You cannot comment on this task")
    comment = Comment(task_id=task_id, author_id=user.id, content=payload.content.strip())
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return {"id": comment.id, "content": comment.content, "created_at": comment.created_at, "author": serialize_user(user)}


@app.get("/api/tasks/{task_id}/activities")
def get_activities(task_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task or not can_access_task(db, user, task):
        raise HTTPException(404, "Task not found")
    activities = db.query(Activity).filter(Activity.task_id == task_id).order_by(Activity.created_at.desc()).all()
    return [{"id": a.id, "action": a.action, "details": a.details, "created_at": a.created_at, "actor": serialize_user(a.actor)} for a in activities]


@app.get("/api/dashboard")
def dashboard(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if user.role == "developer":
        project_query = db.query(Project).join(Project.developers).filter(User.id == user.id)
        task_query = db.query(Task).filter(Task.assigned_developer_id == user.id)
    elif user.role == "project_manager":
        project_query = db.query(Project).filter(Project.manager_id == user.id)
        task_query = db.query(Task).join(Project).filter(Project.manager_id == user.id)
    else:
        project_query = db.query(Project)
        task_query = db.query(Task)
    projects = project_query.count()
    tasks = task_query.all()
    counts = {
        "pending": sum(t.status == "pending" for t in tasks),
        "in_progress": sum(t.status == "in_progress" for t in tasks),
        "in_review": sum(t.status == "in_review" for t in tasks),
        "completed": sum(t.status == "completed" for t in tasks),
        "overdue": sum(bool(t.due_date and t.due_date < date.today() and t.status != "completed") for t in tasks),
    }
    total = len(tasks)
    return {
        "total_projects": projects,
        "total_tasks": total,
        **counts,
        "completion_percentage": round(counts["completed"] * 100 / total, 1) if total else 0,
        "status_chart": [{"name": "Pending", "value": counts["pending"]}, {"name": "In Progress", "value": counts["in_progress"]},
                         {"name": "In Review", "value": counts["in_review"]}, {"name": "Completed", "value": counts["completed"]}],
        "priority_chart": [{"name": priority.title(), "value": sum(t.priority == priority for t in tasks)}
                           for priority in ("low", "medium", "high", "critical")],
    }


@app.get("/api/health")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}
