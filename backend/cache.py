import json
import logging
import redis
from config import Config

logger = logging.getLogger(__name__)

_redis_client = None

def get_redis_client():
    global _redis_client
    if _redis_client is None:
        try:
            if Config.REDIS_URL:
                _redis_client = redis.Redis.from_url(Config.REDIS_URL, decode_responses=True)
                _redis_client.ping()
        except Exception as e:
            logger.warning(f"Redis not available for caching: {e}")
            _redis_client = None
    return _redis_client

def get_cache(key):
    """Retrieve JSON-deserialized data from Redis cache."""
    try:
        r = get_redis_client()
        if r:
            val = r.get(key)
            if val:
                return json.loads(val)
    except Exception as e:
        logger.warning(f"Cache get failed for key {key}: {e}")
    return None

def set_cache(key, value, timeout=None):
    """Store serializable data in Redis cache with TTL."""
    try:
        r = get_redis_client()
        if r:
            timeout = timeout or Config.CACHE_DEFAULT_TIMEOUT
            r.setex(key, timeout, json.dumps(value))
            return True
    except Exception as e:
        logger.warning(f"Cache set failed for key {key}: {e}")
    return False

def delete_cache(*keys):
    """Delete one or more keys from Redis cache."""
    try:
        r = get_redis_client()
        if r and keys:
            r.delete(*keys)
            return True
    except Exception as e:
        logger.warning(f"Cache delete failed for keys {keys}: {e}")
    return False

def invalidate_exam_cache(exam_id=None):
    """Invalidate examination lists, details, schedules, and rubrics."""
    try:
        r = get_redis_client()
        if not r:
            return

        r.delete("cache:examinations:all")
        r.delete("cache:examinations:student_view")

        if exam_id:
            r.delete(f"cache:examinations:{exam_id}")
            r.delete(f"cache:schedules:{exam_id}")
            r.delete(f"cache:rubrics:{exam_id}")
        else:

            for key in r.scan_iter("cache:examinations:*"):
                r.delete(key)
            for key in r.scan_iter("cache:schedules:*"):
                r.delete(key)
            for key in r.scan_iter("cache:rubrics:*"):
                r.delete(key)
    except Exception as e:
        logger.warning(f"Cache invalidation failed: {e}")

def invalidate_schedule_cache(exam_id=None):
    """Invalidate slot schedule cache."""
    try:
        r = get_redis_client()
        if not r:
            return
        if exam_id:
            r.delete(f"cache:schedules:{exam_id}")
        else:
            for key in r.scan_iter("cache:schedules:*"):
                r.delete(key)
    except Exception as e:
        logger.warning(f"Schedule cache invalidation failed: {e}")

def invalidate_rubric_cache(exam_id=None):
    """Invalidate rubric cache."""
    try:
        r = get_redis_client()
        if not r:
            return
        if exam_id:
            r.delete(f"cache:rubrics:{exam_id}")
        else:
            for key in r.scan_iter("cache:rubrics:*"):
                r.delete(key)
    except Exception as e:
        logger.warning(f"Rubric cache invalidation failed: {e}")
