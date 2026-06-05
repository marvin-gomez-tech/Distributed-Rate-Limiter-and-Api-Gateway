from fastapi import FastAPI
from app.middleware import RateLimitMiddleware
from app.algorithms.token_bucket import TokenBucketLimiter
from app.redis_client import redis_client

app = FastAPI()
limiter = TokenBucketLimiter(redis_client, max_tokens=10, refill_rate=2)
app.add_middleware(RateLimitMiddleware, limiter=limiter)

@app.get("/test")
def get_test():
    return {"message": "hello"}