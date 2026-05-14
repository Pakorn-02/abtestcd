import asyncio
import random
import threading
from pathlib import Path
from curl_cffi import requests
from .output import Output
ROOT = Path(__file__).parent.parent
PROXY_FILE = ROOT / "input" / "proxy.txt"


class ProxyPool:
    _lock = threading.Lock()
    _proxies = None
    _mtime = 0

    @classmethod
    def _load(cls):
        with cls._lock:
            if not PROXY_FILE.exists():
                cls._proxies = []
                return
            try:
                mtime = PROXY_FILE.stat().st_mtime
                if cls._proxies is not None and mtime == cls._mtime:
                    return
                raw = PROXY_FILE.read_text(encoding="utf-8")
                lines = [l.strip() for l in raw.replace("\r\n", "\n").split("\n") if l.strip()]
                cls._proxies = [cls._normalize(l) for l in lines if cls._normalize(l)]
                cls._mtime = mtime
            except Exception as e:
                Output("ERROR").log(f"proxy load failed: {e}")
                cls._proxies = []

    @staticmethod
    def _normalize(line):
        if not line:
            return None
        if "://" in line:
            return line
        parts = line.split(":")
        if len(parts) == 2:
            return f"http://{parts[0]}:{parts[1]}"
        if len(parts) == 4:
            host, port, user, pw = parts
            return f"http://{user}:{pw}@{host}:{port}"
        return f"http://{line}"

    @classmethod
    def pick(cls):
        cls._load()
        if not cls._proxies:
            return None
        return random.choice(cls._proxies)

    @classmethod
    def count(cls):
        cls._load()
        return len(cls._proxies or [])


class Session:
    def __init__(self, proxy=None, impersonate="chrome120"):
        self.proxy = proxy if proxy is not None else ProxyPool.pick()
        self.impersonate = impersonate
        self._session = requests.Session(impersonate=impersonate)
        #if self.proxy:
        #    self._session.proxies = {"http": self.proxy, "https": self.proxy}

    def close(self):
        try:
            self._session.close()
        except Exception:
            pass

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()

    def request(self, method, url, **kwargs):
        timeout_ms = kwargs.pop("timeout_ms", 15000)
        try:
            r = self._session.request(
                method,
                url,
                timeout=timeout_ms / 1000,
                **kwargs,
            )
            text = r.text
            try:
                data = r.json()
            except Exception:
                data = None
            return {
                "status": r.status_code,
                "headers": dict(r.headers),
                "data": data,
                "text": text,
                "proxy": self.proxy,
            }
        except Exception as e:
            raise RuntimeError(f"request failed (proxy={self.proxy}): {e}")

    def get(self, url, **kwargs):
        return self.request("GET", url, **kwargs)

    def post(self, url, **kwargs):
        return self.request("POST", url, **kwargs)

    def post_json(self, url, payload, timeout_ms=15000):
        return self.request(
            "POST", url,
            json=payload,
            headers={"accept": "application/json"},
            timeout_ms=timeout_ms,
        )

    async def request_async(self, method, url, **kwargs):
        return await asyncio.to_thread(lambda: self.request(method, url, **kwargs))

    async def post_json_async(self, url, payload, timeout_ms=15000):
        return await asyncio.to_thread(self.post_json, url, payload, timeout_ms)


def session(proxy=None, impersonate="chrome120"):
    return Session(proxy=proxy, impersonate=impersonate)