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
                return 1
            else
                redis.call('HSET', KEYS[1], "tokens", tokens, "last_refill", last_refill)
                return 0
            end
        """
        self.script = self.redis.register_script(LUA_SCRIPT)


    def is_allowed(self, client_id: int):

        result = self.script(keys=[f"tb:{client_id}"], args=[self.max_tokens, self.refill_rate, time.time()])
        return result == 1

    # def is_allowed(self, client_id: int):
    # tokens, last_refill = self.redis.hmget(f"tb:{client_id}", "tokens", "last_refill")
    # if not tokens:
    #     tokens = self.max_tokens
    # if not last_refill:
    #     last_refill = time.time()
    # tokens = float(tokens)
    # last_refill = float(last_refill)
    # # Calculate how much time has passed since last_refill
    # elapsed = time.time() - last_refill 
    # # Based on the refill rate, calculate how many new tokens to add
    # add_tokens = self.refill_rate * elapsed
    # # Add those tokens but cap at the max bucket size (tokens don't overflow)
    # if add_tokens + tokens > self.max_tokens:
    #     tokens = self.max_tokens
    # else:
    #     tokens += add_tokens
    # # Update last_refill to now
    # last_refill = time.time()
    # if tokens >= 1:
    #     tokens -= 1
    #     self.redis.hset(f"tb:{client_id}", mapping={"tokens": tokens, "last_refill": last_refill})
    #     return True
    # # If there's at least 1 token, subtract 1 and allow the request
    # # If there are 0 tokens, reject
    # else:
    #     self.redis.hset(f"tb:{client_id}", mapping={"tokens": tokens, "last_refill": last_refill})
    #     return False
