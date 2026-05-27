import time
from redis import Redis

# A FixedWindowLimiter class
class FixedWindowLimiter():
    def __init__(self, redis: Redis, max_requests: int, window_size: int):
        self.redis = redis
        self.max_requests = max_requests
        self.window_size = window_size
    
# One method: is_allowed(client_id) — uses INCR and EXPIRE to track the count in Redis, returns whether the request is allowed or not
    def is_allowed(self, client_id: int):
        window = int(time.time() // self.window_size)
        key = f"fw:{client_id}:{window}"

        count = self.redis.incr(key)

        if count > self.max_requests:
            return False
        if count == 1:
            self.redis.expire(key, self.window_size)
        return True 
