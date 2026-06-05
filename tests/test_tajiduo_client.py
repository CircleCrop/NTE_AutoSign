import unittest

from nte_autosign.client import TajiduoClient, TajiduoError
from nte_autosign.env_config import TajiduoConfig


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self.payload = payload
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self):
        return self.payload


class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def request(self, **kwargs):
        self.calls.append(kwargs)
        return self.responses.pop(0)


def config():
    return TajiduoConfig(
        access_token="access-token",
        refresh_token="refresh-token",
        game_id="1289",
        role_id="214",
    )


def config_with_password():
    base = config()
    return TajiduoConfig(
        access_token=base.access_token,
        refresh_token=base.refresh_token,
        game_id=base.game_id,
        role_id=base.role_id,
        username="alice",
        password="secret",
        device_id="device-1",
    )


def password_only_config():
    return TajiduoConfig(
        username="alice",
        password="secret",
        device_id="device-1",
    )


def secure_form_config():
    return TajiduoConfig(
        game_id="1289",
        role_id="654",
        secure_login_form="appId=10551&username=encrypted-user&password=encrypted-password&sign=signed&t=1770000000000",
    )


class TajiduoClientTests(unittest.TestCase):
    def test_signs_when_today_not_signed(self):
        session = FakeSession(
            [
                FakeResponse({"code": 0, "ok": True, "data": {"todaySign": False}}),
                FakeResponse({"code": 0, "ok": True, "msg": "ok"}),
                FakeResponse({"code": 0, "ok": True, "data": {"todaySign": True}}),
            ]
        )
        client = TajiduoClient(config(), session=session)

        result = client.sign()

        self.assertEqual(result.message, "签到成功")
        self.assertEqual([call["url"] for call in session.calls], [client.STATE_URL, client.SIGN_URL, client.STATE_URL])
        self.assertEqual(session.calls[1]["data"], {"gameId": "1289", "roleId": "214"})

    def test_already_signed_is_success_without_sign_post(self):
        session = FakeSession([FakeResponse({"code": 0, "ok": True, "data": {"todaySign": True}})])
        client = TajiduoClient(config(), session=session)

        result = client.sign()

        self.assertEqual(result.message, "今日已签到")
        self.assertEqual(len(session.calls), 1)

    def test_string_false_today_sign_is_not_treated_as_signed(self):
        session = FakeSession(
            [
                FakeResponse({"code": 0, "ok": True, "data": {"todaySign": "false"}}),
                FakeResponse({"code": 0, "ok": True, "msg": "ok"}),
                FakeResponse({"code": 0, "ok": True, "data": {"todaySign": "true"}}),
            ]
        )
        client = TajiduoClient(config(), session=session)

        result = client.sign()

        self.assertEqual(result.message, "签到成功")
        self.assertEqual([call["url"] for call in session.calls], [client.STATE_URL, client.SIGN_URL, client.STATE_URL])

    def test_refreshes_token_after_401_and_retries(self):
        saved = []
        session = FakeSession(
            [
                FakeResponse({"code": 401, "ok": False, "msg": "expired"}, status_code=401),
                FakeResponse({"code": 0, "ok": True, "data": {"accessToken": "new-access", "refreshToken": "new-refresh"}}),
                FakeResponse({"code": 0, "ok": True, "data": {"todaySign": True}}),
            ]
        )
        client = TajiduoClient(config(), session=session, save_config=saved.append)

        result = client.sign()

        self.assertEqual(result.message, "今日已签到")
        self.assertEqual(client.config.access_token, "new-access")
        self.assertEqual(saved[-1].refresh_token, "new-refresh")
        self.assertEqual([call["url"] for call in session.calls], [client.STATE_URL, client.REFRESH_URL, client.STATE_URL])

    def test_refreshes_token_after_402_and_retries(self):
        saved = []
        session = FakeSession(
            [
                FakeResponse({}, status_code=402),
                FakeResponse({"code": 0, "ok": True, "data": {"accessToken": "new-access", "refreshToken": "new-refresh"}}),
                FakeResponse({"code": 0, "ok": True, "data": {"todaySign": True}}),
            ]
        )
        client = TajiduoClient(config(), session=session, save_config=saved.append)

        result = client.sign()

        self.assertEqual(result.message, "今日已签到")
        self.assertEqual(saved[-1].access_token, "new-access")
        self.assertEqual([call["url"] for call in session.calls], [client.STATE_URL, client.REFRESH_URL, client.STATE_URL])

    def test_non_success_sign_raises_clear_error(self):
        session = FakeSession(
            [
                FakeResponse({"code": 0, "ok": True, "data": {"todaySign": False}}),
                FakeResponse({"code": 1001, "ok": False, "msg": "签到失败"}),
            ]
        )
        client = TajiduoClient(config(), session=session)

        with self.assertRaisesRegex(TajiduoError, "签到失败"):
            client.sign()

    def test_refresh_failure_falls_back_to_password_login(self):
        saved = []
        session = FakeSession(
            [
                FakeResponse({"code": 401, "ok": False, "msg": "expired"}, status_code=401),
                FakeResponse({"code": 10005, "ok": False, "message": "refresh expired"}),
                FakeResponse({"code": 0, "message": "ok", "result": {"token": "laohu-token", "userId": 321}}),
                FakeResponse({"code": 0, "ok": True, "data": {"accessToken": "new-access", "refreshToken": "new-refresh"}}),
                FakeResponse({"code": 0, "ok": True, "data": {"todaySign": True}}),
            ]
        )
        client = TajiduoClient(config_with_password(), session=session, save_config=saved.append, now_ms=lambda: 1770000000000)

        result = client.sign()

        self.assertEqual(result.message, "今日已签到")
        self.assertEqual(client.config.access_token, "new-access")
        self.assertEqual(saved[-1].refresh_token, "new-refresh")
        self.assertEqual(
            [call["url"] for call in session.calls],
            [
                client.STATE_URL,
                client.REFRESH_URL,
                client.SECURE_LOGIN_URL,
                client.BBS_LOGIN_URL,
                client.STATE_URL,
            ],
        )
        secure_login = session.calls[2]["data"]
        self.assertEqual(secure_login["appId"], "10551")
        self.assertEqual(secure_login["deviceId"], "device-1")
        self.assertEqual(session.calls[3]["data"], {"appId": "10551", "token": "laohu-token", "userIdentity": "321"})

    def test_password_only_profile_logs_in_fetches_role_and_signs(self):
        saved = []
        session = FakeSession(
            [
                FakeResponse({"code": 0, "message": "ok", "result": {"token": "laohu-token"}}),
                FakeResponse({"code": 0, "ok": True, "data": {"accessToken": "new-access", "refreshToken": "new-refresh", "uid": 321}}),
                FakeResponse({"code": 0, "ok": True, "data": {"roleId": 654}}),
                FakeResponse({"code": 0, "ok": True, "data": {"todaySign": False}}),
                FakeResponse({"code": 0, "ok": True, "msg": "ok"}),
                FakeResponse({"code": 0, "ok": True, "data": {"todaySign": True}}),
            ]
        )
        client = TajiduoClient(password_only_config(), session=session, save_config=saved.append, now_ms=lambda: 1770000000000)

        result = client.sign()

        self.assertEqual(result.message, "签到成功")
        self.assertEqual(client.config.access_token, "new-access")
        self.assertEqual(client.config.game_id, "1289")
        self.assertEqual(client.config.role_id, "654")
        self.assertEqual(saved[-1].role_id, "654")
        self.assertEqual(
            [call["url"] for call in session.calls],
            [
                client.SECURE_LOGIN_URL,
                client.BBS_LOGIN_URL,
                client.ROLE_URL,
                client.STATE_URL,
                client.SIGN_URL,
                client.STATE_URL,
            ],
        )
        self.assertEqual(session.calls[2]["params"], {"gameId": "1289", "uid": "321"})
        self.assertEqual(session.calls[4]["data"], {"gameId": "1289", "roleId": "654"})

    def test_password_login_failure_explains_import_login_fallback(self):
        session = FakeSession([FakeResponse({"code": 1, "message": "用户名或密码错误"})])
        client = TajiduoClient(password_only_config(), session=session, now_ms=lambda: 1770000000000)

        with self.assertRaisesRegex(TajiduoError, "账号密码登录失败.*用户名或密码错误"):
            client.sign()

    def test_secure_login_form_logs_in_without_plain_password(self):
        saved = []
        session = FakeSession(
            [
                FakeResponse({"code": 0, "message": "ok", "result": {"token": "laohu-token", "userId": 166970629}}),
                FakeResponse({"code": 0, "ok": True, "data": {"accessToken": "new-access", "refreshToken": "new-refresh"}}),
                FakeResponse({"code": 0, "ok": True, "data": {"todaySign": False}}),
                FakeResponse({"code": 0, "ok": True, "msg": "ok"}),
                FakeResponse({"code": 0, "ok": True, "data": {"todaySign": True}}),
            ]
        )
        client = TajiduoClient(secure_form_config(), session=session, save_config=saved.append)

        result = client.sign()

        self.assertEqual(result.message, "签到成功")
        self.assertEqual(
            [call["url"] for call in session.calls],
            [
                client.SECURE_LOGIN_URL,
                client.BBS_LOGIN_URL,
                client.STATE_URL,
                client.SIGN_URL,
                client.STATE_URL,
            ],
        )
        self.assertEqual(session.calls[0]["data"]["appId"], "10551")
        self.assertEqual(session.calls[1]["data"], {"appId": "10551", "token": "laohu-token", "userIdentity": "166970629"})
        self.assertEqual(saved[-1].access_token, "new-access")

    def test_bbs_login_uses_dynamic_ds_for_secure_login_form(self):
        session = FakeSession(
            [
                FakeResponse({"code": 0, "message": "ok", "result": {"token": "laohu-token", "userId": 166970629}}),
                FakeResponse({"code": 0, "ok": True, "data": {"accessToken": "new-access", "refreshToken": "new-refresh"}}),
                FakeResponse({"code": 0, "ok": True, "data": {"todaySign": True}}),
            ]
        )
        config = TajiduoConfig(
            game_id="1289",
            role_id="654",
            secure_login_form=(
                "appId=10551&deviceId=ios-device-id&username=encrypted-user&password=encrypted-password"
                "&sign=signed&t=1770000000000"
            ),
        )
        client = TajiduoClient(
            config,
            session=session,
            now_ms=lambda: 1770000000123,
            random_text=lambda length: "AbCd1234",
        )

        client.sign()

        headers = session.calls[1]["headers"]
        self.assertEqual(headers["appversion"], "1.2.4")
        self.assertEqual(headers["platform"], "ios")
        self.assertEqual(headers["deviceid"], "ios-device-id")
        self.assertEqual(headers["ds"], "1770000000,AbCd1234,075ed8cda8835e64bc513485e7f20b27")
