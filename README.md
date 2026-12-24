# TeamFlow

TeamFlow is a project and task management app for small teams. Admins create projects, project managers assign tasks, and developers update their progress and add comments.

I built it with Next.js, FastAPI and PostgreSQL, using JWT for login.

## What you need

- Python 3.11 or newer (I suggest 3.12)
- Node.js 20 or newer
- PostgreSQL 14 or newer
- Git Bash (on Windows) or any bash terminal

## Setup

1. Create a database called `team_management` in pgAdmin.
2. Copy `.env.example` to `.env`.
3. In `.env`, add your PostgreSQL password and a long random `JWT_SECRET`.

```text
DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/team_management
```

You don't need to create any tables. The app creates them when it starts.

## Run the app

```bash
./start.sh
```

This installs the packages and starts both the backend and frontend.

- App: http://localhost:3000
- API docs (Swagger): http://localhost:8000/docs
- Health check: http://localhost:8000/api/health

To stop everything:

```bash
./stop.sh
```

## Run it manually

Backend:

```bash
python -m venv .venv
source .venv/Scripts/activate   # Linux/macOS: source .venv/bin/activate
pip install -r backend/requirements.txt
set -a; source .env; set +a     # loads your settings
uvicorn app.main:app --app-dir backend --reload --port 8000
```

Frontend (in a second terminal):

```bash
cd frontend
npm install
npm run dev
```

## Ports

| Service | Port |
|---|---|
| Frontend | 3000 |
| Backend | 8000 |
| PostgreSQL | 5432 |

## Trying it out

The first account you register becomes the admin. After that, you can register more accounts as Developer or Project Manager.

- **Admin:** manages users and projects
- **Project Manager:** creates and assigns tasks in their projects
- **Developer:** updates task status and description, and adds comments

## API overview

| Route | What it does |
|---|---|
| `/api/auth/*` | Register, login, current user |
| `/api/users` | User management (admin) |
| `/api/projects` | Projects and their members |
| `/api/tasks` | Tasks, filters and sorting |
| `/api/tasks/{id}/comments` | Task comments |
| `/api/tasks/{id}/activities` | Task history |
| `/api/dashboard` | Dashboard numbers |

## Tests

```bash
pytest -c backend/pytest.ini backend/tests
```

The tests check login, permissions, projects, task assignment, private tasks, bad input and dashboard numbers. They use a temporary SQLite database, so your real data isn't touched.

## Database

Table details and relationships are in [database_schema.md](database_schema.md).

I added indexes on the columns the app searches or filters often:

| Index | Why |
|---|---|
| `users.email` (unique) | Quick login, no duplicate accounts |
| `projects.name` | Searching projects |
| `tasks.project_id` | Listing a project's tasks |
| `tasks.assigned_developer_id` | Listing a developer's tasks |
| `tasks.status` | Status filter and dashboard counts |
| `tasks.due_date` | Sorting and finding overdue tasks |
| `tasks.title` | Looking up and sorting by title |
| `comments.task_id` | Loading comments |
| `activities.task_id` | Loading history |

