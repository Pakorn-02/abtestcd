import sys
import json
from pathlib import Path
from .output import Output


ROOT = Path(__file__).parent.parent
CONFIG_FILE = ROOT / "input" / "config.json"


def _load():
    if not CONFIG_FILE.exists():
        Output("ERROR").log(f"ABORT — config.json not found at {CONFIG_FILE}")
        sys.exit(1)
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        Output("ERROR").log(f"ABORT — failed to read config.json: {e}")
        sys.exit(1)


_cfg = _load()


class Config:
    API_BASE  = _cfg.get("api_base", "https://natrons.pro")
    API_KEY   = _cfg.get("api_key", "")
    TASK_TYPE = _cfg.get("task_type", "funcaptcha")
    TASK_MODE = _cfg.get("task_mode", "joingame")
    TASK_PROXY = _cfg.get("task_proxy", "")
    POLL_INTERVAL_MS = int(_cfg.get("poll_interval_ms", 500))
    TASK_TIMEOUT_MS  = int(_cfg.get("task_timeout_ms", 180000))

    THREADS = int(_cfg.get("threads", 1))
    COOKIE_FILE  = ROOT / _cfg.get("cookie_file",  "cookies.txt")
    SUCCESS_FILE = ROOT / _cfg.get("success_file", "success.txt")
    FAILED_FILE  = ROOT / _cfg.get("failed_file",  "failed.txt")

    PLACE_ID = int(_cfg.get("place_id", 142823291))
