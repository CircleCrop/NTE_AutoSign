import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from nte_autosign.cli import main
from tests.test_tajiduo_har import make_entry


class TajiduoCliTests(unittest.TestCase):
    def test_export_writes_profile_env_without_printing_secret_path(self):
        with tempfile.TemporaryDirectory() as directory:
            har_path = Path(directory) / "capture.har"
            har_path.write_text(
                json.dumps(
                    {
                        "log": {
                            "entries": [
                                make_entry(
                                    "https://bbs-api.tajiduo.com/apihub/awapi/signin/state?gameId=1289",
                                    headers=[{"name": "authorization", "value": "access-token"}],
                                ),
                                make_entry(
                                    "https://bbs-api.tajiduo.com/apihub/awapi/sign/rewards?gameId=1289&roleId=214",
                                    headers=[{"name": "authorization", "value": "access-token"}],
                                ),
                                make_entry(
                                    "https://bbs-api.tajiduo.com/apihub/awapi/sign",
                                    method="POST",
                                    headers=[{"name": "authorization", "value": "access-token"}],
                                    post_text="gameId=1289&roleId=214",
                                ),
                                make_entry(
                                    "https://bbs-api.tajiduo.com/usercenter/api/refreshToken",
                                    method="POST",
                                    response={"code": 0, "ok": True, "data": {"accessToken": "new-access", "refreshToken": "new-refresh"}},
                                ),
                            ]
                        }
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            stdout = io.StringIO()

            with redirect_stdout(stdout):
                code = main(["export", str(har_path), "--profile", "friend", "--data-dir", directory])

            env_text = (Path(directory) / "tajiduo" / "friend.env").read_text(encoding="utf-8")

        self.assertEqual(code, 0)
        self.assertIn("已写入配置文件", stdout.getvalue())
        self.assertNotIn("friend.env", stdout.getvalue())
        self.assertIn("TAJIDUO_ACCESS_TOKEN=access-token", env_text)
        self.assertNotIn("TAJIDUO_COMMON_HEADERS_JSON", env_text)
        self.assertNotIn("TAJIDUO_REFRESH_HEADERS_JSON", env_text)

    def test_import_login_merges_secure_login_form(self):
        with tempfile.TemporaryDirectory() as directory:
            har_path = Path(directory) / "login.har"
            har_path.write_text(
                json.dumps(
                    {
                        "log": {
                            "entries": [
                                make_entry(
                                    "https://user.laohu.com/openApi/secureLogin",
                                    method="POST",
                                    post_text=(
                                        "appId=10551&deviceId=device-1&username=encrypted"
                                        "&password=encrypted&sign=signed&t=1770000000000"
                                    ),
                                )
                            ]
                        }
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            profile_dir = Path(directory) / "tajiduo"
            profile_dir.mkdir()
            (profile_dir / "friend.env").write_text(
                "TAJIDUO_GAME_ID=1289\nTAJIDUO_ACCESS_TOKEN=access\nTAJIDUO_REFRESH_TOKEN=refresh\nTAJIDUO_ROLE_ID=214\n",
                encoding="utf-8",
            )
            stdout = io.StringIO()

            with redirect_stdout(stdout):
                code = main(["import-login", str(har_path), "--profile", "friend", "--data-dir", directory])

            env_text = (profile_dir / "friend.env").read_text(encoding="utf-8")

        self.assertEqual(code, 0)
        self.assertIn("已写入登录模板", stdout.getvalue())
        self.assertIn("TAJIDUO_ACCESS_TOKEN=access", env_text)
        self.assertIn("TAJIDUO_SECURE_LOGIN_FORM=appId=10551&deviceId=device-1", env_text)

    def test_sign_outputs_message_and_returns_zero(self):
        stdout = io.StringIO()
        with patch("nte_autosign.cli.load_profile_config", return_value=object()):
            with patch("nte_autosign.cli.write_profile_config"):
                with patch("nte_autosign.cli.TajiduoClient") as client_class:
                    client_class.return_value.sign.return_value.message = "今日已签到"

                    with redirect_stdout(stdout):
                        code = main(["sign", "--profile", "friend"])

        self.assertEqual(code, 0)
        self.assertEqual(stdout.getvalue().strip(), "今日已签到")

    def test_sign_failure_returns_one(self):
        stderr = io.StringIO()
        with patch("nte_autosign.cli.load_profile_config", side_effect=ValueError("配置缺少必要环境变量")):
            with redirect_stderr(stderr):
                code = main(["sign", "--profile", "friend"])

        self.assertEqual(code, 1)
        self.assertIn("签到失败", stderr.getvalue())
