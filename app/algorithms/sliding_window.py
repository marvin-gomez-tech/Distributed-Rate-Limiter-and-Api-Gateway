from redis import Redis
import time
from uuid import uuid4

# A SlidingWindowLimiter class
class SlidingWindowLimiter():
    def __init__(self, r: Redis, max_requests: int, window_size: int):
        self.r = r
        self.max_requests = max_requests
        self.window_size = window_size
    
    def is_allowed(self, client_id: int):
        key = f"sw:{client_id}"
        now = time.time()
        window_start = now - self.window_size

        pipe = self.r.pipeline()
        pipe.zremrangebyscore(key, 0, window_start)
        pipe.zcard(key)
        pipe.expire(key, self.window_size)
        results = pipe.execute()
        count = results[1]

        if count >= self.max_requests:
            return False
        self.r.zadd(key, {str(uuid4()): now})

        return True


