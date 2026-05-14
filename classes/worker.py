from .output import Output
from .config import Config
from .natrons import Natrons
from .roblox import Roblox
from .file_store import FileStore


def mask_cookie(cookie: str) -> str:
    tail = cookie.split("|_")[-1] if "|_" in cookie else cookie
    return f"...{tail[-20:]}"


class Worker:
    def __init__(self, worker_id, queue, stats):
        self.worker_id = worker_id
        self.queue = queue
        self.stats = stats
        self.output = Output("CAPTCHA", thread_id=worker_id)
        self.error_output = Output("ERROR", thread_id=worker_id)
        self.success_output = Output("SUCCESS", thread_id=worker_id)

    async def run(self):
        while self.queue:
            try:
                cookie = self.queue.pop(0)
            except IndexError:
                break

            if not cookie:
                break

            await self.process_cookie(cookie)

    async def process_cookie(self, cookie):
        self.output.log(
            f"STATUS : PROCESSING | Remaining : {len(self.queue)} | Cookie : {mask_cookie(cookie)}"
        )

        try:
            result = await Natrons.solve(cookie, logger=self.output)

            if self._is_solve_failed(result):
                await self._handle_solve_failed(cookie, result)
                return

            if self._is_no_challenge(result):
                self._mark_success(cookie, "silent pass, not captcha", result)
                return

            token = result.get("token") or ""
            challenge_id = result.get("challenge_id")
            captcha_id = result.get("captcha_id")

            if self._has_no_challenge_fields(token, challenge_id, captcha_id):
                self._mark_success(cookie, "silent pass, not captcha", result)
                return

            if self._has_missing_challenge_fields(token, challenge_id, captcha_id):
                self._log_missing_fields(token, challenge_id, captcha_id)
                self._mark_failed(cookie)
                return

            try:
                session_token = Roblox.normalize_roblosecurity(cookie)

                await Roblox.continue_challenge(
                    session_token,
                    challenge_id,
                    captcha_id,
                    token
                )

            except Exception as error:
                self.error_output.log(f"STATUS : CONTINUE FAILED | {error}")
                self._mark_failed(cookie)
                return

            self._mark_success(cookie, "solved", result)

        except Exception as error:
            self.error_output.log(f"STATUS : EXCEPTION | Cookie : {mask_cookie(cookie)} | {error}")
            self._mark_failed(cookie)

    def _is_solve_failed(self, result):
        return not result or not result.get("ok")

    async def _handle_solve_failed(self, cookie, result):
        reason = (result or {}).get("error", "unknown")

        if "no challenge" in reason.lower():
            self._mark_success(cookie, "silent pass, not captcha", result)
            return

        self.error_output.log(f"STATUS : FAILED | Reason : {reason}")
        self._mark_failed(cookie)

    def _is_no_challenge(self, result):
        return result.get("reason") == "no_challenge"

    def _has_no_challenge_fields(self, token, challenge_id, captcha_id):
        return not token and not challenge_id and not captcha_id

    def _has_missing_challenge_fields(self, token, challenge_id, captcha_id):
        return not token or not challenge_id or not captcha_id

    def _log_missing_fields(self, token, challenge_id, captcha_id):
        self.error_output.log(
            f"STATUS : FAILED | Missing fields | "
            f"token={bool(token)} challenge_id={bool(challenge_id)} captcha_id={bool(captcha_id)}"
        )

    def _get_short_task_id(self, result):
        return (result.get("task_id") or "")[:8]

    def _mark_success(self, cookie, label, result):
        FileStore.append_line(Config.SUCCESS_FILE, cookie)
        FileStore.remove_cookie(cookie)
        self.stats["success"] += 1
        self.success_output.log(
            f"SUCCESS {label.upper()} | Task : {self._get_short_task_id(result)} | Total : {self.stats['success']}"
        )

    def _mark_failed(self, cookie):
        FileStore.append_line(Config.FAILED_FILE, cookie)
        FileStore.remove_cookie(cookie)
        self.stats["failed"] += 1
        self.error_output.log(f"WRITE : FAILED_FILE | Total Failed : {self.stats['failed']}")
