"""构造账号密码登录所需的 iOS secureLogin 表单。

塔吉多 BBS 签到接口不会直接接收原始账号密码。APP 会先向
user.laohu.com/openApi/secureLogin 发送一组类似 iOS SDK 的表单。
成功后 secureLogin 返回一个短期登录 token，client.py 再拿它换取
BBS 接口使用的 access/refresh token。
"""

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
    """按 iOS SDK 逻辑加密账号字段，加密后的值再参与签名。"""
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
    """返回可直接提交到 /openApi/secureLogin 的完整表单。

    多数字段是稳定的 SDK 元数据。调用者传入稳定设备 ID 和毫秒时间戳，
    这样测试可以固定输出，也方便维护者对照抓包。
    """
    params = {
        # iOS 请求会把同一个稳定设备标识重复放进多个历史设备字段。
        # 保持这些字段一致，更接近真实 APP 抓包。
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
    # username/password 必须先加密，之后所有 value 一起参与签名。
    # sign 字段本身不能参与待签名字符串。
    params["sign"] = build_sign(params, IOS_APP_KEY)
    return params
