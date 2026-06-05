import json
import tempfile
import unittest
from pathlib import Path

from nte_autosign.har import extract_secure_login_form, load_har_capture


def make_entry(url, method="GET", headers=None, post_text=None, response=None, status=200):
    entry = {
        "request": {
            "method": method,
            "url": url,
            "headers": headers or [],
        },
        "response": {
            "status": status,
            "headers": [],
            "content": {
                "mimeType": "application/json",
                "text": json.dumps(response if response is not None else {"code": 0, "ok": True}, ensure_ascii=False),
            },
        },
    }
    if post_text is not None:
        entry["request"]["postData"] = {
            "mimeType": "application/x-www-form-urlencoded",
            "text": post_text,
        }
    return entry


class TajiduoHarTests(unittest.TestCase):
    def write_har(self, entries):
        handle = tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".har", delete=False)
        with handle:
            json.dump({"log": {"entries": entries}}, handle, ensure_ascii=False)
        self.addCleanup(lambda: Path(handle.name).unlink(missing_ok=True))
        return handle.name

    def test_loads_sign_templates_and_tokens(self):
        headers = [
            {"name": "authorization", "value": "access-token"},
            {"name": "user-agent", "value": "Tajiduo/1.0"},
            {"name": "origin", "value": "https://webstatic.tajiduo.com"},
            {"name": "referer", "value": "https://webstatic.tajiduo.com/"},
            {"name": "accept-language", "value": "zh"},
        ]
        headers_with_refresh_noise = headers + [
            {"name": "uid", "value": "user-1"},
            {"name": "deviceid", "value": "device-1"},
            {"name": "appversion", "value": "1.2.3"},
            {"name": "platform", "value": "ios"},
            {"name": "ds", "value": "signature"},
        ]
        path = self.write_har(
            [
                make_entry("https://bbs-api.tajiduo.com/apihub/awapi/signin/state?gameId=1289", headers=headers),
                make_entry("https://bbs-api.tajiduo.com/apihub/awapi/sign/rewards?gameId=1289&roleId=214", headers=headers),
                make_entry("https://bbs-api.tajiduo.com/apihub/awapi/sign", method="POST", headers=headers, post_text="gameId=1289&roleId=214"),
                make_entry(
                    "https://bbs-api.tajiduo.com/usercenter/api/refreshToken",
                    method="POST",
                    headers=headers_with_refresh_noise,
                    response={"code": 0, "ok": True, "data": {"accessToken": "new-access", "refreshToken": "new-refresh"}},
                ),
            ]
        )

        capture = load_har_capture(path)

        self.assertEqual(capture.game_id, "1289")
        self.assertEqual(capture.role_id, "214")
        self.assertEqual(capture.access_token, "access-token")
        self.assertEqual(capture.refresh_token, "new-refresh")
        self.assertEqual(capture.sign.form, {"gameId": "1289", "roleId": "214"})

    def test_missing_sign_endpoint_raises_clear_error(self):
        path = self.write_har(
            [
                make_entry("https://bbs-api.tajiduo.com/apihub/awapi/signin/state?gameId=1289"),
                make_entry("https://bbs-api.tajiduo.com/usercenter/api/refreshToken", method="POST"),
            ]
        )

        with self.assertRaisesRegex(ValueError, "sign"):
            load_har_capture(path)

    def test_extracts_secure_login_form(self):
        path = self.write_har(
            [
                make_entry(
                    "https://user.laohu.com/openApi/secureLogin",
                    method="POST",
                    post_text="appId=10551&deviceId=device-1&username=encrypted&password=encrypted&sign=signed&t=1770000000000",
                )
            ]
        )

        form = extract_secure_login_form(path)

        self.assertEqual(
            form,
            "appId=10551&deviceId=device-1&username=encrypted&password=encrypted&sign=signed&t=1770000000000",
        )

    def test_missing_secure_login_form_raises_clear_error(self):
        path = self.write_har([make_entry("https://bbs-api.tajiduo.com/apihub/awapi/signin/state?gameId=1289")])

        with self.assertRaisesRegex(ValueError, "secureLogin"):
            extract_secure_login_form(path)
