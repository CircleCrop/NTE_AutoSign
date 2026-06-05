import unittest

from nte_autosign.ios_auth import IOS_APP_KEY, build_ios_secure_login_params, encrypt_request_parameter


class TajiduoIosAuthTests(unittest.TestCase):
    def test_encrypt_request_parameter_matches_ios_sdk_aes_behavior(self):
        self.assertEqual(IOS_APP_KEY, "5fd254cc0c8740d7a57376415ce40ede")
        self.assertEqual(encrypt_request_parameter("alice"), "yiJXQgOLCqM0xVSXOgPdpw==")
        self.assertEqual(encrypt_request_parameter("secret"), "TRcAK/xYjcnF6wScgZuwBw==")

    def test_secure_login_sign_sorts_values_and_hashes_with_ios_app_key(self):
        params = build_ios_secure_login_params(
            username="alice",
            password="secret",
            device_id="device",
            idfv="IDFV",
            openudid="OPENUDID",
            timestamp_ms=1770000000000,
        )

        self.assertEqual(params["appId"], "10551")
        self.assertEqual(params["channelId"], "2")
        self.assertEqual(params["bid"], "com.pwrd.htassistant")
        self.assertEqual(params["version"], "1.2.4")
        self.assertEqual(params["sdkVersion"], "4.317.0")
        self.assertEqual(params["osType"], "1")
        self.assertEqual(params["username"], "yiJXQgOLCqM0xVSXOgPdpw==")
        self.assertEqual(params["password"], "TRcAK/xYjcnF6wScgZuwBw==")
        self.assertEqual(params["sign"], "db1ca1178cee919c92b187a54ffd6a44")
