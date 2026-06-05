from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from app.algorithms.token_bucket import TokenBucketLimiter

class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, limiter: TokenBucketLimiter):
        super().__init__(app)
        self.limiter = limiter

    async def dispatch(self, request: Request, call_next):
        # This runs on EVERY request
        # Step 1: Get client IP
        client_ip = request.client.host
        # Step 2: Call self.limiter.is_allowed()
        result = self.limiter.is_allowed(client_ip)
        # Step 3: If not allowed, return JSONResponse with 429
        if not result["allowed"]:
            response = JSONResponse(status_code=429, content={"detail": "Rate limit exceeded"})
            response.headers["Retry-After"] = str(result["retry_after"])
            response.headers["X-RateLimit-Limit"] = str(result["limit"])
            response.headers["X-RateLimit-Remaining"] = str(result["remaining"])
            return response
        # Step 4: If allowed, let request continue with: response = await call_next(request)
        else:
            response = await call_next(request)
        # Step 5: Add rate limit headers to response
        response.headers["X-RateLimit-Limit"] = str(result["limit"])
        response.headers["X-RateLimit-Remaining"] = str(result["remaining"])
        return response