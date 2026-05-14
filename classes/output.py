from datetime import datetime
from pathlib import Path
import threading


class ANSI:
    reset = "\x1b[0m"
    bright = "\x1b[1m"
    white = "\x1b[97m"
    blue = "\x1b[34m"
    red = "\x1b[31m"
    green = "\x1b[32m"
    yellow = "\x1b[33m"
    magenta = "\x1b[35m"
    bright_magenta = "\x1b[95m"
    bright_yellow = "\x1b[93m"
    gray = "\x1b[90m"


COLOR_MAP = {
    "INFO":      (ANSI.white,          " ℹ️  "),
    "CAPTCHA":   (ANSI.blue,           " 🧩 "),
    "ERROR":     (ANSI.red,            " ❌ "),
    "SUCCESS":   (ANSI.green,          " ✅ "),
    "FAVOURITE": (ANSI.yellow,         " ⭐ "),
    "MAIL":      (ANSI.magenta,        " ✉️  "),
    "HUMANIZE":  (ANSI.yellow,         " 🤖 "),
    "GROUP":     (ANSI.bright_magenta, " 👥 "),
    "FOLLOW":    (ANSI.bright_yellow,  " ➕ "),
}


ROOT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT_DIR / "output"
LOG_FILE = OUTPUT_DIR / "logs.txt"

_output_lock = threading.Lock()


def _format_time():
    return datetime.now().strftime("%H:%M:%S")


def _strip_ansi(text: str) -> str:
    for code in vars(ANSI).values():
        if isinstance(code, str):
            text = text.replace(code, "")
    return text


class Output:
    def __init__(self, level="INFO", thread_id=None):
        self.level = level
        self.thread_id = thread_id
        self.color, self.icon = COLOR_MAP.get(level, (ANSI.white, "?"))

    def log(self, *args):
        time_text = _format_time()
        message = " ".join(str(arg) for arg in args)

        if self.thread_id is not None:
            message = f"THREAD {self.thread_id} | {message}"

        console_line = (
            f"{ANSI.gray}[{time_text}]{ANSI.reset} "
            f"({ANSI.bright}{self.color}{self.icon}{ANSI.reset}) "
            f"{ANSI.bright}{self.color}{message}{ANSI.reset}"
        )

        file_line = f"[{time_text}] ({self.icon.strip()}) {message}"

        with _output_lock:
            print(console_line)
            self._write_log(file_line)
            #self._write_thread_log(file_line)

    def _write_log(self, line: str):
        try:
            OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
            with LOG_FILE.open("a", encoding="utf-8") as file:
                file.write(_strip_ansi(line) + "\n")
        except Exception:
            pass

    def _write_thread_log(self, line: str):
        if self.thread_id is None:
            return

        try:
            OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
            #thread_file = OUTPUT_DIR / f"thread_{self.thread_id}.log"
            #with thread_file.open("a", encoding="utf-8") as file:
            #    file.write(_strip_ansi(line) + "\n")
        except Exception:
            pass
