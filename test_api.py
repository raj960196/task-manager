# Standard library imports
import os
import unittest
from datetime import datetime, timedelta

# Third-party imports
from fastapi.testclient import TestClient

# Configure test database before any engine initialization
from app.config.settings import app_settings
app_settings.DB_URL = "sqlite+aiosqlite:///test_tasks.db"

# Clear lru_cache for engine to ensure it picks up the new DB_URL
from app.config.db_connection import get_async_engine
get_async_engine.cache_clear()

from app.main import app


class TestTaskManagerAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Remove any existing test database to start fresh
        if os.path.exists("test_tasks.db"):
            try:
                os.remove("test_tasks.db")
            except PermissionError:
                pass
        # Using context manager 'with' triggers FastAPI's lifespan (creates tables)
        cls.client_ctx = TestClient(app)
        cls.client = cls.client_ctx.__enter__()

        # Register and login to set up auth token
        cls.setup_authenticated_user()

    @classmethod
    def tearDownClass(cls):
        cls.client_ctx.__exit__(None, None, None)
        # Remove the test database file
        if os.path.exists("test_tasks.db"):
            try:
                os.remove("test_tasks.db")
            except PermissionError:
                # SQLite might still have the file locked briefly
                pass

    @classmethod
    def setup_authenticated_user(cls):
        # Register user
        register_payload = {
            "name": "Test User",
            "email": "testuser@example.com",
            "password": "Password123!"
        }
        res_register = cls.client.post("/auth/register", json=register_payload)
        assert res_register.status_code == 201, f"Register failed: {res_register.text}"

        # Login user
        login_payload = {
            "email": "testuser@example.com",
            "password": "Password123!",
            "remember_me": False
        }
        res_login = cls.client.post("/auth/login", json=login_payload)
        assert res_login.status_code == 200, f"Login failed: {res_login.text}"
        
        token = res_login.json()["data"]["access_token"]
        cls.client.headers.update({"Authorization": f"Bearer {token}"})

    def test_01_create_task(self):
        # 1. Successful creation
        payload = {
            "title": "Test Task 1",
            "description": "This is a test task description",
            "priority": "HIGH",
            "due_date": (datetime.utcnow() + timedelta(days=2)).isoformat() + "Z"
        }
        res = self.client.post("/tasks", json=payload)
        self.assertEqual(res.status_code, 201)
        body = res.json()
        self.assertTrue(body["success"])
        self.assertEqual(body["data"]["title"], "Test Task 1")
        self.assertEqual(body["data"]["priority"], "HIGH")
        self.assertFalse(body["data"]["is_completed"])
        
        # Save ID for subsequent tests
        self.__class__.task_id = body["data"]["id"]

        # 2. Validation error - empty title
        payload_bad = {
            "title": "   ",
            "priority": "MEDIUM"
        }
        res_bad = self.client.post("/tasks", json=payload_bad)
        self.assertEqual(res_bad.status_code, 422)
        self.assertFalse(res_bad.json()["success"])

    def test_02_get_task_by_id(self):
        res = self.client.get(f"/tasks/{self.task_id}")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertTrue(body["success"])
        self.assertEqual(body["data"]["title"], "Test Task 1")

    def test_03_list_tasks(self):
        # Add another task first
        self.client.post("/tasks", json={"title": "Test Task 2", "priority": "LOW"})

        # Get all
        res = self.client.get("/tasks")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["count"], 2)
        self.assertEqual(len(body["data"]), 2)

        # Filter by priority
        res_filter = self.client.get("/tasks?priority=HIGH")
        self.assertEqual(res_filter.status_code, 200)
        self.assertEqual(res_filter.json()["count"], 1)
        self.assertEqual(res_filter.json()["data"][0]["title"], "Test Task 1")

        # Search filter
        res_search = self.client.get("/tasks?search=description")
        self.assertEqual(res_search.status_code, 200)
        self.assertEqual(res_search.json()["count"], 1)

    def test_04_update_task(self):
        payload = {
            "title": "Updated Test Task 1",
            "priority": "LOW"
        }
        res = self.client.patch(f"/tasks/{self.task_id}", json=payload)
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertTrue(body["success"])
        self.assertEqual(body["data"]["title"], "Updated Test Task 1")
        self.assertEqual(body["data"]["priority"], "LOW")

    def test_05_toggle_complete(self):
        # Toggle complete
        res = self.client.patch(f"/tasks/{self.task_id}", json={"is_completed": True})
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.json()["data"]["is_completed"])

        # Toggle incomplete
        res2 = self.client.patch(f"/tasks/{self.task_id}", json={"is_completed": False})
        self.assertEqual(res2.status_code, 200)
        self.assertFalse(res2.json()["data"]["is_completed"])

    def test_06_update_priority(self):
        res = self.client.patch(f"/tasks/{self.task_id}", json={"priority": "HIGH"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["data"]["priority"], "HIGH")

    def test_07_delete_task(self):
        res = self.client.delete(f"/tasks/{self.task_id}")
        self.assertEqual(res.status_code, 200)

        # Verify 404
        res_404 = self.client.get(f"/tasks/{self.task_id}")
        self.assertEqual(res_404.status_code, 404)

    def test_08_role_not_returned(self):
        # Check login user data does not contain role
        login_payload = {
            "email": "testuser@example.com",
            "password": "Password123!",
            "remember_me": False
        }
        res_login = self.client.post("/auth/login", json=login_payload)
        self.assertEqual(res_login.status_code, 200)
        user_data = res_login.json()["data"]["user"]
        self.assertNotIn("role", user_data)

    def test_09_due_date_validation(self):
        # Past due date should fail (HTTP 422)
        payload = {
            "title": "Past Task",
            "due_date": (datetime.utcnow() - timedelta(days=2)).isoformat() + "Z"
        }
        res = self.client.post("/tasks", json=payload)
        self.assertEqual(res.status_code, 422)
        self.assertIn("Due date must be in the future", res.json()["message"])

    def test_10_pagination_cap(self):
        # Page size limit > 50 should fail (HTTP 422)
        res = self.client.get("/tasks?limit=51")
        self.assertEqual(res.status_code, 422)
        self.assertIn("Limit", res.json()["message"])

    def test_11_rate_limiting(self):
        from app.config.settings import app_settings
        old_limit = app_settings.RATE_LIMIT_LIMIT
        app_settings.RATE_LIMIT_LIMIT = 5
        try:
            triggered = False
            for _ in range(10):
                res = self.client.get("/tasks")
                if res.status_code == 429:
                    triggered = True
                    break
            self.assertTrue(triggered, "Rate limiting did not trigger 429 status code")
        finally:
            app_settings.RATE_LIMIT_LIMIT = old_limit


if __name__ == "__main__":
    unittest.main()
