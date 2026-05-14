from curl_cffi import requests
from .config import Config
from .session import ProxyPool
import json
import time
import asyncio


def _log(logger, message):
    if logger:
        logger.log(message)



def _post_json(url, payload, timeout_ms=15000):
    response = requests.post(
        url,
        json=payload,
        timeout=timeout_ms / 1000,
        impersonate="chrome120",
        headers={
            "accept": "application/json",
        },
    )

    text = response.text

    try:
        data = response.json()
    except Exception:
        data = None

    return {
        "status": response.status_code,
        "data": data,
        "text": text,
    }


async def _post_json_async(url, payload, timeout_ms=15000):
    return await asyncio.to_thread(
        _post_json,
        url,
        payload,
        timeout_ms,
    )


class Natrons:
    @staticmethod
    async def create_task(cookie):
        payload = {
            "api_key": Config.API_KEY,
            "type": Config.TASK_TYPE,
        }

        if Config.TASK_MODE:
            payload["mode"] = Config.TASK_MODE

        if cookie:
            payload["cookie"] = cookie

        proxy = Config.TASK_PROXY or ProxyPool.pick()

        # if proxy:
        #     payload["proxy"] = proxy

        response = await _post_json_async(
            f"{Config.API_BASE}/createTask",
            payload,
        )

        if response["status"] != 200:
            raise RuntimeError(
                f"createTask HTTP {response['status']}: "
                f"{(response['text'] or '')[:200]}"
            )

        data = response["data"]

        if not data or not data.get("task_id"):
            raise RuntimeError(
                f"createTask missing task_id: "
                f"{(response['text'] or '')[:200]}"
            )

        return data["task_id"]

    @staticmethod
    async def get_task(task_id):
        payload = {
            "api_key": Config.API_KEY,
            "task_id": task_id,
        }

        response = await _post_json_async(
            f"{Config.API_BASE}/getTask",
            payload,
        )

        if response["status"] != 200:
            raise RuntimeError(
                f"getTask HTTP {response['status']}: "
                f"{(response['text'] or '')[:200]}"
            )

        return response["data"]

    @staticmethod
    async def solve(cookie, logger=None):
        task_id = await Natrons.create_task(cookie)

        _log(logger, f"TASK CREATED : {task_id[:8]}")

        deadline = time.time() + Config.TASK_TIMEOUT_MS / 1000
        poll_count = 0

        while time.time() < deadline:
            await asyncio.sleep(Config.POLL_INTERVAL_MS / 1000)

            poll_count += 1

            try:
                result = await Natrons.get_task(task_id)
            except Exception as error:
                _log(logger, f"STATUS : ERROR | Task : {task_id[:8]} | Poll : {poll_count} | {error}")
                continue

            status = (result or {}).get("status")

            #_log(logger, f"STATUS : {(status or 'PENDING').upper()} | Task : {task_id[:8]} | Poll : {poll_count}")

            if not status or status == "pending":
                continue

            if status == "success":
                return {
                    "ok": True,
                    "token": result.get("token"),
                    "challenge_id": (
                        result.get("challengeId")
                        or result.get("challenge_id")
                    ),
                    "captcha_id": (
                        result.get("captchaId")
                        or result.get("captcha_id")
                    ),
                    "reason": result.get("reason"),
                    "task_id": task_id,
                }

            if status == "failed":
                _log(
                    logger,
                    f"STATUS : FAILED | Task : {task_id[:8]} | Response : {json.dumps(result)[:300]}",
                )

                return {
                    "ok": False,
                    "error": result.get("error", "failed"),
                    "task_id": task_id,
                }

            return {
                "ok": False,
                "error": f"unknown status: {status}",
                "task_id": task_id,
            }

        return {
            "ok": False,
            "error": "polling timeout",
            "task_id": task_id,
        }