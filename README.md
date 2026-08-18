# Task Management System with CLI Client

This project is a high-quality, production-ready RESTful Task Management system built using Python 3. It consists of a FastAPI backend using asynchronous SQLite for data persistence and a Command-Line Interface (CLI) client to interact with the backend.

The project structure, patterns, exception handler middleware, and schema definitions are designed to match the architectural style of a clean Domain-Driven Design (DDD) layout.

---

## Features

- **RESTful Task Management API**:
  - Full CRUD operations on tasks (Create, Read, Update, Delete).
  - Advanced listing with filtering (by completion status, priority level, search terms) and pagination.
  - Unified `PATCH` endpoint for all task updates (including toggling completion status and assigning priority levels).
- **Date and Time Validation**:
  - Validates that task `due_date` is a future UTC datetime (returns HTTP 422 on past dates).
- **Rate Limiting**:
  - Client IP-based rate limiting middleware (returns HTTP 429 on exceeding limits).
- **Strict Pagination Caps**:
  - Query parameter `limit` is strictly capped at a maximum of 50.
- **SQLite Async Persistence**:
  - Saves tasks locally via `sqlalchemy` and `aiosqlite`.
  - Database schema automatically initializes on application start (lifespan startup handler).
- **Interactive CLI Client**:
  - Colorized console terminal output using standard ANSI escape characters.
  - Full CRUD, toggle completion, and priority level modification commands using the unified backend API.
- **Robust Error Handling**:
  - Global middleware to catch, log, and format exception messages.
  - Detailed Pydantic validation error formatting to return clean messages for client requests.

---

## Directory Structure

```text
task-manager/
├── app/
│   ├── api/
│   │   └── task/
│   │       ├── application/
│   │       │   └── services.py        # Task Orchestration Application services
│   │       ├── domain/
│   │       │   ├── models.py          # SQLAlchemy SQLite Task Model
│   │       │   └── services.py        # Factory, Dataclasses, and DB queries
│   │       └── routers/
│   │           └── task.py            # FastAPI route handlers
│   ├── config/
│   │   ├── db_connection.py           # Async SQLite Session management
│   │   ├── logger.py                  # TimedRotatingFileHandler logs config
│   │   └── settings.py                # Environment and app config settings
│   ├── schema/
│   │   ├── base.py                    # Base models and pagination query parameters
│   │   └── task.py                    # Task validation request/response schemas
│   ├── utils/
│   │   ├── middleware/
│   │   │   └── exception_handler/
│   │   │       ├── custom_exception.py # GlobalExceptionMiddleware
│   │   │       └── request_validator.py# RequestValidationError formatter
│   │   ├── messages/
│   │   │   └── custom_response_messages.py # Predefined response dictionary
│   │   ├── base_model.py              # Activity tracking abstract model
│   │   ├── custom_exception.py        # Core custom exception class
│   │   ├── enums.py                   # Enums for Priority and Sort Order
│   │   └── response_handler.py        # Consistent HTTP response formatter
│   └── main.py                        # App initializer & lifespan setup
├── cli/
│   └── cli.py                         # Argparse CLI tool implementation
├── requirements.txt                   # Dependency list
├── run_api.py                         # Helper script to launch API uvicorn server
├── run_cli.py                         # Helper script to run CLI client
├── test_api.py                        # Automated integration test suite
├── .gitignore                         # Git ignored files configuration
└── README.md                          # Documentation
```

---

## Getting Started

### 1. Installation

Prerequisites: Python 3.8+

Create a virtual environment and install the required dependencies:

```bash
# Navigate to the project folder
cd task-manager

# Create virtual environment
python -m venv env

# Activate virtual environment
# On Windows:
.\env\Scripts\activate
# On Linux/macOS:
source env/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Running the API Backend

Run the uvicorn development server:

```bash
python run_api.py
```

The API will start at [http://127.0.0.1:8000](http://127.0.0.1:8000). Interactive API docs will be available at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).
Upon start, a local database file named `tasks.db` is automatically created in the root directory.

### 3. Running Automated Tests

With the virtual environment active, run:

```bash
python test_api.py
```

This creates a temporary `test_tasks.db` file, executes the test suite, and cleans it up.

---

## CLI Usage Examples

The CLI script `run_cli.py` sends requests to the running backend API. Ensure the API is running in another terminal.

### 1. Register a New User (Signup)
To interact with the task manager, you must first register an account:
```bash
python run_cli.py signup --name "John Doe" --email "john@example.com" --password "Password123!"
```

### 2. Log in (Authenticate)
After registering, log in to generate an access token (which is stored locally in `.token`):
```bash
python run_cli.py login --email "john@example.com" --password "Password123!"
```
*Tip: Pass `--remember-me` to obtain a long-lived session token (7 days instead of 1 hour):*
```bash
python run_cli.py login --email "john@example.com" --password "Password123!" --remember-me
```

### 3. Create a Task
```bash
python run_cli.py create --title "Complete Python Assessment" --description "Finish REST API and CLI assignment" --priority HIGH --due-date "2026-08-25"
```

### 4. List Tasks
List all tasks:
```bash
python run_cli.py list
```

Filter tasks by priority:
```bash
python run_cli.py list --priority high
```

Filter tasks by completion status:
```bash
python run_cli.py list --completed false
```

Search tasks by term:
```bash
python run_cli.py list --search "Python"
```

Pagination:
```bash
python run_cli.py list --page 1 --limit 5
```

### 5. Fetch Task Details
```bash
python run_cli.py get <task_uuid>
```

### 6. Toggle Task Completion Status
```bash
python run_cli.py toggle <task_uuid>
```

### 7. Assign Task Priority Level
```bash
python run_cli.py priority <task_uuid> LOW
```

### 8. Update Task Details
```bash
python run_cli.py update <task_uuid> --title "Updated Title" --completed true
```

### 9. Delete a Task
```bash
python run_cli.py delete <task_uuid>
```

---

## API Endpoints

All responses follow a consistent JSON format:
```json
{
  "success": true,
  "message": "Task fetched successfully.",
  "data": { ... }
}
```

### Endpoints List

| Method | Path | Description | Query Parameters / Body |
| :--- | :--- | :--- | :--- |
| **POST** | `/tasks` | Create a task | Body: `title`, `description` (opt), `priority` (opt), `due_date` (opt) |
| **GET** | `/tasks` | Retrieve tasks listing | Query: `search` (opt), `priority` (opt), `is_completed` (opt), `page` (opt), `limit` (opt, max 50), `sort_order` (opt) |
| **GET** | `/tasks/{id}` | Fetch task detail | None |
| **PATCH** | `/tasks/{id}` | Partially update task | Body: `title`, `description`, `is_completed`, `priority`, `due_date` (all optional) |
| **DELETE** | `/tasks/{id}` | Delete task | None |

---

## Architectural Assumptions & Design Decisions

1. **SQLite Database**: SQLite with async standard driver (`aiosqlite`) was chosen to facilitate testing and validation. No external server infrastructure is required, meaning the assessor can run it with no extra setup steps.
2. **Layered DDD Architecture**: The codebase is split into routers, request/response validation schemas, domain services (which represent basic database operations), application services (which act as orchestrators), and SQLAlchemy models. This promotes clean testability and code maintainability.
3. **Pydantic Validation**: Input validation runs automatically on API requests via Pydantic. If validation fails, `RequestValidator` converts the validation errors into a client-friendly string, returned as a standard `422 Unprocessable Content` response.
4. **CLI connection**: The CLI is built using Python's `argparse` and issues HTTP commands to the API via `httpx`. If the server is offline, the CLI displays a clear, human-friendly error warning.
