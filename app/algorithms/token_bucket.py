from redis import Redis
import time

class TokenBucketLimiter():
    def __init__(self, redis: Redis, max_tokens: int, refill_rate: float):
        self.max_tokens = max_tokens
        self.refill_rate = refill_rate
        self.redis = redis
        LUA_SCRIPT = """
            local max_tokens = tonumber(ARGV[1])
            local refill_rate = tonumber(ARGV[2])
            local now = tonumber(ARGV[3])
            local tokens = redis.call('HGET', KEYS[1], 'tokens')
            if not tokens then
                tokens = max_tokens
            end
            local last_refill = redis.call('HGET', KEYS[1], 'last_refill')
            if not last_refill then
                last_refill = now
            end
            tokens = tonumber(tokens)
            last_refill = tonumber(last_refill)
            local elapsed = now - last_refill
            local add_tokens = refill_rate * elapsed
            if add_tokens + tokens > max_tokens then
                tokens = max_tokens
            else
                tokens = tokens + add_tokens
            end
            last_refill = now
            if tokens >= 1 then
                tokens = tokens - 1
                redis.call('HSET', KEYS[1], "tokens", tokens, "last_refill", last_refill)
                return {1, tokens, max_tokens, (1 - tokens) / refill_rate}
            else
                redis.call('HSET', KEYS[1], "tokens", tokens, "last_refill", last_refill)
                return {0, tokens, max_tokens, (1 - tokens) / refill_rate}
            end
        """
        self.script = self.redis.register_script(LUA_SCRIPT)


    def is_allowed(self, client_id: str):
        result = self.script(keys=[f"tb:{client_id}"], args=[self.max_tokens, self.refill_rate, time.time()])
        allowed = result[0] == 1
        return {
            "allowed": allowed,
            "remaining": int(result[1]),
            "limit": self.max_tokens,
            "retry_after": 0 if allowed else 1 / self.refill_rate
        }
