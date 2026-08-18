import time
from collections import defaultdict
from fastapi import Request, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

from app.config.settings import app_settings


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    In-memory Rate Limiting Middleware using a simple client IP tracking sliding window.
    """

    def __init__(self, app):
        super().__init__(app)
        self.requests = defaultdict(list)

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        # Avoid rate limiting health check
        if request.url.path == "/health":
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        current_time = time.time()

        # Clean up timestamps older than the rate limit window
        window = getattr(app_settings, "RATE_LIMIT_WINDOW", 60)
        limit = getattr(app_settings, "RATE_LIMIT_LIMIT", 100)

        expiry_time = current_time - window
        self.requests[client_ip] = [
            t for t in self.requests[client_ip] if t > expiry_time
        ]

        if len(self.requests[client_ip]) >= limit:
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "success": False,
                    "message": "Too many requests. Please try again later.",
                },
            )

        self.requests[client_ip].append(current_time)
        return await call_next(request)
