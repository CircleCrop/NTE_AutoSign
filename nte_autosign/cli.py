"""命令行入口。

只保留账号密码登录的 sign 命令。所有错误都输出为简短中文文本，
便于 cron 日志、读屏和通知系统处理。
"""

from __future__ import annotations

import argparse
import sys

from .client import TajiduoClient, TajiduoError
from .env_config import ensure_data_dir, load_profile_config, write_profile_config


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="异环塔吉多每日签到工具")
    subparsers = parser.add_subparsers(dest="command", required=True)

    sign_parser = subparsers.add_parser("sign", help="执行每日签到")
    sign_parser.add_argument("--profile", required=True, help="配置名称")
    sign_parser.add_argument("--data-dir", default="data", help="配置根目录，默认 data")

    args = parser.parse_args(argv)
    if args.command == "sign":
        return _sign(args)
    parser.error("未知命令")
    return 1


def _sign(args: argparse.Namespace) -> int:
    """加载 profile，执行签到，并在登录态变化后写回 env。"""
    try:
        ensure_data_dir(args.data_dir)
        config = load_profile_config(args.profile, data_dir=args.data_dir)

        def save_config(updated_config):
            # client 不直接知道 profile 名；CLI 负责把更新后的 token/roleId 写回。
            return write_profile_config(args.profile, updated_config, data_dir=args.data_dir)

        result = TajiduoClient(config, save_config=save_config).sign()
    except (OSError, ValueError, TajiduoError) as exc:
        print(f"签到失败：{exc}", file=sys.stderr)
        return 1
    print(result.message)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
