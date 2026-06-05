from __future__ import annotations

import hashlib
import random
import string
import time
from dataclasses import dataclass
from typing import Callable
from urllib.parse import parse_qsl

import requests

from .env_config import TajiduoConfig
from .ios_auth import IOS_APP_ID, build_ios_secure_login_params

WEB_USER_AGENT = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148"
APP_USER_AGENT = "okhttp/4.12.0"
BBS_APP_VERSION = "1.2.4"
BBS_DS_SALT = "pUds3dfMkl"
BBS_RANDOM_ALPHABET = string.ascii_letters + string.digits
DEFAULT_USER_IDENTITY = "HT"


class TajiduoError(RuntimeError):
    """Raised when Tajiduo sign-in cannot complete."""


class _AuthExpired(TajiduoError):
    pass


@dataclass(frozen=True)
class SignResult:
    message: str
    already_signed: bool


class TajiduoClient:
    BASE_URL = "https://bbs-api.tajiduo.com"
    STATE_URL = f"{BASE_URL}/apihub/awapi/signin/state"
    SIGN_URL = f"{BASE_URL}/apihub/awapi/sign"
    REFRESH_URL = f"{BASE_URL}/usercenter/api/refreshToken"
    BBS_LOGIN_URL = f"{BASE_URL}/usercenter/api/login"
    ROLE_URL = f"{BASE_URL}/apihub/api/getGameBindRole"
    SECURE_LOGIN_URL = "https://user.laohu.com/openApi/secureLogin"

    def __init__(
        self,
        config: TajiduoConfig,
        *,
        session: requests.Session | None = None,
        timeout: float = 20,
        save_config: Callable[[TajiduoConfig], object] | None = None,
        now_ms: Callable[[], int] | None = None,
        random_text: Callable[[int], str] | None = None,
    ):
        self.config = config
        self.session = session or requests.Session()
        self.timeout = timeout
        self.save_config = save_config
        self.now_ms = now_ms or (lambda: int(time.time() * 1000))
        self.random_text = random_text or _random_text

    def sign(self) -> SignResult:
        if not self.config.access_token:
            self.password_login()
        try:
            return self._sign_once()
        except _AuthExpired:
            self.refresh_token()
            return self._sign_once()

    def refresh_token(self) -> None:
        if not self.config.refresh_token:
            self.password_login()
            return
        try:
            payload = self._request_json(
                "refresh",
                method="POST",
                url=self.REFRESH_URL,
                headers=self._refresh_headers(),
                data={},
                retry_auth=False,
            )
            _raise_api_failure("refresh", payload)
        except TajiduoError:
            if not self._can_password_login():
                raise
            # Refresh tokens can expire independently; password login gets a fresh BBS token pair.
            self.password_login()
            return
        data = payload.get("data")
        if not isinstance(data, dict) or not data.get("accessToken") or not data.get("refreshToken"):
            if not self._can_password_login():
                raise TajiduoError("刷新 token 失败：接口未返回新的 token，请重新抓取已登录 HAR")
            # Some refresh failures still return HTTP 200, so retry through the full login path.
            self.password_login()
            return
        self.config = self.config.with_tokens(access_token=str(data["accessToken"]), refresh_token=str(data["refreshToken"]))
        if self.save_config:
            self.save_config(self.config)

    def password_login(self) -> None:
        login_form = self._secure_login_form()
        app_id = login_form.get("appId") or IOS_APP_ID

        secure_payload = self._request_json(
            "secureLogin",
            method="POST",
            url=self.SECURE_LOGIN_URL,
            headers=self._secure_login_headers(),
            data=login_form,
            retry_auth=False,
        )
        try:
            _raise_api_failure("secureLogin", secure_payload)
        except TajiduoError as exc:
            if self.config.secure_login_form:
                raise
            raise TajiduoError(f"账号密码登录失败：{exc}") from exc
        result = secure_payload.get("result")
        laohu_token = result.get("token") if isinstance(result, dict) else None
        if not laohu_token:
            raise TajiduoError("账号密码登录失败：secureLogin 未返回 token")
        user_identity = result.get("userId") if isinstance(result, dict) else None
        if not user_identity:
            user_identity = DEFAULT_USER_IDENTITY

        bbs_payload = self._request_json(
            "bbsLogin",
            method="POST",
            url=self.BBS_LOGIN_URL,
            headers=self._bbs_login_headers(app_id=str(app_id), login_form=login_form),
            data={"appId": str(app_id), "token": str(laohu_token), "userIdentity": str(user_identity)},
            retry_auth=False,
        )
        _raise_api_failure("bbsLogin", bbs_payload)
        data = bbs_payload.get("data")
        if not isinstance(data, dict) or not data.get("accessToken") or not data.get("refreshToken"):
            raise TajiduoError("账号密码登录失败：bbsLogin 未返回新的 token")
        self.config = self.config.with_tokens(access_token=str(data["accessToken"]), refresh_token=str(data["refreshToken"]))
        if not self.config.role_id:
            # Password-only profiles start without roleId; BBS uid resolves the bound game role.
            uid = data.get("uid")
            if not uid:
                raise TajiduoError("账号密码登录失败：bbsLogin 未返回 uid，无法查询角色")
            self.fetch_role(str(uid))
        if self.save_config:
            self.save_config(self.config)

    def fetch_role(self, uid: str) -> None:
        payload = self._request_json(
            "getGameBindRole",
            method="GET",
            url=self.ROLE_URL,
            headers=self._common_headers(),
            params={"gameId": self.config.game_id, "uid": uid},
            retry_auth=False,
        )
        _raise_api_failure("getGameBindRole", payload)
        data = payload.get("data")
        role_id = data.get("roleId") if isinstance(data, dict) else None
        if not role_id:
            raise TajiduoError("角色查询失败：getGameBindRole 未返回 roleId")
        self.config = self.config.with_role(role_id=str(role_id))

    def _sign_once(self) -> SignResult:
        state = self._state()
        if state:
            return SignResult(message="今日已签到", already_signed=True)
        if not self.config.role_id:
            raise TajiduoError("签到缺少 TAJIDUO_ROLE_ID；请使用账号密码配置自动查询角色，或从 HAR 导出 roleId")

        payload = self._request_json(
            "sign",
            method="POST",
            url=self.SIGN_URL,
            headers=self._common_headers(content_type=True),
            data={"gameId": self.config.game_id, "roleId": self.config.role_id},
        )
        _raise_api_failure("sign", payload)

        if not self._state():
            raise TajiduoError("签到后复查仍显示未签到")
        return SignResult(message="签到成功", already_signed=False)

    def _state(self) -> bool:
        payload = self._request_json(
            "state",
            method="GET",
            url=self.STATE_URL,
            headers=self._common_headers(),
            params={"gameId": self.config.game_id},
        )
        _raise_api_failure("state", payload)
        data = payload.get("data")
        if not isinstance(data, dict) or "todaySign" not in data:
            raise TajiduoError("签到状态接口缺少 todaySign 字段")
        return _parse_bool(data["todaySign"])

    def _request_json(
        self,
        name: str,
        *,
        method: str,
        url: str,
        headers: dict[str, str],
        params: dict[str, str] | None = None,
        data: dict[str, str] | None = None,
        retry_auth: bool = True,
    ) -> dict:
        try:
            response = self.session.request(
                method=method,
                url=url,
                headers=headers,
                params=params,
                data=data,
                timeout=self.timeout,
                allow_redirects=True,
            )
            if getattr(response, "status_code", None) in {401, 402} and retry_auth:
                raise _AuthExpired(f"{name} 接口返回 {response.status_code}")
            response.raise_for_status()
            payload = response.json()
        except _AuthExpired:
            raise
        except Exception as exc:
            raise TajiduoError(f"请求 {name} 失败：{exc}") from exc
        if not isinstance(payload, dict):
            raise TajiduoError(f"请求 {name} 返回的不是 JSON 对象")
        return payload

    def _common_headers(self, *, content_type: bool = False) -> dict[str, str]:
        headers = {
            "accept": "application/json, text/plain, */*",
            "accept-language": "zh-CN,zh-Hans;q=0.9",
            "authorization": self.config.access_token,
            "origin": "https://webstatic.tajiduo.com",
            "referer": "https://webstatic.tajiduo.com/",
            "user-agent": WEB_USER_AGENT,
        }
        if content_type:
            headers.setdefault("content-type", "application/x-www-form-urlencoded;charset=UTF-8")
        return headers

    def _refresh_headers(self) -> dict[str, str]:
        return {
            "authorization": self.config.refresh_token,
            "content-type": "application/json;charset=UTF-8",
            "user-agent": APP_USER_AGENT,
        }

    def _secure_login_headers(self) -> dict[str, str]:
        return {
            "content-type": "application/x-www-form-urlencoded;charset=UTF-8",
            "user-agent": APP_USER_AGENT,
        }

    def _bbs_login_headers(self, *, app_id: str, login_form: dict[str, str]) -> dict[str, str]:
        platform = "ios" if app_id == "10551" else "android"
        device_id = login_form.get("deviceId") or self._device_id()
        return {
            "content-type": "application/x-www-form-urlencoded;charset=UTF-8",
            "authorization": "",
            "appversion": BBS_APP_VERSION,
            "platform": platform,
            "deviceid": device_id,
            "user-agent": APP_USER_AGENT,
            # BBS login requires a per-request ds header derived from current seconds and random text.
            "ds": build_bbs_ds(timestamp_seconds=self.now_ms() // 1000, random_text=self.random_text(8)),
        }

    def _can_password_login(self) -> bool:
        return bool(self.config.secure_login_form or (self.config.username and self.config.password))

    def _secure_login_form(self) -> dict[str, str]:
        if self.config.secure_login_form:
            form = dict(parse_qsl(self.config.secure_login_form, keep_blank_values=True))
            if not form.get("appId") or not form.get("sign") or not form.get("t"):
                raise TajiduoError("TAJIDUO_SECURE_LOGIN_FORM 缺少 appId、sign 或 t")
            return form
        if not self.config.username or not self.config.password:
            raise TajiduoError("账号密码登录缺少 TAJIDUO_USERNAME/TAJIDUO_PASSWORD 或 TAJIDUO_SECURE_LOGIN_FORM")
        return build_ios_secure_login_params(
            username=self.config.username,
            password=self.config.password,
            device_id=self._device_id(),
            idfv=self._stable_uuid("idfv"),
            openudid=self._stable_uuid("openudid"),
            timestamp_ms=self.now_ms(),
        )

    def _device_id(self) -> str:
        if self.config.device_id:
            return self.config.device_id
        seed = self.config.username or "open-tajiduo"
        return hashlib.sha256(seed.encode("utf-8")).hexdigest()[:32].upper()

    def _stable_uuid(self, label: str) -> str:
        seed = f"{label}:{self.config.username or 'open-tajiduo'}"
        digest = hashlib.sha256(seed.encode("utf-8")).hexdigest().upper()
        return f"{digest[:8]}-{digest[8:12]}-{digest[12:16]}-{digest[16:20]}-{digest[20:32]}"


def _raise_api_failure(name: str, payload: dict) -> None:
    code = payload.get("code")
    ok = payload.get("ok")
    if code in (0, "0") or ok is True:
        return
    message = payload.get("msg") or payload.get("message") or payload.get("error") or code
    if str(code) == "401" or "登录" in str(message) or "token" in str(message).lower():
        raise _AuthExpired(f"{name} 接口返回登录态失效：{message}")
    raise TajiduoError(f"{name} 接口返回非成功状态：{message}")


def _parse_bool(value: object) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in {"true", "1", "yes"}:
            return True
        if lowered in {"false", "0", "no", ""}:
            return False
    return bool(value)


def build_bbs_ds(*, timestamp_seconds: int, random_text: str, app_version: str = BBS_APP_VERSION) -> str:
    digest = hashlib.md5(f"{timestamp_seconds}{random_text}{app_version}{BBS_DS_SALT}".encode("utf-8")).hexdigest()
    return f"{timestamp_seconds},{random_text},{digest}"


def _random_text(length: int) -> str:
    return "".join(random.choice(BBS_RANDOM_ALPHABET) for _ in range(length))
