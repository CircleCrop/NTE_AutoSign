from __future__ import annotations

import base64
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlsplit, urlunsplit

from .env_config import TajiduoConfig


@dataclass(frozen=True)
class RequestTemplate:
    name: str
    method: str
    url: str
    headers: dict[str, str]
    query: dict[str, str]
    form: dict[str, str]


@dataclass(frozen=True)
class TajiduoHarCapture:
    state: RequestTemplate
    rewards: RequestTemplate
    sign: RequestTemplate
    refresh: RequestTemplate
    access_token: str
    refresh_token: str
    game_id: str
    role_id: str

    def to_config(self) -> TajiduoConfig:
        return TajiduoConfig(
            access_token=self.access_token,
            refresh_token=self.refresh_token,
            game_id=self.game_id,
            role_id=self.role_id,
        )


TARGETS = {
    "state": "/apihub/awapi/signin/state",
    "rewards": "/apihub/awapi/sign/rewards",
    "sign": "/apihub/awapi/sign",
    "refresh": "/usercenter/api/refreshToken",
}


def load_har_capture(path: str | Path) -> TajiduoHarCapture:
    with Path(path).open("r", encoding="utf-8") as handle:
        har = json.load(handle)

    found: dict[str, RequestTemplate] = {}
    refresh_payload: dict[str, Any] = {}
    for entry in har.get("log", {}).get("entries", []):
        request = entry.get("request") or {}
        split = urlsplit(request.get("url", ""))
        for name, target_path in TARGETS.items():
            if name not in found and split.path == target_path and request.get("method") != "OPTIONS":
                found[name] = _template_from_entry(name, entry)
                if name == "refresh":
                    refresh_payload = _response_json(entry)

    missing = [name for name in TARGETS if name not in found]
    if missing:
        raise ValueError(f"HAR 缺少必要塔吉多接口模板：{', '.join(missing)}")

    access_token = _authorization(found["sign"].headers) or _authorization(found["state"].headers)
    tokens = (refresh_payload.get("data") or {}) if isinstance(refresh_payload.get("data"), dict) else {}
    refresh_token = str(tokens.get("refreshToken") or "")
    if not access_token:
        raise ValueError("HAR 缺少 authorization token")
    if not refresh_token:
        raise ValueError("HAR 缺少 refreshToken 响应")

    game_id = found["sign"].form.get("gameId") or found["state"].query.get("gameId") or found["rewards"].query.get("gameId")
    role_id = found["sign"].form.get("roleId") or found["rewards"].query.get("roleId")
    if not game_id:
        raise ValueError("HAR 缺少 gameId")
    if not role_id:
        raise ValueError("HAR 缺少 roleId")

    return TajiduoHarCapture(
        state=found["state"],
        rewards=found["rewards"],
        sign=found["sign"],
        refresh=found["refresh"],
        access_token=access_token,
        refresh_token=refresh_token,
        game_id=game_id,
        role_id=role_id,
    )


def extract_secure_login_form(path: str | Path) -> str:
    with Path(path).open("r", encoding="utf-8") as handle:
        har = json.load(handle)

    for entry in har.get("log", {}).get("entries", []):
        request = entry.get("request") or {}
        split = urlsplit(request.get("url", ""))
        if split.netloc == "user.laohu.com" and split.path == "/openApi/secureLogin" and request.get("method") == "POST":
            form = (request.get("postData") or {}).get("text") or ""
            parsed = dict(parse_qsl(form, keep_blank_values=True))
            if not parsed.get("appId") or not parsed.get("sign") or not parsed.get("t"):
                raise ValueError("secureLogin 表单缺少 appId、sign 或 t")
            return form
    raise ValueError("HAR 缺少 secureLogin 登录请求")


def _template_from_entry(name: str, entry: dict[str, Any]) -> RequestTemplate:
    request = entry.get("request") or {}
    split = urlsplit(request.get("url", ""))
    url = urlunsplit((split.scheme, split.netloc, split.path, "", ""))
    post_data = request.get("postData") or {}
    return RequestTemplate(
        name=name,
        method=(request.get("method") or "GET").upper(),
        url=url,
        headers=_sanitize_headers(request.get("headers") or []),
        query=dict(parse_qsl(split.query, keep_blank_values=True)),
        form=_parse_post_data(post_data),
    )


def _sanitize_headers(headers: list[dict[str, str]]) -> dict[str, str]:
    sanitized: dict[str, str] = {}
    for header in headers:
        name = (header.get("name") or "").strip().lower()
        value = header.get("value")
        if not name or name.startswith(":") or value is None:
            continue
        sanitized[name] = value
    return sanitized


def _parse_post_data(post_data: dict[str, Any]) -> dict[str, str]:
    text = post_data.get("text")
    if not text:
        return {}
    pairs = parse_qsl(text, keep_blank_values=True)
    return dict(pairs)


def _response_json(entry: dict[str, Any]) -> dict[str, Any]:
    content = (entry.get("response") or {}).get("content") or {}
    text = content.get("text") or ""
    if not text:
        return {}
    if content.get("encoding") == "base64":
        text = base64.b64decode(text).decode("utf-8", errors="replace")
    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        return {}
    return payload if isinstance(payload, dict) else {}


def _authorization(headers: dict[str, str]) -> str:
    return str(headers.get("authorization") or "").strip()
