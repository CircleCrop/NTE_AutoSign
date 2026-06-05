from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

DEFAULT_GAME_ID = "1289"


@dataclass(frozen=True)
class TajiduoConfig:
    access_token: str = ""
    refresh_token: str = ""
    game_id: str = DEFAULT_GAME_ID
    role_id: str = ""
    username: str | None = None
    password: str | None = None
    device_id: str | None = None
    secure_login_form: str | None = None

    def with_tokens(self, *, access_token: str, refresh_token: str) -> "TajiduoConfig":
        return replace(self, access_token=access_token, refresh_token=refresh_token)

    def with_role(self, *, role_id: str) -> "TajiduoConfig":
        return replace(self, role_id=role_id)

    def with_secure_login_form(self, *, secure_login_form: str) -> "TajiduoConfig":
        return replace(self, secure_login_form=secure_login_form)


def profile_path(profile: str, *, data_dir: str | Path = "data") -> Path:
    return Path(data_dir) / "tajiduo" / f"{profile}.env"


def load_profile_config(profile: str, *, data_dir: str | Path = "data") -> TajiduoConfig:
    values = load_env_file(profile_path(profile, data_dir=data_dir))
    return config_from_env(values)


def write_profile_config(profile: str, config: TajiduoConfig, *, data_dir: str | Path = "data") -> Path:
    path = profile_path(profile, data_dir=data_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_env(config), encoding="utf-8")
    return path


def load_env_file(path: str | Path) -> dict[str, str]:
    source = Path(path)
    if not source.exists():
        raise FileNotFoundError(f"没有找到塔吉多配置文件：{source}")

    values: dict[str, str] = {}
    for line_number, line in enumerate(source.read_text(encoding="utf-8").splitlines(), 1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if "=" not in stripped:
            raise ValueError(f"{source}:{line_number} 不是 KEY=VALUE 格式")
        key, value = stripped.split("=", 1)
        key = key.strip()
        value = value.strip()
        if (value.startswith('"') and value.endswith('"')) or (value.startswith("'") and value.endswith("'")):
            value = value[1:-1]
        values[key] = value
    return values


def config_from_env(values: dict[str, str]) -> TajiduoConfig:
    access_token = values.get("TAJIDUO_ACCESS_TOKEN") or ""
    refresh_token = values.get("TAJIDUO_REFRESH_TOKEN") or ""
    username = values.get("TAJIDUO_USERNAME") or None
    password = values.get("TAJIDUO_PASSWORD") or None
    secure_login_form = values.get("TAJIDUO_SECURE_LOGIN_FORM") or None
    if not ((access_token and refresh_token) or (username and password) or secure_login_form):
        raise ValueError(
            "配置缺少必要环境变量：TAJIDUO_ACCESS_TOKEN/TAJIDUO_REFRESH_TOKEN、"
            "TAJIDUO_USERNAME/TAJIDUO_PASSWORD 或 TAJIDUO_SECURE_LOGIN_FORM"
        )

    return TajiduoConfig(
        access_token=access_token,
        refresh_token=refresh_token,
        game_id=values.get("TAJIDUO_GAME_ID") or DEFAULT_GAME_ID,
        role_id=values.get("TAJIDUO_ROLE_ID") or "",
        username=values.get("TAJIDUO_USERNAME") or None,
        password=values.get("TAJIDUO_PASSWORD") or None,
        device_id=values.get("TAJIDUO_DEVICE_ID") or values.get("TAJIDUO_ANDROID_DEVICE_ID") or None,
        secure_login_form=secure_login_form,
    )


def render_env(config: TajiduoConfig) -> str:
    lines = [
        "# 异环塔吉多每日签到配置。不要提交这个文件。",
        f"TAJIDUO_GAME_ID={config.game_id}",
    ]
    if config.access_token:
        lines.append(f"TAJIDUO_ACCESS_TOKEN={config.access_token}")
    if config.refresh_token:
        lines.append(f"TAJIDUO_REFRESH_TOKEN={config.refresh_token}")
    if config.role_id:
        lines.append(f"TAJIDUO_ROLE_ID={config.role_id}")
    if config.username:
        lines.append(f"TAJIDUO_USERNAME={config.username}")
    if config.password:
        lines.append(f"TAJIDUO_PASSWORD={config.password}")
    if config.device_id:
        lines.append(f"TAJIDUO_DEVICE_ID={config.device_id}")
    if config.secure_login_form:
        lines.append(f"TAJIDUO_SECURE_LOGIN_FORM={config.secure_login_form}")
    lines.append("")
    return "\n".join(lines)
