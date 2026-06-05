import io
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from nte_autosign.cli import main


class TajiduoCliTests(unittest.TestCase):
    def test_cli_only_exposes_sign_command(self):
        stdout = io.StringIO()

        with redirect_stdout(stdout), self.assertRaises(SystemExit) as caught:
            main(["--help"])

        self.assertEqual(caught.exception.code, 0)
        help_text = stdout.getvalue()
        self.assertIn("sign", help_text)
        self.assertNotIn("export", help_text)
        self.assertNotIn("import-login", help_text)

    def test_module_entrypoint_shows_help(self):
        result = subprocess.run(
            [sys.executable, "-m", "nte_autosign", "--help"],
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("sign", result.stdout)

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

    def test_sign_missing_profile_creates_sample_env(self):
        stderr = io.StringIO()
        with tempfile.TemporaryDirectory() as directory:
            data_dir = Path(directory) / "data"

            with redirect_stderr(stderr):
                code = main(["sign", "--profile", "missing", "--data-dir", str(data_dir)])

            sample_path = data_dir / "example.env"
            self.assertEqual(code, 1)
            self.assertTrue(sample_path.exists())
            self.assertIn("TAJIDUO_USERNAME=", sample_path.read_text(encoding="utf-8"))
            self.assertIn("没有找到塔吉多配置文件", stderr.getvalue())
