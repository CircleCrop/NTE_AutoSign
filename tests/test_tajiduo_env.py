import tempfile
import unittest
from pathlib import Path

from nte_autosign.env_config import TajiduoConfig, ensure_data_dir, load_profile_config, write_profile_config


class TajiduoEnvTests(unittest.TestCase):
    def test_ensure_data_dir_creates_sample_when_directory_is_missing(self):
        with tempfile.TemporaryDirectory() as directory:
            data_dir = Path(directory) / "data"

            sample_path = ensure_data_dir(data_dir)

            self.assertTrue(data_dir.is_dir())
            self.assertEqual(sample_path, data_dir / "example.env")
            sample_text = sample_path.read_text(encoding="utf-8")
            self.assertIn("TAJIDUO_USERNAME=", sample_text)
            self.assertIn("TAJIDUO_PASSWORD=", sample_text)
            self.assertNotIn("TAJIDUO_ACCESS_TOKEN", sample_text)
            self.assertNotIn("TAJIDUO_REFRESH_TOKEN", sample_text)

    def test_ensure_data_dir_does_not_overwrite_existing_sample(self):
        with tempfile.TemporaryDirectory() as directory:
            data_dir = Path(directory) / "data"
            data_dir.mkdir()
            sample_path = data_dir / "example.env"
            sample_path.write_text("custom sample\n", encoding="utf-8")

            returned_path = ensure_data_dir(data_dir)

            self.assertEqual(returned_path, sample_path)
            self.assertEqual(sample_path.read_text(encoding="utf-8"), "custom sample\n")

    def test_write_and_load_profile_config(self):
        config = TajiduoConfig(
            access_token="access-token",
            refresh_token="refresh-token",
            game_id="1289",
            role_id="214",
            username="alice",
            password="secret",
            device_id="device-1",
        )
        with tempfile.TemporaryDirectory() as directory:
            path = write_profile_config("friend", config, data_dir=directory)
            text = path.read_text(encoding="utf-8")
            loaded = load_profile_config("friend", data_dir=directory)

        self.assertTrue(str(path).endswith("data/friend.env") or str(path).endswith("friend.env"))
        self.assertIn("TAJIDUO_ACCESS_TOKEN=access-token", text)
        self.assertIn("TAJIDUO_REFRESH_TOKEN=refresh-token", text)
        self.assertIn("TAJIDUO_GAME_ID=1289", text)
        self.assertIn("TAJIDUO_USERNAME=alice", text)
        self.assertIn("TAJIDUO_PASSWORD=secret", text)
        self.assertIn("TAJIDUO_DEVICE_ID=device-1", text)
        self.assertNotIn("TAJIDUO_ANDROID_DEVICE_ID", text)
        self.assertNotIn("TAJIDUO_SECURE_LOGIN_FORM", text)
        self.assertNotIn("TAJIDUO_COMMON_HEADERS_JSON", text)
        self.assertNotIn("TAJIDUO_REFRESH_HEADERS_JSON", text)
        self.assertNotIn("response", text.lower())
        self.assertEqual(loaded.access_token, "access-token")
        self.assertEqual(loaded.device_id, "device-1")

    def test_missing_required_value_raises_clear_error(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "friend.env"
            path.write_text("TAJIDUO_GAME_ID=1289\n", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "TAJIDUO_USERNAME/TAJIDUO_PASSWORD"):
                load_profile_config("friend", data_dir=directory)

    def test_password_only_profile_uses_default_game_and_empty_tokens(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "friend.env"
            path.write_text("TAJIDUO_USERNAME=alice\nTAJIDUO_PASSWORD=secret\n", encoding="utf-8")

            loaded = load_profile_config("friend", data_dir=directory)

        self.assertEqual(loaded.access_token, "")
        self.assertEqual(loaded.refresh_token, "")
        self.assertEqual(loaded.game_id, "1289")
        self.assertEqual(loaded.role_id, "")
        self.assertEqual(loaded.username, "alice")
