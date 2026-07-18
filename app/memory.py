import json
from typing import Dict, List

from .config import settings

MAX_HISTORY = 10

try:
    import redis as redis_lib
except ImportError:  # pragma: no cover
    redis_lib = None

_redis_client = None
if settings.redis_url and redis_lib is not None:
    _redis_client = redis_lib.from_url(settings.redis_url, decode_responses=True)

_local_store: Dict[str, List[Dict[str, str]]] = {}


def get_history(session_id: str) -> List[Dict[str, str]]:
    if _redis_client:
        raw = _redis_client.get(f"session:{session_id}")
        return json.loads(raw) if raw else []
    return _local_store.get(session_id, [])


def append_turn(session_id: str, role: str, content: str) -> None:
    history = get_history(session_id)
    history.append({"role": role, "content": content})
    history = history[-MAX_HISTORY:]
    if _redis_client:
        _redis_client.set(f"session:{session_id}", json.dumps(history), ex=60 * 60 * 6)
    else:
        _local_store[session_id] = history
