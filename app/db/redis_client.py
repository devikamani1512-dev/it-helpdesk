import os, json, redis
from dotenv import load_dotenv

load_dotenv()
r = redis.from_url(os.getenv("REDIS_URL"), decode_responses=True)

def add_message(session_id: str, role: str, text: str):
    r.rpush(f"chat:{session_id}", json.dumps({"role": role, "text": text}))
    r.expire(f"chat:{session_id}", 3600)   # 1 hour kazhichu auto delete

def get_history(session_id: str):
    return [json.loads(m) for m in r.lrange(f"chat:{session_id}", 0, -1)]