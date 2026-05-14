import threading
from .config import Config
from .output import Output


class FileStore:
    _lock = threading.Lock()

    @classmethod
    def ensure_parent(cls, file_path):
        file_path.parent.mkdir(parents=True, exist_ok=True)

    @classmethod
    def append_line(cls, file_path, line):
        with cls._lock:
            try:
                cls.ensure_parent(file_path)
                with open(file_path, "a", encoding="utf-8") as file:
                    file.write(line + "\n")
            except Exception as error:
                Output("ERROR").log(f"append failed: {file_path} | {error}")

    @classmethod
    def remove_cookie(cls, target_cookie):
        with cls._lock:
            try:
                cls.ensure_parent(Config.COOKIE_FILE)

                if not Config.COOKIE_FILE.exists():
                    return

                raw = Config.COOKIE_FILE.read_text(encoding="utf-8")
                lines = raw.replace("\r\n", "\n").split("\n")

                remaining = [
                    line for line in lines
                    if line.strip() and line.strip() != target_cookie.strip()
                ]

                content = "\n".join(remaining) + ("\n" if remaining else "")
                Config.COOKIE_FILE.write_text(content, encoding="utf-8")

            except Exception as error:
                Output("ERROR").log(f"remove cookie failed: {error}")

    @classmethod
    def load_cookies(cls):
        try:
            cls.ensure_parent(Config.COOKIE_FILE)

            if not Config.COOKIE_FILE.exists():
                Output("ERROR").log(f"cookie file not found: {Config.COOKIE_FILE}")
                return []

            raw = Config.COOKIE_FILE.read_text(encoding="utf-8")

            return [
                line.strip()
                for line in raw.replace("\r\n", "\n").split("\n")
                if line.strip()
            ]

        except Exception as error:
            Output("ERROR").log(f"read cookies failed: {error}")
            return []
