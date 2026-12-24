# Database Schema

| Table | Purpose |
|---|---|
| users | Users, password hashes, roles, active status |
| projects | Project details, dates, status, manager reference |
| project_developers | Many-to-many project/developer membership |
| tasks | Task details, project/developer references, priority, status, dates |
| comments | Task comments and author references |
| activities | Immutable status and assignment history entries |

## Relationships

- One project manager may manage many projects.
- A project may contain multiple developers and a developer may join multiple projects.
- A project may contain many tasks.
- A task belongs to one project and is assigned to one developer.
- Tasks have many comments and activity entries.

## Indexes

- `users.email`: unique login lookup.
- `projects.name`: project search.
- `tasks.project_id`: project task listing.
- `tasks.assigned_developer_id`: developer task listing.
- `tasks.status`: dashboard and status filtering.
- `tasks.due_date`: due-date sorting and overdue queries.
- `tasks.title`: task title search.
- `comments.task_id`: comment retrieval.
- `activities.task_id`: activity history retrieval.

Foreign-key cascading removes dependent project tasks and task comments/activity entries where supported.
