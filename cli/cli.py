# Standard library imports
import os
import sys
import argparse
from datetime import datetime
from typing import Optional, List, Dict, Any

# Third-party imports
import httpx

# Local settings / values
DEFAULT_API_URL = "http://127.0.0.1:8000"
TOKEN_FILE = ".token"

# ANSI Colors
COLOR_RESET = "\033[0m"
COLOR_BOLD = "\033[1m"
COLOR_GREEN = "\033[92m"
COLOR_YELLOW = "\033[93m"
COLOR_RED = "\033[91m"
COLOR_BLUE = "\033[94m"
COLOR_CYAN = "\033[96m"
COLOR_GRAY = "\033[90m"


def save_token(token: str):
    try:
        with open(TOKEN_FILE, "w", encoding="utf-8") as f:
            f.write(token)
    except Exception as e:
        print_error(f"Failed to save token: {str(e)}")


def load_token() -> Optional[str]:
    if os.path.exists(TOKEN_FILE):
        try:
            with open(TOKEN_FILE, "r", encoding="utf-8") as f:
                return f.read().strip()
        except Exception:
            return None
    return None


def clear_token():
    if os.path.exists(TOKEN_FILE):
        try:
            os.remove(TOKEN_FILE)
        except Exception:
            pass


def get_client(api_url: str) -> httpx.Client:
    headers = {}
    token = load_token()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return httpx.Client(base_url=api_url, timeout=10.0, headers=headers)


def ensure_authenticated():
    if not load_token():
        print_error("You must login first. Run:\n  python run_cli.py login --email EMAIL --password PASSWORD")
        sys.exit(1)


def print_error(msg: str):
    print(f"{COLOR_RED}{COLOR_BOLD}Error:{COLOR_RESET} {msg}", file=sys.stderr)


def print_success(msg: str):
    print(f"{COLOR_GREEN}{COLOR_BOLD}Success:{COLOR_RESET} {msg}")


def format_date(date_str: Optional[str]) -> str:
    if not date_str:
        return "N/A"
    try:
        # Pydantic returns ISO format like "2026-08-25T12:00:00+00:00"
        dt = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
        return dt.strftime("%Y-%m-%d %H:%M")
    except Exception:
        return str(date_str)[:16]


def get_priority_colored(priority: str) -> str:
    p = priority.upper()
    if p == "HIGH":
        return f"{COLOR_RED}{COLOR_BOLD}HIGH{COLOR_RESET}"
    elif p == "MEDIUM":
        return f"{COLOR_YELLOW}{COLOR_BOLD}MEDIUM{COLOR_RESET}"
    elif p == "LOW":
        return f"{COLOR_BLUE}{COLOR_BOLD}LOW{COLOR_RESET}"
    return priority


def get_status_colored(is_completed: bool) -> str:
    if is_completed:
        return f"{COLOR_GREEN}[Completed]{COLOR_RESET}"
    return f"{COLOR_RED}[Pending]{COLOR_RESET}"


def print_task_table(tasks: List[Dict[str, Any]]):
    if not tasks:
        print("No tasks found.")
        return

    # Columns: ID (Short), Title, Priority, Status, Due Date
    headers = ["ID", "Title", "Priority", "Status", "Due Date"]
    col_widths = [8, 30, 8, 12, 16]

    formatted_rows = []
    for task in tasks:
        tid = str(task["id"])[:8]
        title = task["title"]
        if len(title) > 30:
            title = title[:27] + "..."

        priority_raw = task["priority"]
        priority_colored = get_priority_colored(priority_raw)
        status_colored = get_status_colored(task["is_completed"])
        due_date = format_date(task["due_date"])

        # Construct the padded columns manually
        pad_id = tid.ljust(col_widths[0])
        pad_title = title.ljust(col_widths[1])

        # Padding adjustments for colored cells:
        ansi_priority_len = len(priority_colored) - len(priority_raw)
        pad_priority = priority_colored.ljust(col_widths[2] + ansi_priority_len)

        status_visible_len = len("[Completed]") if task["is_completed"] else len("[Pending]")
        ansi_status_len = len(status_colored) - status_visible_len
        pad_status = status_colored.ljust(col_widths[3] + ansi_status_len)

        pad_due = due_date.ljust(col_widths[4])

        formatted_rows.append([pad_id, pad_title, pad_priority, pad_status, pad_due])

    # Header line
    header_line = " | ".join(f"{h:<{w}}" for h, w in zip(headers, col_widths))
    print(f"{COLOR_BOLD}{header_line}{COLOR_RESET}")
    print("-" * (sum(col_widths) + 3 * (len(headers) - 1)))
    for r in formatted_rows:
        print(" | ".join(r))


def print_single_task(task: Dict[str, Any]):
    print(f"{COLOR_CYAN}{COLOR_BOLD}=== Task Details ==={COLOR_RESET}")
    print(f"{COLOR_BOLD}ID:{COLOR_RESET}          {task['id']}")
    print(f"{COLOR_BOLD}Title:{COLOR_RESET}       {task['title']}")
    print(f"{COLOR_BOLD}Description:{COLOR_RESET} {task['description'] or 'N/A'}")
    print(f"{COLOR_BOLD}Priority:{COLOR_RESET}    {get_priority_colored(task['priority'])}")
    print(f"{COLOR_BOLD}Status:{COLOR_RESET}      {get_status_colored(task['is_completed'])}")
    print(f"{COLOR_BOLD}Due Date:{COLOR_RESET}    {format_date(task['due_date'])}")
    print(f"{COLOR_BOLD}Created At:{COLOR_RESET}  {format_date(task['created_at'])}")
    print(f"{COLOR_BOLD}Updated At:{COLOR_RESET}  {format_date(task['updated_at'])}")


def handle_error_response(response: httpx.Response):
    try:
        body = response.json()
        message = body.get("message", "Request failed.")
        print_error(message)
    except Exception:
        print_error(f"HTTP {response.status_code}: {response.text}")


# Command implementations
def do_signup(args):
    payload = {
        "name": args.name,
        "email": args.email,
        "password": args.password,
    }
    try:
        with get_client(args.api_url) as client:
            res = client.post("/auth/register", json=payload)
            if res.status_code == 201:
                print_success(res.json().get("message", "Registration successful!"))
                print("You can now log in using: python run_cli.py login")
            else:
                handle_error_response(res)
    except httpx.RequestError as exc:
        print_error(f"HTTP request failed: {exc}. Ensure the backend is running.")
    except Exception as e:
        print_error(str(e))


def do_login(args):
    payload = {
        "email": args.email,
        "password": args.password,
        "remember_me": args.remember_me,
    }
    try:
        with get_client(args.api_url) as client:
            res = client.post("/auth/login", json=payload)
            if res.status_code == 200:
                body = res.json()
                print_success(body.get("message", "Login successful!"))
                token = body["data"]["access_token"]
                save_token(token)
                print(f"Logged in as: {body['data']['user']['name']} ({body['data']['user']['email']})")
            else:
                handle_error_response(res)
    except httpx.RequestError as exc:
        print_error(f"HTTP request failed: {exc}. Ensure the backend is running.")
    except Exception as e:
        print_error(str(e))


def do_logout(args):
    clear_token()
    print_success("Logged out successfully.")


def do_list(args):
    ensure_authenticated()
    params = {}
    if args.priority:
        params["priority"] = args.priority.upper()
    if args.completed is not None:
        params["is_completed"] = "true" if args.completed.lower() in ("true", "1", "yes") else "false"
    if args.search:
        params["search"] = args.search
    if args.sort:
        params["sort_order"] = args.sort.lower()
    if args.page:
        params["page"] = args.page
    if args.limit:
        params["limit"] = args.limit

    try:
        with get_client(args.api_url) as client:
            res = client.get("/tasks", params=params)
            if res.status_code == 200:
                data = res.json()
                print_task_table(data.get("data", []))
                print(f"{COLOR_GRAY}Total Count: {data.get('count', 0)}{COLOR_RESET}")
            else:
                handle_error_response(res)
    except httpx.RequestError as exc:
        print_error(f"HTTP request failed: {exc}. Ensure the backend is running.")
    except Exception as e:
        print_error(str(e))


def do_create(args):
    ensure_authenticated()
    payload = {"title": args.title}
    if args.description:
        payload["description"] = args.description
    if args.priority:
        payload["priority"] = args.priority.upper()
    if args.due_date:
        try:
            due_str = args.due_date
            if len(due_str) == 10:
                due_str += "T23:59:59Z"
            payload["due_date"] = due_str
        except Exception:
            print_error("Invalid date format. Use YYYY-MM-DD or ISO-8601.")
            return

    try:
        with get_client(args.api_url) as client:
            res = client.post("/tasks", json=payload)
            if res.status_code == 201:
                body = res.json()
                print_success(body.get("message"))
                print_single_task(body.get("data"))
            else:
                handle_error_response(res)
    except httpx.RequestError as exc:
        print_error(f"HTTP request failed: {exc}. Ensure the backend is running.")
    except Exception as e:
        print_error(str(e))


def do_get(args):
    ensure_authenticated()
    try:
        with get_client(args.api_url) as client:
            res = client.get(f"/tasks/{args.id}")
            if res.status_code == 200:
                print_single_task(res.json().get("data"))
            else:
                handle_error_response(res)
    except httpx.RequestError as exc:
        print_error(f"HTTP request failed: {exc}. Ensure the backend is running.")
    except Exception as e:
        print_error(str(e))


def do_update(args):
    ensure_authenticated()
    payload = {}
    if args.title is not None:
        payload["title"] = args.title
    if args.description is not None:
        payload["description"] = args.description
    if args.priority is not None:
        payload["priority"] = args.priority.upper()
    if args.completed is not None:
        payload["is_completed"] = args.completed.lower() in ("true", "1", "yes")
    if args.due_date is not None:
        if args.due_date == "":
            payload["due_date"] = None
        else:
            due_str = args.due_date
            if len(due_str) == 10:
                due_str += "T23:59:59Z"
            payload["due_date"] = due_str

    if not payload:
        print_error("No update fields provided. Specify at least one field to update.")
        return

    try:
        with get_client(args.api_url) as client:
            res = client.patch(f"/tasks/{args.id}", json=payload)
            if res.status_code == 200:
                body = res.json()
                print_success(body.get("message"))
                print_single_task(body.get("data"))
            else:
                handle_error_response(res)
    except httpx.RequestError as exc:
        print_error(f"HTTP request failed: {exc}. Ensure the backend is running.")
    except Exception as e:
        print_error(str(e))


def do_delete(args):
    ensure_authenticated()
    try:
        with get_client(args.api_url) as client:
            res = client.delete(f"/tasks/{args.id}")
            if res.status_code == 200:
                print_success(res.json().get("message"))
            else:
                handle_error_response(res)
    except httpx.RequestError as exc:
        print_error(f"HTTP request failed: {exc}. Ensure the backend is running.")
    except Exception as e:
        print_error(str(e))


def do_toggle(args):
    ensure_authenticated()
    try:
        with get_client(args.api_url) as client:
            # Get current task to toggle status
            res_get = client.get(f"/tasks/{args.id}")
            if res_get.status_code != 200:
                handle_error_response(res_get)
                return
            current_task = res_get.json().get("data", {})
            current_status = current_task.get("is_completed", False)

            res = client.patch(
                f"/tasks/{args.id}",
                json={"is_completed": not current_status}
            )
            if res.status_code == 200:
                body = res.json()
                print_success(body.get("message"))
                print_single_task(body.get("data"))
            else:
                handle_error_response(res)
    except httpx.RequestError as exc:
        print_error(f"HTTP request failed: {exc}. Ensure the backend is running.")
    except Exception as e:
        print_error(str(e))


def do_priority(args):
    ensure_authenticated()
    try:
        with get_client(args.api_url) as client:
            res = client.patch(
                f"/tasks/{args.id}",
                json={"priority": args.level.upper()},
            )
            if res.status_code == 200:
                body = res.json()
                print_success(body.get("message"))
                print_single_task(body.get("data"))
            else:
                handle_error_response(res)
    except httpx.RequestError as exc:
        print_error(f"HTTP request failed: {exc}. Ensure the backend is running.")
    except Exception as e:
        print_error(str(e))


def main():
    parser = argparse.ArgumentParser(
        description="Task Manager Command-Line Interface (CLI)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--api-url",
        default=DEFAULT_API_URL,
        help=f"Base URL of the Task Manager REST API (default: {DEFAULT_API_URL})",
    )

    subparsers = parser.add_subparsers(title="Commands", dest="command")

    # Signup Command
    signup_parser = subparsers.add_parser("signup", help="Register a new user account")
    signup_parser.add_argument("--name", required=True, help="User Full Name")
    signup_parser.add_argument("--email", required=True, help="Email address")
    signup_parser.add_argument("--password", required=True, help="Password (min 8 chars, uppercase, lowercase, special char)")
    signup_parser.set_defaults(func=do_signup)

    # Login Command
    login_parser = subparsers.add_parser("login", help="Log in and retrieve access token")
    login_parser.add_argument("--email", required=True, help="Registered email address")
    login_parser.add_argument("--password", required=True, help="Password")
    login_parser.add_argument("--remember-me", action="store_true", help="Obtain a long-lived session token")
    login_parser.set_defaults(func=do_login)

    # Logout Command
    logout_parser = subparsers.add_parser("logout", help="Clear saved credentials")
    logout_parser.set_defaults(func=do_logout)

    # List Command
    list_parser = subparsers.add_parser("list", help="List tasks with options")
    list_parser.add_argument("--priority", choices=["low", "medium", "high", "LOW", "MEDIUM", "HIGH"], help="Filter by priority")
    list_parser.add_argument("--completed", help="Filter by completion status (true/false)")
    list_parser.add_argument("--search", help="Search in task title and description")
    list_parser.add_argument("--sort", choices=["asc", "desc"], default="desc", help="Sort order of creation date (default: desc)")
    list_parser.add_argument("--page", type=int, default=1, help="Page number")
    list_parser.add_argument("--limit", type=int, default=10, help="Max results per page")
    list_parser.set_defaults(func=do_list)

    # Create Command
    create_parser = subparsers.add_parser("create", help="Create a new task")
    create_parser.add_argument("--title", required=True, help="Task title")
    create_parser.add_argument("--description", help="Task description details")
    create_parser.add_argument("--priority", choices=["low", "medium", "high", "LOW", "MEDIUM", "HIGH"], default="MEDIUM", help="Priority (default: MEDIUM)")
    create_parser.add_argument("--due-date", help="Due date (YYYY-MM-DD or ISO-8601 string)")
    create_parser.set_defaults(func=do_create)

    # Get Command
    get_parser = subparsers.add_parser("get", help="Retrieve details of a specific task")
    get_parser.add_argument("id", help="UUID of the task")
    get_parser.set_defaults(func=do_get)

    # Update Command
    update_parser = subparsers.add_parser("update", help="Update fields of a task")
    update_parser.add_argument("id", help="UUID of the task")
    update_parser.add_argument("--title", help="New title")
    update_parser.add_argument("--description", help="New description")
    update_parser.add_argument("--priority", choices=["low", "medium", "high", "LOW", "MEDIUM", "HIGH"], help="New priority level")
    update_parser.add_argument("--completed", choices=["true", "false"], help="Update completion status")
    update_parser.add_argument("--due-date", help="New due date (YYYY-MM-DD/ISO-8601), empty string to clear")
    update_parser.set_defaults(func=do_update)

    # Delete Command
    delete_parser = subparsers.add_parser("delete", help="Permanently delete a task")
    delete_parser.add_argument("id", help="UUID of the task")
    delete_parser.set_defaults(func=do_delete)

    # Toggle Complete Command
    toggle_parser = subparsers.add_parser("toggle", help="Toggle complete/incomplete status of a task")
    toggle_parser.add_argument("id", help="UUID of the task")
    toggle_parser.set_defaults(func=do_toggle)

    # Priority Command
    priority_parser = subparsers.add_parser("priority", help="Set a specific task priority level")
    priority_parser.add_argument("id", help="UUID of the task")
    priority_parser.add_argument("level", choices=["low", "medium", "high", "LOW", "MEDIUM", "HIGH"], help="New priority level")
    priority_parser.set_defaults(func=do_priority)

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(0)

    # Execute command
    args.func(args)


if __name__ == "__main__":
    main()
