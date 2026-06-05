from __future__ import annotations

from .crypto import aes_ecb_base64, build_sign


IOS_APP_ID = "10551"
IOS_APP_KEY = "5fd254cc0c8740d7a57376415ce40ede"
IOS_CHANNEL_ID = "2"
IOS_BID = "com.pwrd.htassistant"
IOS_VERSION = "1.2.4"
IOS_SDK_VERSION = "4.317.0"
IOS_OS_TYPE = "1"
IOS_IDFA = "00000000-0000-0000-0000-000000000000"


def encrypt_request_parameter(text: str, app_key: str = IOS_APP_KEY) -> str:
    return aes_ecb_base64(text, app_key[-16:].encode("utf-8"))


def build_ios_secure_login_params(
    *,
    username: str,
    password: str,
    device_id: str,
    idfv: str,
    openudid: str,
    timestamp_ms: int,
    device_sys: str = "26.5",
    device_type: str = "iPhone17,4",
    device_model: str = "iPhone",
    device_name: str = "iPhone",
    adm: str = "",
    ios_app_on_mac: str = "0",
) -> dict[str, str]:
    # iOS secureLogin encrypts username/password once, then signs sorted values plus appKey.
    params = {
        "adid": device_id,
        "adm": adm,
        "appId": IOS_APP_ID,
        "bid": IOS_BID,
        "channelId": IOS_CHANNEL_ID,
        "deviceId": device_id,
        "deviceModel": device_model,
        "deviceName": device_name,
        "deviceSys": device_sys,
        "deviceType": device_type,
        "iOSAppOnMac": ios_app_on_mac,
        "idfa": IOS_IDFA,
        "idfv": idfv,
        "mac": device_id,
        "openudid": openudid,
        "osType": IOS_OS_TYPE,
        "password": encrypt_request_parameter(password),
        "sdkVersion": IOS_SDK_VERSION,
        "t": str(timestamp_ms),
        "username": encrypt_request_parameter(username),
        "vendorid": idfv,
        "version": IOS_VERSION,
    }
    params["sign"] = build_sign(params, IOS_APP_KEY)
    return params
