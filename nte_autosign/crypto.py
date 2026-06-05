"""复刻塔吉多移动端登录请求所需的小型加密工具。

这里故意只暴露登录表单需要的精确操作，不把它做成通用加密封装。
这样后续维护者可以直接对照抓包和客户端逻辑，不会误用到别处。
"""

from __future__ import annotations

import base64
import hashlib

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes


def aes_ecb_base64(text: str, aes_key: bytes) -> str:
    """使用 AES-ECB/PKCS7 加密 UTF-8 文本，并返回 Base64 字符串。"""
    encryptor = Cipher(algorithms.AES(aes_key), modes.ECB()).encryptor()
    encrypted = encryptor.update(_pkcs7_pad(text.encode("utf-8"))) + encryptor.finalize()
    return base64.b64encode(encrypted).decode("ascii")


def build_sign(params: dict[str, str], app_key: str) -> str:
    """生成移动端 SDK 的 sign：按参数名排序后拼接 value，再拼 appKey 做 MD5。"""
    raw = "".join(str(params[key]) for key in sorted(params) if key != "sign") + app_key
    return hashlib.md5(raw.encode("utf-8")).hexdigest()


def _pkcs7_pad(data: bytes) -> bytes:
    """按 PKCS7 规则补齐到 AES 16 字节块。"""
    padding = 16 - (len(data) % 16)
    return data + bytes([padding]) * padding
