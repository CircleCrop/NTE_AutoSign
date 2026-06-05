"""profile env 文件的读取和写回。

本工具通常由 cron 或家用服务器定时运行，所以运行状态故意存成简单的
本地 env 文件。该文件会被 Git 忽略，里面可能包含账号密码或刷新后的
token，不能提交。
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

DEFAULT_GAME_ID = "1289"


@dataclass(frozen=True)
class TajiduoConfig:
    """单个 profile 完成签到所需的全部材料。

    新 profile 可以只配置 username/password。首次成功运行后，工具会写回
    access_token、refresh_token 和 role_id，后续运行可优先复用缓存，
    只有 token 失效时才重新走完整登录。
    """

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
    """返回指定 profile 对应的本地 env 路径。"""
    return Path(data_dir) / "tajiduo" / f"{profile}.env"


def load_profile_config(profile: str, *, data_dir: str | Path = "data") -> TajiduoConfig:
    values = load_env_file(profile_path(profile, data_dir=data_dir))
    return config_from_env(values)


def write_profile_config(profile: str, config: TajiduoConfig, *, data_dir: str | Path = "data") -> Path:
    """在登录、刷新 token 或查询 roleId 后持久化最新状态。"""
    path = profile_path(profile, data_dir=data_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_env(config), encoding="utf-8")
    return path


def load_env_file(path: str | Path) -> dict[str, str]:
    """读取小型 KEY=VALUE 文件，不执行 shell 语义。

    为了书写方便，value 可以用单双引号包住；除此之外不做变量展开、
    转义解析或命令执行，避免密钥处理变得不可预测。
    """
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
    """把原始 env 键值转换成类型明确的 profile 配置。

    支持三种起点：账号密码登录、HAR/token 导入、旧 secureLogin 表单。
    新安装默认使用账号密码登录。
    """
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
        # 早期私有版本用过 TAJIDUO_ANDROID_DEVICE_ID；开源版继续读取旧名，
        # 但写回时只使用中性的 TAJIDUO_DEVICE_ID。
        device_id=values.get("TAJIDUO_DEVICE_ID") or values.get("TAJIDUO_ANDROID_DEVICE_ID") or None,
        secure_login_form=secure_login_form,
    )


def render_env(config: TajiduoConfig) -> str:
    """只渲染下次运行仍然有用的字段。"""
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
