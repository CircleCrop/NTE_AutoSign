from __future__ import annotations

import argparse
import sys

from .client import TajiduoClient, TajiduoError
from .env_config import TajiduoConfig, load_profile_config, write_profile_config
from .har import extract_secure_login_form, load_har_capture


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="异环塔吉多每日签到工具")
    subparsers = parser.add_subparsers(dest="command", required=True)

    export_parser = subparsers.add_parser("export", help="从已登录 HAR 导出兼容 token 配置")
    export_parser.add_argument("har", help="已登录异环塔吉多 APP 的解密 HAR 文件路径，仅作兼容用途")
    export_parser.add_argument("--profile", required=True, help="配置名称，例如朋友昵称拼音")
    export_parser.add_argument("--data-dir", default="data", help="配置根目录，默认 data")

    import_login_parser = subparsers.add_parser("import-login", help="从完整登录 HAR 导入旧式登录模板")
    import_login_parser.add_argument("har", help="包含 secureLogin 的解密 HAR 文件路径，仅作兼容用途")
    import_login_parser.add_argument("--profile", required=True, help="配置名称，例如朋友昵称拼音")
    import_login_parser.add_argument("--data-dir", default="data", help="配置根目录，默认 data")

    sign_parser = subparsers.add_parser("sign", help="执行每日签到")
    sign_parser.add_argument("--profile", required=True, help="配置名称")
    sign_parser.add_argument("--data-dir", default="data", help="配置根目录，默认 data")

    args = parser.parse_args(argv)
    if args.command == "export":
        return _export(args)
    if args.command == "import-login":
        return _import_login(args)
    if args.command == "sign":
        return _sign(args)
    parser.error("未知命令")
    return 1


def _export(args: argparse.Namespace) -> int:
    try:
        capture = load_har_capture(args.har)
        write_profile_config(args.profile, capture.to_config(), data_dir=args.data_dir)
    except (OSError, ValueError) as exc:
        print(f"导出失败：{exc}", file=sys.stderr)
        return 1
    print("已写入配置文件")
    return 0


def _import_login(args: argparse.Namespace) -> int:
    try:
        secure_login_form = extract_secure_login_form(args.har)
        try:
            config = load_profile_config(args.profile, data_dir=args.data_dir)
        except FileNotFoundError:
            config = TajiduoConfig()
        write_profile_config(args.profile, config.with_secure_login_form(secure_login_form=secure_login_form), data_dir=args.data_dir)
    except (OSError, ValueError) as exc:
        print(f"导入登录模板失败：{exc}", file=sys.stderr)
        return 1
    print("已写入登录模板")
    return 0


def _sign(args: argparse.Namespace) -> int:
    try:
        config = load_profile_config(args.profile, data_dir=args.data_dir)

        def save_config(updated_config):
            return write_profile_config(args.profile, updated_config, data_dir=args.data_dir)

        result = TajiduoClient(config, save_config=save_config).sign()
    except (OSError, ValueError, TajiduoError) as exc:
        print(f"签到失败：{exc}", file=sys.stderr)
        return 1
    print(result.message)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
