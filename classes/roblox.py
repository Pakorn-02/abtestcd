from .session import Session
import json

class Roblox:
    WARNING_PREFIX = "_|WARNING:-DO-NOT-SHARE-THIS.--Sharing-this-will-allow-someone-to-log-in-as-you-and-to-steal-your-ROBUX-and-items.|_"

    @staticmethod
    def normalize_roblosecurity(cookie):
        if not cookie:
            return ""
        idx = cookie.rfind("|_")
        token = cookie if idx == -1 else cookie[idx + 2:]
        return f"{Roblox.WARNING_PREFIX}{token}"

    @staticmethod
    async def continue_challenge(roblosecurity, challenge_id, captcha_id, token):
        url = "https://apis.roblox.com/challenge/v1/continue"
        challenge_metadata = json.dumps({
            "unifiedCaptchaId": captcha_id,
            "captchaToken":     token,
            "actionType":       "Generic",
        })
        body = json.dumps({
            "challengeId":       challenge_id,
            "challengeType":     "captcha",
            "challengeMetadata": challenge_metadata,
        })
        base_headers = {
            "accept":       "application/json, text/plain, */*",
            "content-type": "application/json",
            "user-agent":   "Roblox/WinInet",
            "origin":       "https://www.roblox.com",
            "referer":      "https://www.roblox.com/",
            "cookie":       f".ROBLOSECURITY={roblosecurity}",
        }

        with Session() as s:
            resp = await s.request_async("POST", url, data=body, headers=base_headers)

            if resp["status"] == 403 and resp["headers"].get("x-csrf-token"):
                csrf = resp["headers"]["x-csrf-token"]
                print(f"[continue] 403 with CSRF, retrying")
                resp = await s.request_async(
                    "POST", url,
                    data=body,
                    headers={**base_headers, "x-csrf-token": csrf},
                )
                print(f"[continue] retry status={resp['status']}")

            if resp["status"] != 200:
                raise RuntimeError(f"continue rejected ({resp['status']}): {(resp['text'] or '')[:200]}")
            return resp["data"]
