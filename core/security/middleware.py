import time
import logging
from collections import defaultdict
from typing import Dict, Tuple
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response, JSONResponse

logger = logging.getLogger("OmniAgent.Security.Middleware")

MAX_BODY_SIZE_BYTES = 50 * 1024 * 1024  # 50 MB

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Applies production-grade security headers to all outgoing HTTP responses.
    """
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Content-Security-Policy"] = "default-src 'self'"
        return response

class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    In-memory rate limiter per IP address using a 60-second sliding window.
    - Standard API: 120 req/min
    - Auth endpoints (/api/auth/login): 15 req/min
    """
    def __init__(self, app, general_limit: int = 120, auth_limit: int = 15):
        super().__init__(app)
        self.general_limit = general_limit
        self.auth_limit = auth_limit
        # Storage: ip -> list of request timestamps
        self.requests: Dict[str, list] = defaultdict(list)

    async def dispatch(self, request: Request, call_next):
        client_ip = request.client.host if request.client else "127.0.0.1"
        now = time.time()
        window_start = now - 60.0

        path = request.url.path
        is_auth = path.startswith("/api/auth/login")
        limit = self.auth_limit if is_auth else self.general_limit

        # Skip rate limiting for static assets and health checks
        if client_ip in ("testclient", "testserver") or path.startswith("/static") or path == "/api/health" or path == "/favicon.ico":
            return await call_next(request)

        # Clean timestamps older than window
        timestamps = [ts for ts in self.requests[client_ip] if ts > window_start]
        self.requests[client_ip] = timestamps

        if len(timestamps) >= limit:
            logger.warning(f"Rate limit exceeded for IP {client_ip} on path {path} ({len(timestamps)} reqs in 60s)")
            return JSONResponse(
                status_code=429,
                content={
                    "success": False,
                    "detail": "Rate limit exceeded. Too many requests, please retry later.",
                    "retry_after_seconds": 60
                },
                headers={"Retry-After": "60"}
            )

        self.requests[client_ip].append(now)

        # Body size enforcement
        content_length = request.headers.get("content-length")
        if content_length and int(content_length) > MAX_BODY_SIZE_BYTES:
            return JSONResponse(
                status_code=413,
                content={
                    "success": False,
                    "detail": f"Payload too large. Max request body is {MAX_BODY_SIZE_BYTES // (1024*1024)}MB."
                }
            )

        return await call_next(request)
